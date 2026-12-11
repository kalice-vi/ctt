# r527 acceptance checklist

Run: `python scripts/run_arm.py village-three-tier --round 527 --budget 5400 --max-turns 100`
Source: `fa97dc8` (catalogue + launcher fixed). Receipt written on completion.

## Confirmed so far, read from the live run

| check | evidence | state |
|---|---|---|
| Budget reaches the child | no `wrap-up notice` at 1,441–1,595 s as in r525; run passed 1,459 s with 129 messages and kept working | **pass** |
| Tier descent is real | reads: `gates/root.md` → `gates/creative.md` → `workflows/creative-asset.md` → one node at a time | **pass** |
| Criteria are sourced | 13 Tier 1 + 2 Tier 2 before any artifact; 3 opened references (Unity, Level Design Book, D&D Beyond); `parts:`, `added:`, `changed:`/`confirmed:`/`unknowns:` all present | **pass** |
| Input reviewer is independent and real | `delegate_task` spawned; verdict `Revise before approval`; named 8 concrete gaps (canvas, labels, vector/offline, originality, scope, welcoming, provenance, art direction) | **pass** |
| Input review terminates | 2 primary reviews + 1 bounded check, then `loop: 2` recorded and the run advanced to build | **pass** |
| Row records are ticked, not heading-only | `- [x] 1 / 2 / 3` with `did:` / `saw:` / `gap:` | **pass** |

## Still to verify when the run ends

- [ ] rows 4–10 present, in order, with no number absent
- [ ] `build-verify` record carries `ran:` / `output:` / `verdict:` / `residual:`
- [ ] artifact exists, `viewBox="0 0 1200 800"`, renders offline with no external references
- [ ] output reviewer is a real `delegate_task` with a verdict that is not self-graded
- [ ] delivery states `Tier 2: n/m done` in the required shape
- [ ] `workflow-audit` names real friction rather than restating the steps

## Panel, and the mistake not to repeat

The r524 village panel was assembled by hand. `scripts/blind_review.py` and `scripts/tally_blind.py`
already exist and already fix the four defects that hand assembly reintroduced: NOTES copied into the
package, inconsistent renders, mapping in the reviewer's directory, and a ranking asked for where the
goal asks for a margin. Every panel from now on runs through those two scripts:

```bash
python scripts/blind_review.py --round 527 --topics village --arms three-tier none superpowers \
    --seed 20261211 --reviewers 10
python scripts/tally_blind.py --round 527 --answers <answers glob> --target three-tier
```

The target arm is the one being judged; the rule (first-place minimum, requirements lead) is read from
the mapping file the generator wrote, so it cannot be adjusted after the answers arrive.

## Condition 1 still needs all three topics

One topic cannot support "2 SVG and 1 animated SVG notably better". Village is the first; harbour and
pelican follow once the CTT arm for each has been run under the same corrected launcher.
