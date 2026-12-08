# The receipts behind §1 of the plan

The plan's opening table was called out by a reader as asserted without receipts, which is fair:
the numbers lived in a scratch directory outside the repository. They are copied in here, unedited,
and this page is the index. Every row below is read from the JSON named beside it; nothing is retyped.

| receipt | arm | elapsed | artifact | model | profile | rc | commit |
|---|---|---|---|---|---|---|---|
| `r67-pelican-ctt.json` | pelican-ctt | 1380.3 s | 3910 B | gpt-6-luna-silicloud | bmcttsol | 0 | `90e6ae0` |
| `r67-village-ctt.json` | village-ctt | 1581.8 s | 9935 B | gpt-6-luna-silicloud | bmcttsol | 0 | `0393eb1` |
| `r68-pelican-skill.json` | pelican-skill | 152.8 s | 3025 B | gpt-6-luna-silicloud | bmskillsol | 0 | `5f1456d` |
| `r70-pelican-goal.json` | pelican-goal | 466.3 s | 4718 B | gpt-6-luna-silicloud | bmgoalsol | 0 | `dc99be8` |
| `r71-pelican-goal.json` | pelican-goal | 124.5 s | 3718 B | gpt-6-luna-silicloud | bmgoalsol | 0 | `6819ff8` |

## What these receipts do **not** establish

- They cover **one topic** (pelican). The three-topic measurement is P2 and has not been run; that is
  why criterion 9 is graded unverified rather than passed.
- `none` and `superpowers` receipts for this round are not among them, so the comparison in §1 against
  those arms rests on the blind-review file, not on a receipt per arm.
- A receipt records what a run cost and produced. It does not say the artifact is good; the blind
  review does that, and `BLIND-10-REVIEWER.json` is copied beside these for that reason.
