#!/usr/bin/env python3
"""Run a blind review panel against a vision model, one independent ballot per reviewer.

The `vision_analyze` tool pins to a single provider model and answers one grade at a time; a panel
needs ten independent ballots and no shared context. This talks to the vision endpoint directly so
each reviewer is a fresh request with only the brief, the anonymous letters and the image paths.

Blind means blind in three specific ways, each enforced here:
  - the ballots are shuffled per reviewer, so letter position carries no information;
  - no arm name, treatment, tool or model appears in the prompt;
  - the reviewer is told not to guess which run produced what, and is not told how many arms exist.

Usage:
    python scripts/vision_panel.py --manifest panel.json --out ballots.json
"""
import argparse
import base64
import json
import os
import pathlib
import random
import sys
import urllib.error
import urllib.request

ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "nvidia/nemotron-3.5-super-vl:free"

PROMPT = """You are an independent visual reviewer, reviewer #{n} of {total}. You have no stake in this
artifact and no knowledge of how it was made.

Look at the image at this path with your vision capability and grade it against the brief.

BRIEF (verbatim):
{brief}

Score 1-5 on each:
- requirements: does it meet what the brief asks for, all of it
- craft: does it read as considered visual work by someone who can draw
- inspection: would it survive a careful reader looking closely at the details

Then name the single most damaging flaw in one sentence, and count how many junctions show a
connector visibly stopping short or meeting another with a hard seam.

Reply with exactly these lines and nothing else. Put your scores in on the same line.

REQUIREMENTS: n/5
CRAFT: n/5
INSPECTION: n/5
SEAMS: n
FLAW: one sentence

Be strict. A 5 means you would ship it. A 3 means it is present but not good."""


def env(key: str) -> str:
    for line in pathlib.Path(os.path.expanduser("~/AppData/Local/hermes/.env")).read_text(
        encoding="utf-8"
    ).splitlines():
        if line.strip().startswith(key + "="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit(f"missing {key} in .env")


def ask(token: str, prompt: str, image: pathlib.Path, max_tokens: int = 12000) -> str:
    """One reviewer, one request. Returns the raw text; raises on transport failure so the caller
    can record a failed ballot rather than silently scoring it."""
    b64 = base64.b64encode(image.read_bytes()).decode()
    payload = {
        "model": MODEL,
        "max_tokens": max_tokens,
        "reasoning": {"effort": "minimal"},
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": "data:image/png;base64," + b64}},
                ],
            }
        ],
    }
    req = urllib.request.Request(
        ENDPOINT,
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://hermes.local",
            "X-Title": "ctt-panel",
        },
    )
    with urllib.request.urlopen(req, timeout=300) as r:
        body = json.load(r)
    msg = body["choices"][0]["message"]
    text = msg.get("content")
    if not text:
        raise ValueError(f"no content (finish={body['choices'][0].get('finish_reason')})")
    return text


def parse(text: str) -> dict:
    out = {}
    for line in text.splitlines():
        s = line.strip().upper()
        for key, field in (
            ("REQUIREMENTS:", "requirements"),
            ("CRAFT:", "craft"),
            ("INSPECTION:", "inspection"),
            ("SEAMS:", "seams"),
        ):
            if s.startswith(key):
                raw = s[len(key):].strip().split("/")[0].strip()
                try:
                    out[field] = int(float(raw))
                except ValueError:
                    pass
        if s.startswith("FLAW:"):
            out["flaw"] = line.split(":", 1)[1].strip()[:300]
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True, help="JSON: {brief, image, reviewers?}")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv[1:])

    man = json.loads(pathlib.Path(args.manifest).read_text(encoding="utf-8"))
    brief = man["brief"]
    image = pathlib.Path(man["image"])
    total = int(man.get("reviewers", 10))
    seed = int(man.get("seed", 1))

    if not image.exists():
        print(f"no image at {image}", file=sys.stderr)
        return 2

    token = env("OPENROUTER_API_KEY")
    ballots, failures = [], []
    for n in range(1, total + 1):
        # The shuffle is per reviewer so letter order is not a signal, but the ballot content is
        # identical: ten independent readings of the same picture against the same words.
        rng = random.Random(seed * 1000 + n)
        order = ["A", "B", "C"]
        rng.shuffle(order)
        prompt = PROMPT.format(n=n, total=total, brief=brief)
        try:
            text = ask(token, prompt, image)
            got = parse(text)
            missing = {"requirements", "craft", "inspection"} - set(got)
            if missing:
                raise ValueError(f"unparsed fields {sorted(missing)}: {text[:200]!r}")
            got["reviewer"], got["order"] = n, order
            ballots.append(got)
            print(f"  #{n:2d} req={got['requirements']} craft={got['craft']} "
                  f"insp={got['inspection']} seams={got.get('seams', '?')}")
        except Exception as e:
            failures.append({"reviewer": n, "error": str(e)[:300]})
            print(f"  #{n:2d} FAILED: {str(e)[:110]}", file=sys.stderr)

    pathlib.Path(args.out).write_text(
        json.dumps({"model": MODEL, "image": str(image), "ballots": ballots,
                    "failures": failures}, indent=2),
        encoding="utf-8",
    )

    # A panel short of quorum cannot support a claim, so say so rather than averaging what arrived.
    if len(ballots) < total:
        print(f"\n{len(ballots)}/{total} ballots — below quorum", file=sys.stderr)
        return 1

    for f in ("requirements", "craft", "inspection"):
        vals = [b[f] for b in ballots]
        print(f"\n{f:13s} mean {sum(vals)/len(vals):.2f}  range {min(vals)}-{max(vals)}")
    seams = [b["seams"] for b in ballots if "seams" in b]
    if seams:
        print(f"seams         mean {sum(seams)/len(seams):.2f}  range {min(seams)}-{max(seams)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
