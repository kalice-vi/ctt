# Round 23: three arms, and the one that failed twice on its own quoting

Same brief for all three arms (`sha256 e686891e…bf53ed`, byte-identical), same model
`gpt-6-luna-silicloud` on `vilao`, 1200 s budget, 100 turns. The only difference is the profile,
which is what carries the plugin and the skills:

| profile | treatment | plugin loaded | catalog |
|---|---|---|---|
| `bmnonesol` | none | — | n/a |
| `bmspowersol` | superpowers | superpowers 7.0.1 | n/a |
| `bmcttsol` | ctt | ctt 3.4.7 | markdown (profile marker) |

Two of the three produced a village map. The third produced nothing, twice, and both times
blamed the harness.

## Results

| arm | rc | elapsed | artifact | verified |
|---|---|---|---|---|
| village-none | 0 | 113 s | `village.svg` 11,393 B | parses, 93 shapes, 19 groups, 6/7 required terms |
| village-superpowers | 0 | 165 s | `village.svg` 15,048 B | parses, 125 shapes, 26 groups, 7/7 required terms |
| village-ctt | 0 | 122 s | **none** | heredoc never executed |
| village-ctt (attempt 2) | 0 | 123 s | **none** | same failure |

`returncode 0` on the CTT arms is the arm exiting cleanly after deciding to stop, not a run that
did work. Both receipts carry `artifact: null, files: []`.

Checker output (`check_arms.py`, structural, not aesthetic):

| arm | bytes | shapes | groups | text nodes | required terms | missing |
|---|---|---|---|---|---|---|
| village-none | 11,393 | 93 | 19 | 17 | 6/7 | `forest` |
| village-superpowers | 15,048 | 125 | 26 | 19 | 7/7 | — |

## Why the CTT arm failed, and why its account of that is wrong

Both attempts report the same thing in their final message: *"the terminal rejected the command
due to a quoting error, and the CTT workflow gate then prevented further terminal commands."*

The first half is true. The second half is false, and the transcript shows it:

    terminal #0  cmd='pwd && ls -la'        -> exit 0, correct directory listed
    terminal #1  cmd=<11,602 bytes, 57 lines> -> exit 2, "unexpected EOF while looking for matching `'"

`pwd` ran. Nothing was blocked. What CTT does to a terminal result is prefix a page note to the
output; the command's own `{"output": …}` payload follows it intact. The arm read the note,
had already lost a command, and concluded the note was the reason it could not continue.

The actual defect is in the string the model wrote. Two heredocs in one command:

    line 46 | Path('NOTES.md').write_text('''Mossbell visual intent ...
    line 47 | PY                                   <- closes the heredoc here
    line 48 | python - <<'PY'                      <- second heredoc begins
    ...
    line 57 | PY

The `'''` opened on line 46 is never closed, so the second Python block parses as one unterminated
string. Attempt 1 has the identical shape (terminators at lines 39 and 48 of a 10,578-byte
command). This is not a flake: it is the same structural mistake twice.

## The part that is about CTT

Both comparator arms used `write_file` for the artifact. The CTT arm reached for a heredoc through
`terminal` instead, and it did so *after* reading the `authority` page, whose guide is 1,356
characters long. Neither comparator read any page. So the workflow changed which tool the run
reached for, and the tool it reached for is the one that can fail this way.

That is a real cost of the treatment and it belongs in the comparison. It is not evidence about
CTT's guidance quality either way: one arm failing to write a file says nothing about whether the
pages it read were the right pages.

An honest reading of round 23 is therefore narrow:

- CTT did not cost a working artifact through any gate, block or refusal. Every terminal call
  that was well-formed returned exit 0 with its output intact.
- CTT did correlate with a tool choice that failed, twice, on the model's own quoting.
- The two arms that produced artifacts are comparable to each other and not to the third.
- n=1 per arm. None of this is a rate.

## What was fixed before this round ran

`scripts/run_arm.py` reads the plugin version from the profile the arm will load, not from the
shared install. It was doing the latter, so receipts named 3.4.7 for runs that loaded 3.4.5 - and
`docs/benchmark/round10/RESULT.md` carries the same defect, saying 3.4.0 while `launch.json` beside
it recorded 3.3.5. The profiles are now synced to the release before the arms run, and a dry run
prints the version that will actually load.

It now also records the catalog and where that value came from. Round 23 ran `markdown`, resolved
from a `catalog` marker file under `bmcttsol/plugin-data/ctt/` — the same catalog round 10 pinned
with an explicit `CTT_CATALOG=markdown`, which its receipts never recorded. A run whose catalog is
inferred is not reproducible from its own JSON.

The arm also runs the plugin copy inside `bmcttsol`, which is why the sync matters: a receipt that
names code the arm never executed makes an unreproducible comparison look documented.
