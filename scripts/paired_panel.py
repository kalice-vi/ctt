#!/usr/bin/env python3
"""Paired comparison panel: show two artifacts, ask which is better. One bit per ballot.

The independent-score panel in vision_panel.py cannot resolve small differences — ten ballots of a
free-tier vision model gave byte-identical score vectors across two different arms, and every gap's
95% interval contained zero. A preference does not suffer scale compression: it has no scale. Thirty
paired ballots give a win rate with a binomial interval, which is a statement about direction rather
than a difference of two noisy means.
"""
import argparse
import base64
import json
import os
import pathlib
import random
import sys
import time
import urllib.error
import urllib.request

ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "nvidia/nemotron-3.5-super-vl:free"

PROMPT = """You are an independent visual reviewer, reviewer #{n} of {total}. You have no stake in
either artifact and no knowledge of how either was made.

Two images of the same subject are attached, in the order they appear below. Grade them against the
brief.

BRIEF (verbatim):
{brief}

FIRST image: {first}
SECOND image: {second}

Answer three questions.

1. Which of the two better satisfies the brief — the FIRST or the SECOND? Judge only the brief, not
   which looks more polished in general.
2. Name the single most damaging flaw in the one you rejected, in one sentence.
3. Say how confident you are: HIGH, MEDIUM or LOW.

Reply with exactly these lines and nothing else.

BETTER: FIRST
FLAW: one sentence about the rejected one
CONFIDENCE: HIGH"""


def env(key: str) -> str:
    for line in pathlib.Path(os.path.expanduser("~/AppData/Local/hermes/.env")).read_text(
        encoding="utf-8"
    ).splitlines():
        if line.strip().startswith(key + "="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit(f"missing {key} in .env")


def ask(token: str, prompt: str, images: list[pathlib.Path], max_tokens: int = 2000) -> str:
    content: list[dict] = [{"type": "text", "text": prompt}]
    for img in images:
        b64 = base64.b64encode(img.read_bytes()).decode()
        content.append({"type": "image_url", "image_url": {"url": "data:image/png;base64," + b64}})
    payload = {
        "model": MODEL,
        "max_tokens": max_tokens,
        "reasoning": {"effort": "minimal"},
        "messages": [{"role": "user", "content": content}],
    }
    req = urllib.request.Request(
        ENDPOINT,
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://hermes.local",
            "X-Title": "ctt-paired-panel",
        },
    )
    with urllib.request.urlopen(req, timeout=300) as r:
        body = json.load(r)
    msg = body["choices"][0]["message"]
    text = (msg.get("content") or "").strip()
    if not text:
        raise ValueError(f"no content (finish={body['choices'][0].get('finish_reason')})")
    return text


def parse(text: str, first_is: str, second_is: str) -> dict:
    """Return which arm won. first_is/second_is are arm names, so a reviewer's literal FIRST/SECOND
    maps to an arm without the caller needing to unshuffle."""
    got: dict[str, object] = {}
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("BETTER:"):
            got["choice"] = s.split(":", 1)[1].strip().upper()
        elif s.startswith("FLAW:"):
            got["flaw"] = s.split(":", 1)[1].strip()
        elif s.startswith("CONFIDENCE:"):
            got["confidence"] = s.split(":", 1)[1].strip().upper()
    missing = {"choice", "flaw"} - set(got)
    if missing:
        raise ValueError(f"unparsed fields {sorted(missing)}: {text[:200]!r}")
    choice = str(got["choice"])
    if not (choice.startswith("FIRST") or choice.startswith("SECOND")):
        raise ValueError(f"choice not FIRST/SECOND: {choice!r}")
    got["winner"] = first_is if choice.startswith("FIRST") else second_is
    return got


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True, help="JSON: {brief, arm_a, image_a, arm_b, image_b, ballots?}")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv[1:])

    man = json.loads(pathlib.Path(args.manifest).read_text(encoding="utf-8"))
    brief = man["brief"]
    arm_a, arm_b = man["arm_a"], man["arm_b"]
    img_a, img_b = pathlib.Path(man["image_a"]), pathlib.Path(man["image_b"])
    total = int(man.get("ballots", 30))
    seed = int(man.get("seed", 1))

    for p in (img_a, img_b):
        if not p.exists():
            print(f"no image at {p}", file=sys.stderr)
            return 2

    token = env("OPENROUTER_API_KEY")
    ballots, failures = [], []
    for n in range(1, total + 1):
        # Position is a real bias in vision models, so it is randomised per ballot and the assignment
        # is recorded. A result that depends on which slot an arm occupied is not a result.
        rng = random.Random(seed * 7919 + n)
        a_first = rng.random() < 0.5
        first_is = arm_a if a_first else arm_b
        second_is = arm_b if a_first else arm_a
        images = [img_a, img_b] if a_first else [img_b, img_a]
        prompt = PROMPT.format(n=n, total=total, brief=brief, first=first_is, second=second_is)
        try:
            text = ask(token, prompt, images)
            b = parse(text, first_is, second_is)
            b["n"] = n
            b["first"] = first_is
            ballots.append(b)
            print(f"  #{n} {b['winner']} ({b.get('confidence','?')})")
        except (urllib.error.URLError, urllib.error.HTTPError, ValueError, KeyError, OSError) as e:
            failures.append({"n": n, "error": str(e)[:300]})
            print(f"  #{n} FAILED {str(e)[:80]}", file=sys.stderr)
        time.sleep(1.5)

    wins = sum(1 for b in ballots if b["winner"] == arm_a)
    n_ok = len(ballots)
    out = {
        "model": MODEL,
        "arm_a": arm_a,
        "arm_b": arm_b,
        "ballots_requested": total,
        "ballots_ok": n_ok,
        "wins_a": wins,
        "wins_b": n_ok - wins,
        "win_rate_a": round(wins / n_ok, 4) if n_ok else None,
        "confidence_split": {
            c: sum(1 for b in ballots if b.get("confidence") == c) for c in ("HIGH", "MEDIUM", "LOW")
        },
        "first_slot_win_rate": round(
            sum(1 for b in ballots if b["winner"] == b["first"]) / n_ok, 4
        )
        if n_ok
        else None,
        "ballots": ballots,
        "failures": failures,
    }
    pathlib.Path(args.out).write_text(json.dumps(out, indent=2), encoding="utf-8")

    print(f"\n{arm_a} {wins}  vs  {arm_b} {n_ok - wins}   (n={n_ok}, {len(failures)} failed)")
    if out["win_rate_a"] is not None:
        print(f"win rate for {arm_a}: {out['win_rate_a']:.3f}")
    print(f"first-slot win rate: {out['first_slot_win_rate']} (0.500 means no position bias)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
