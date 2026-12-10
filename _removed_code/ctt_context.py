"""Independent typed decision-powered context selector (staging).

Stdlib only, Python 3.11+. SQLite FTS5 retrieval is owned elsewhere; this
module consumes already-retrieved candidates and decides which are relevant
to a goal via the CTT decisions transport. No text generation, no parser.

Interface:
    Controller(root: Path, transport=None, receipt_sink=None, config=None,
               secret_scope=None)
    .select(goal, candidates, task_id='', public_goal=False, kind='skill',
            mode=None) -> dict

Privacy defaults: private candidates are never sent to cloud unless
EXPLICIT config allow_private_cloud AND policy_approved AND public_goal.
Secret heuristics apply to goal/candidates; any secret forces local-only.
Fixture transports are marked test_mode=True / inference_succeeded=0.
"""
from __future__ import annotations

import datetime as dt
import urllib.parse, ipaddress
import hashlib
import json
import math
import os
import re
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from contextlib import contextmanager

DEFAULT_CONTRACTS = "contracts.json"
DEFAULT_CONFIG = "context_config.json"
DB_NAME = "quota.sqlite"
CACHE_TABLE = "answer_cache"
QUOTA_TABLE = "quota_reservations"

_SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z_-]{20,}"),
    re.compile(r"sk-[0-9A-Za-z_-]{16,}"),
    re.compile(r"ghp_[0-9A-Za-z]{20,}"),
    re.compile(r"xox[baprs]-[0-9A-Za-z-]{10,}"),
]


def _qid(cid):
    """Typed Decisions API requires question IDs of 1-64 chars [A-Za-z0-9_-].
    Deterministic hash keeps them stable for caching and mapping back."""
    return "c" + _sha(cid)[:40]


_WIRE_FIELDS = ("type", "instructions", "criteria")


def wire_questions(payload):
    """Strip internal metadata; the Decisions API rejects unknown parameters."""
    return {qid: {k: spec[k] for k in _WIRE_FIELDS if k in spec}
            for qid, spec in (payload.get("questions") or {}).items()}


class QuotaError(Exception):
    """Raised when a shared quota reservation cannot be granted."""


def _now_iso():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _sha(text):
    return hashlib.sha256((text or "").encode("utf-8", errors="replace")).hexdigest()


def _has_secret(text):
    t = text or ""
    return any(p.search(t) for p in _SECRET_PATTERNS)


def _estimate_tokens(*texts):
    # Cheap stdlib estimate: ~4 chars/token, ceiling.
    total = sum(len(t or "") for t in texts)
    return max(1, math.ceil(total / 4))


class _SharedQuota:
    """SQLite-backed cross-process limiter: rpm/tpm/rpd/inflight.

    Reserve BEFORE network; settle on return. Transactions are serialized
    with BEGIN IMMEDIATE so parallel workers share one budget.
    """

    def __init__(self, db_path, limits):
        self.db_path = str(db_path)
        self.limits = {
            "rpm": int(limits.get("rpm", 30)),
            "tpm": int(limits.get("tpm", 200000)),
            "rpd": int(limits.get("rpd", 2000)),
            "max_inflight": int(limits.get("max_inflight", 2)),
        }
        self._lock = threading.Lock()
        self._init_db()

    @contextmanager
    def _conn(self):
        con = sqlite3.connect(self.db_path, timeout=20)
        try:
            con.execute("PRAGMA busy_timeout=20000")
            for attempt in range(20):
                try: con.execute("PRAGMA journal_mode=WAL");break
                except sqlite3.OperationalError as error:
                    if 'locked' not in str(error).lower() or attempt==19: raise
                    time.sleep(.02*(attempt+1))
            with con:
                yield con
        finally:
            con.close()

    def _init_db(self):
        with self._conn() as con:
            con.execute(
                f"CREATE TABLE IF NOT EXISTS {QUOTA_TABLE} ("
                "rid TEXT PRIMARY KEY, ts REAL, tokens INTEGER, inflight INTEGER DEFAULT 0)"
            )
            con.execute(f"CREATE INDEX IF NOT EXISTS qts ON {QUOTA_TABLE}(ts)")

    def reserve(self, token_estimate):
        rid = str(uuid.uuid4())
        now = time.time()
        with self._lock, self._conn() as con:
            cur = con.cursor()
            cur.execute("BEGIN IMMEDIATE")
            try:
                cur.execute(f"UPDATE {QUOTA_TABLE} SET inflight=0 WHERE inflight>0 AND ts<?",(now-120,))
                minute_ago = now - 60
                day_ago = now - 86400
                cur.execute("SELECT COUNT(*) FROM %s WHERE ts>=?" % QUOTA_TABLE, (minute_ago,))
                rpm_used = cur.fetchone()[0]
                cur.execute("SELECT COALESCE(SUM(tokens),0) FROM %s WHERE ts>=?" % QUOTA_TABLE, (minute_ago,))
                tpm_used = cur.fetchone()[0]
                cur.execute("SELECT COUNT(*) FROM %s WHERE ts>=?" % QUOTA_TABLE, (day_ago,))
                rpd_used = cur.fetchone()[0]
                cur.execute("SELECT COUNT(*) FROM %s WHERE inflight>0" % QUOTA_TABLE)
                inflight = cur.fetchone()[0]
                if (
                    rpm_used + 1 > self.limits["rpm"]
                    or tpm_used + token_estimate > self.limits["tpm"]
                    or rpd_used + 1 > self.limits["rpd"]
                    or inflight + 1 > self.limits["max_inflight"]
                ):
                    con.commit()
                    raise QuotaError(
                        f"rpm={rpm_used}/{self.limits['rpm']} tpm={tpm_used}/{self.limits['tpm']} "
                        f"rpd={rpd_used}/{self.limits['rpd']} inflight={inflight}/{self.limits['max_inflight']}"
                    )
                cur.execute(
                    f"INSERT INTO {QUOTA_TABLE} (rid, ts, tokens, inflight) VALUES (?,?,?,1)",
                    (rid, now, token_estimate),
                )
                con.commit()
            except Exception:
                con.rollback()
                raise
        return rid

    def settle(self, rid, actual_tokens=None):
        with self._lock, self._conn() as con:
            con.execute(f"UPDATE {QUOTA_TABLE} SET inflight=0, tokens=COALESCE(?,tokens) WHERE rid=?", (actual_tokens,rid))


class _AnswerCache:
    """Answers cached only under matching scope+goal+candidate hashes+
    contract/model/policy version. A cache hit is NEVER counted as a call."""

    def __init__(self, db_path):
        self.db_path = str(db_path)
        self._init()

    @contextmanager
    def _conn(self):
        con = sqlite3.connect(self.db_path, timeout=20)
        try:
            con.execute("PRAGMA busy_timeout=20000")
            for attempt in range(20):
                try: con.execute("PRAGMA journal_mode=WAL");break
                except sqlite3.OperationalError as error:
                    if 'locked' not in str(error).lower() or attempt==19: raise
                    time.sleep(.02*(attempt+1))
            with con:
                yield con
        finally:
            con.close()

    def _init(self):
        with self._conn() as con:
            con.execute(
                f"CREATE TABLE IF NOT EXISTS {CACHE_TABLE} ("
                "ckey TEXT PRIMARY KEY, answer TEXT, created_at TEXT)"
            )

    @staticmethod
    def key(scope, goal_hash, cand_id, cand_hash, contract_ver, model, policy_ver):
        # Candidate id is part of the key: two candidates with identical text
        # are still distinct items and must not share an answer.
        return _sha(json.dumps([scope, goal_hash, cand_id, cand_hash, contract_ver, model, policy_ver], sort_keys=True))

    def get(self, ckey):
        with self._conn() as con:
            row = con.execute(f"SELECT answer FROM {CACHE_TABLE} WHERE ckey=?", (ckey,)).fetchone()
        return json.loads(row[0]) if row else None

    def put(self, ckey, answer):
        with self._conn() as con:
            con.execute(
                f"INSERT OR REPLACE INTO {CACHE_TABLE} (ckey, answer, created_at) VALUES (?,?,?)",
                (ckey, json.dumps(answer, ensure_ascii=False), _now_iso()),
            )


class Contracts:
    REQUIRED_KEYS = {"spec_version", "contracts"}
    CONTRACT_FIELDS = {"version", "question_template", "criteria"}

    def __init__(self, doc):
        self.doc = doc
        self.validate()

    def validate(self):
        missing = self.REQUIRED_KEYS - set(self.doc)
        extra = set(self.doc) - self.REQUIRED_KEYS - {"spec_hash"}
        if missing or extra:
            raise ValueError(f"Invalid contracts envelope: missing={sorted(missing)} extra={sorted(extra)}")
        inner = self.doc["contracts"]
        if not isinstance(inner, dict) or not inner:
            raise ValueError("contracts must be a non-empty object")
        for name, c in inner.items():
            if not isinstance(c, dict) or set(c) != self.CONTRACT_FIELDS:
                raise ValueError(f"Contract {name} fields mismatch")
            if not isinstance(c["criteria"], dict) or len(c["criteria"]) < 2:
                raise ValueError(f"Contract {name} needs >=2 criteria")
        expected = _sha(json.dumps(inner, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
        declared = self.doc.get("spec_hash")
        if not declared:
            raise ValueError("contracts.json missing spec_hash: regenerate with the published hash")
        if declared != expected:
            raise ValueError("Tampered contracts: spec_hash mismatch")

    def compile_questions(self, kind, candidate_ids, goal_meta):
        rel = self.doc["contracts"]["relevance"]
        out = {}
        for cid in candidate_ids:
            meta = goal_meta[cid]
            q = rel["question_template"].format(candidate_id=cid, **meta)
            out[_qid(cid)] = {"type": "choice", "instructions": q, "criteria": dict(rel["criteria"]),
                              "candidate_id": cid, "contract": "relevance"}
        return out

    def compile_alignment(self, cid, quote):
        al = self.doc["contracts"]["alignment"]
        q = al["question_template"].format(candidate_id=cid) + " Proposed claim to check against this source excerpt: " + str(quote)[:1200]
        return {"a" + _sha("align:" + cid)[:40]: {"type": "choice", "instructions": q, "criteria": dict(al["criteria"]),
                                                  "quote": quote, "candidate_id": cid, "contract": "alignment"}}

    @property
    def relevance_version(self):
        return self.doc["contracts"]["relevance"]["version"]

    @property
    def alignment_version(self):
        return self.doc["contracts"]["alignment"]["version"]


def _default_transport_factory(secret_scope=None):
    """Live urllib transport to POST /v1beta/decisions.

    Credentials come from the injected scope or the documented active-profile
    secret route in the shared helper; no local credential file is read.
    """
    import urllib.error
    import urllib.parse
    import urllib.request
    import importlib.util, sys
    hp=Path(__file__).resolve().parent/"skills/ctt/decisions/decision_call.py"
    spec=importlib.util.spec_from_file_location("ctt_selector_helper",hp);helper=importlib.util.module_from_spec(spec);sys.modules[spec.name]=helper;spec.loader.exec_module(helper)

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            raise urllib.error.HTTPError(req.full_url, code, "redirect refused", headers, fp)

    def transport(payload):
        try:
            credentials = helper.get_credentials(secret_scope=secret_scope)
        except helper.CredentialUnavailable as error:
            raise RuntimeError("No credential available in the active Hermes profile scope for the live decisions transport") from error
        key = credentials["key"]
        base = credentials["base_url"]
        url = helper.decisions_endpoint(base)
        parsed = urllib.parse.urlsplit(base)
        if parsed.scheme != "https" or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("Decisions endpoint requires credential-free HTTPS")
        path = parsed.path.rstrip("/") or "/v1beta"
        if not path.endswith("/decisions"):
            path = path + "/decisions"
        # Endpoint already validated by shared helper.
        body = {
            "model": payload.get("model", "gemini-decision-1"),
            "input": payload.get("input", ""),
            "questions": wire_questions(payload),
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={"x-goog-api-key": key, "Content-Type": "application/json"},
            method="POST",
        )
        opener = urllib.request.build_opener(NoRedirect)
        with opener.open(req, timeout=float(payload.get("timeout", 45))) as resp:
            return json.load(resp)

    transport.live = True
    return transport


class Controller:
    VERSION = "ctt-context-selector.v1"

    def __init__(self, root, transport=None, receipt_sink=None, config=None, secret_scope=None):
        self.root = Path(root)
        self.secret_scope = secret_scope
        self.transport = transport if transport is not None else _default_transport_factory(secret_scope=secret_scope)
        self.receipt_sink = receipt_sink
        cfg_path = self.root / DEFAULT_CONFIG
        if config is not None:
            self.config = dict(config)
        elif cfg_path.is_file():
            self.config = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
        else:
            self.config = {"mode": "shadow", "grouping": {"max_candidates": 10, "max_input_tokens": 4000},
                           "quota": {"rpm": 30, "tpm": 200000, "rpd": 2000, "max_inflight": 2},
                           "allow_private_cloud": False, "policy_approved": False, "public_task": False,
                           "context_budget": 6000, "drop_threshold": 0.9}
        ct_path = self.root / DEFAULT_CONTRACTS
        if not ct_path.is_file(): ct_path = Path(__file__).resolve().parent / DEFAULT_CONTRACTS
        if ct_path.is_file():
            self.contracts = Contracts(json.loads(ct_path.read_text(encoding="utf-8-sig")))
        else:
            self.contracts = None
        db = self.root / DB_NAME
        self.quota = _SharedQuota(db, self.config.get("quota", {}))
        self.cache = _AnswerCache(db)

    # ---- candidate normalization -------------------------------------
    def _normalize(self, c):
        d = dict(c)
        d.setdefault("privacy", "private")
        d.setdefault("mandatory", False)
        d.setdefault("kind", "skill")
        d.setdefault("source", "")
        d.setdefault("text", "")
        d.setdefault("retrieved_at", _now_iso())
        d["excerpt"] = d.get("text") or d.get("quote") or ""
        if not isinstance(d.get("id"),str) or not d["id"].strip() or not str(d["source"]).strip():raise ValueError("Candidate requires stable nonempty ID and source")
        d["hash"] = _sha(d["excerpt"])
        d["cache_fingerprint"] = _sha(json.dumps({k:d.get(k) for k in ("hash","source","revision","scope","privacy","kind","quote")},sort_keys=True,default=str))
        return d

    def _sendable(self, d, public_goal):
        if not public_goal: return False
        if d["privacy"] == "public":
            parsed=urllib.parse.urlsplit(str(d.get('source','')))
            host=(parsed.hostname or '').lower()
            if parsed.username or parsed.password or parsed.query or host in ('localhost','127.0.0.1') or host.endswith(('.internal','.local','.lan')):return False
            try:
                if host and ipaddress.ip_address(host).is_private:return False
            except ValueError:pass
            return True
        return bool(self.config.get("allow_private_cloud")) and bool(self.config.get("policy_approved")) and bool(public_goal)

    def _scoped(self, d, task_id):
        scope = d.get("scope") or {}
        exp = scope.get("expires_at")
        if exp:
            try:
                if dt.datetime.fromisoformat(exp.replace("Z", "+00:00")) < dt.datetime.now(dt.timezone.utc):
                    return False, "expired"
            except ValueError:
                pass
        st = scope.get("task_id")
        if st and task_id and st != task_id:
            return False, "scope_task_mismatch"
        return True, None

    # ---- grouping ----------------------------------------------------
    def _groups(self, sendables, goal):
        gcfg = self.config.get("grouping", {})
        max_n = int(gcfg.get("max_candidates", 10))
        max_tok = int(gcfg.get("max_input_tokens", 4000))
        groups = []
        cur = []
        cur_tok = _estimate_tokens(goal)
        for d in sendables:
            est = _estimate_tokens(d["excerpt"], d["id"], d["source"], d["kind"])
            if cur and (len(cur) + 1 > max_n or cur_tok + est > max_tok):
                groups.append(cur)
                cur = []
                cur_tok = _estimate_tokens(goal)
            cur.append(d)
            cur_tok += est
        if cur:
            groups.append(cur)
        return groups

    # ---- core select -------------------------------------------------
    def select(self, goal, candidates, task_id="", public_goal=False, kind="skill", mode=None):
        if self.contracts is None:
            raise FileNotFoundError("contracts.json missing in controller root")
        norm = [self._normalize(c) for c in candidates]
        if len({d["id"] for d in norm})!=len(norm):raise ValueError("Duplicate candidate ID")
        secret_detected = _has_secret(goal) or any(_has_secret(d["excerpt"]) for d in norm)
        effective_public = bool(public_goal) and not secret_detected
        chosen_mode = mode or self.config.get("mode", "shadow")
        if chosen_mode not in ("shadow","active","local"): raise ValueError("Invalid selection mode")
        if chosen_mode == "active" and not self.config.get("active",{}).get("enabled",False): chosen_mode="shadow"
        active_allowed = self.config.get("active", {}).get("enabled", False) and chosen_mode == "active"
        active_refused = None
        if active_allowed:
            kinds = self.config.get("active", {}).get("allowed_kinds", [])
            if kinds and kind not in kinds:
                active_refused = "kind_not_allowed"
            if self.config.get("active", {}).get("require_public", True):
                if any(not self._sendable(d, effective_public) for d in norm):
                    active_refused = "private_present"
            if active_refused:
                chosen_mode = "shadow"
        min_conf = float(self.config.get("active", {}).get("min_drop_confidence", self.config.get("drop_threshold", 0.9)))

        exclusions = []
        keep = []
        for d in norm:
            ok, reason = self._scoped(d, task_id)
            if not ok:
                exclusions.append({"id": d["id"], "reason": reason})
            else:
                keep.append(d)
        mandatory_ids = [d["id"] for d in keep if d["mandatory"]]
        askable = [d for d in keep if not d["mandatory"] and self._sendable(d, effective_public)]
        unsent_private = [d["id"] for d in keep if not d["mandatory"] and not self._sendable(d, effective_public)]

        decisions = []
        receipts = []
        request_count = 0
        question_count = 0
        network_called = 0
        invalid_answers = False
        inference_succeeded = 0
        quota_denied = False
        cached_any = False
        verdicts = {}
        alignment = {}
        question_id_map = {}
        token_total = _estimate_tokens(goal)
        fixture = getattr(self.transport, "live", False) is False and self.transport is not None
        test_mode = bool(fixture)

        if secret_detected or not effective_public or chosen_mode=="local":
            groups = []  # local-only: no cloud calls at all
        else:
            groups = self._groups(askable, goal)
        for grp in groups:
            ids = [d["id"] for d in grp]
            meta = {d["id"]: {"kind": d["kind"], "source": d["source"]} for d in grp}
            questions = self.contracts.compile_questions(kind, ids, meta)
            # research candidates additionally get an alignment question
            align_q = {}
            for d in grp:
                if d["kind"] == "research" and d.get("quote"):
                    align_q.update(self.contracts.compile_alignment(d["id"], d["quote"]))
            all_questions = dict(questions)
            all_questions.update(align_q)
            input_est = _estimate_tokens(goal, json.dumps(all_questions, ensure_ascii=False), *[d["excerpt"][:1200] for d in grp])
            token_total += input_est
            # Map API-safe question ids back to candidate ids
            qid_to_cid = {qid: spec["candidate_id"] for qid, spec in all_questions.items()}

            # cache lookup per candidate
            pending = []
            for d in grp:
                ck = self.cache.key(task_id, _sha(goal), d["id"], d["cache_fingerprint"],
                                    self.contracts.doc["spec_hash"], "gemini-decision-1", _sha(json.dumps(self.config,sort_keys=True)))
                hit = self.cache.get(ck)
                if hit is not None:
                    cached_any = True
                    verdicts[d["id"]] = hit
                else:
                    pending.append(d)
            if not pending:
                continue

            payload = {
                "model": "gemini-decision-1",
                "input": json.dumps({
                    "goal": goal,
                    "task_id": task_id,
                    "public_goal": effective_public,
                    # Evidence: only sendable candidates, bounded per excerpt.
                    "candidates": {d["id"]: {
                        "kind": d["kind"],
                        "source": d["source"],
                        "excerpt": d["excerpt"][:1200],
                    } for d in pending},
                }, ensure_ascii=False),
                "questions": {qid: spec for qid, spec in all_questions.items()
                              if spec["candidate_id"] in {d["id"] for d in pending}},
                "input_estimate_tokens": input_est,
            }
            sent_qids = {qid: spec["candidate_id"] for qid, spec in payload["questions"].items()}
            question_id_map.update(sent_qids)

            rid = None
            try:
                rid = self.quota.reserve(input_est)
            except QuotaError:
                quota_denied = True
                for d in pending:
                    verdicts.setdefault(d["id"], {"choice": "unclear", "confidence": 0.0, "cached": False, "status": "quota_denied"})
                continue
            network_called += 1
            request_count += 1
            question_count += len(payload["questions"])
            started = _now_iso()
            start_clock=time.perf_counter()
            usage={}
            try:
                resp = self.transport(payload)
                answers = resp.get("answers", {})
                if not isinstance(answers,dict) or set(answers)!=set(payload["questions"]):
                    invalid_answers=True
                    raise ValueError("Unknown/missing decision answer names")
                usage = resp.get("usage", {})
                settled_ok = True
                for d in pending:
                    cid_qid = next((q for q, c in sent_qids.items()
                                    if c == d["id"] and q in questions), None)
                    ans = answers.get(cid_qid) if cid_qid else None
                    valid, val_err = self._validate_answer(ans, questions[cid_qid]) if cid_qid else (False, "missing_question")
                    if not valid:
                        invalid_answers = True
                        verdicts[d["id"]] = {"choice": "unclear", "confidence": 0.0, "cached": False, "status": "invalid:" + val_err}
                    else:
                        choice = ans["choice"]
                        conf = float(ans["confidence"])
                        verdicts[d["id"]] = {"choice": choice, "confidence": conf, "cached": False, "status": "ok"}
                        ck = self.cache.key(task_id, _sha(goal), d["id"], d["cache_fingerprint"],
                                             self.contracts.doc["spec_hash"], "gemini-decision-1", _sha(json.dumps(self.config,sort_keys=True)))
                        self.cache.put(ck, verdicts[d["id"]])
                for aq_key in list(align_q):
                    if aq_key not in payload["questions"]:
                        continue
                    ans = answers.get(aq_key)
                    cid = align_q[aq_key]["candidate_id"]
                    valid, _ = self._validate_answer(ans, align_q[aq_key])
                    if valid:
                        alignment[cid] = ans["choice"]
                if not test_mode:
                    inference_succeeded += 1
                decisions.append({"request_id": str(uuid.uuid4()), "status": "ok", "network": True,
                                  "test_mode": test_mode, "started_at": started, "completed_at": _now_iso(),
                                  "usage": usage, "answers":answers, "question_count":len(payload["questions"]), "elapsed_seconds":time.perf_counter()-start_clock, "provider_request_id": resp.get("provider_request_id")})
                receipts.append(decisions[-1]["request_id"])
            except Exception as e:
                settled_ok = False
                for d in pending:
                    verdicts[d["id"]] = {"choice": "unclear", "confidence": 0.0, "cached": False, "status": "error"}
                decisions.append({"request_id": str(uuid.uuid4()), "status": "failed", "network": True,
                                  "test_mode": test_mode, "error": str(e)[:300], "started_at": started, "completed_at": _now_iso()})
                receipts.append(decisions[-1]["request_id"])
            finally:
                if rid:
                    self.quota.settle(rid,usage.get("total_input_tokens") if isinstance(usage,dict) else None)

        # ---- assemble result -----------------------------------------
        selected = []
        dropped = []
        uncertain = []
        recommended_dropped = []
        for d in keep:
            v = verdicts.get(d["id"])
            if d["mandatory"]:
                selected.append(d)
                continue
            if v is None:
                # never asked (private/local-only) -> retained conservatively
                selected.append(d)
                uncertain.append(d["id"])
                continue
            choice = v["choice"]
            conf = float(v["confidence"])
            if choice == "unclear" or v["status"] in ("error", "quota_denied") or v["status"].startswith("invalid"):
                selected.append(d)
                uncertain.append(d["id"])
            elif choice == "exclude":
                if conf >= min_conf and chosen_mode == "active":
                    dropped.append(d["id"])
                else:
                    recommended_dropped.append(d["id"])
                    selected.append(d)
                    if conf < min_conf:
                        uncertain.append(d["id"])
            else:  # include
                selected.append(d)

        result = {
            "mode": chosen_mode,
            "selected": [{k: d[k] for k in ("id", "source", "excerpt", "hash", "kind", "privacy", "mandatory", "retrieved_at")} for d in selected],
            "dropped_ids": dropped,
            "recommended_dropped": recommended_dropped,
            "uncertain_ids": sorted(set(uncertain)),
            "exclusions": exclusions,
            "exclusions_ids": [e["id"] for e in exclusions],
            "mandatory_ids": mandatory_ids,
            "unsent_private_ids": unsent_private,
            "decisions": decisions,
            "receipts": receipts,
            "network_called": network_called,
            "request_count": request_count,
            "question_count": question_count,
            "token_estimate": token_total,
            "context_budget": int(self.config.get("context_budget", 6000)),
            "cached": cached_any,
            "quota_denied": quota_denied,
            "invalid_answers": invalid_answers,
            "inference_succeeded": inference_succeeded,
            "test_mode": test_mode,
            "secret_detected": secret_detected,
            "public_goal": effective_public,
            "no_deletion": True,
            "alignment": alignment,
            "question_id_map": question_id_map,
            "selector_version": self.VERSION,
        }
        if active_refused:
            result["active_refused"] = active_refused
        if self.receipt_sink:
            try:
                self.receipt_sink(dict(result, task_id=task_id))
            except Exception as error:
                result["receipt_sink_error"]=str(error)[:300]
                result["audit_durable"]=False
        return result

    @staticmethod
    def _validate_answer(ans, spec):
        if not isinstance(ans, dict) or ans.get("type") != "choice":
            return False, "malformed"
        crit = spec["criteria"]
        if ans.get("choice") not in crit:
            return False, "unknown_choice"
        conf = ans.get("confidence")
        if isinstance(conf, bool) or not isinstance(conf, (int, float)):
            return False, "bool_or_nonnumeric_confidence"
        if not math.isfinite(float(conf)) or not 0 <= float(conf) <= 1:
            return False, "nonfinite_or_out_of_range"
        probs = ans.get("probabilities", {})
        if set(probs) != set(crit):
            return False, "probability_keys_mismatch"
        for pv in probs.values():
            if isinstance(pv, bool) or not isinstance(pv, (int, float)) or not math.isfinite(float(pv)) or not 0<=float(pv)<=1:
                return False, "nonfinite_probability"
        if abs(sum(float(x) for x in probs.values()) - 1.0) > 0.02:
            return False, "probability_sum_off"
        return True, None
