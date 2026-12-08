# The receipts behind §1 of the plan

The plan's opening table was called out by a reader as asserted without receipts, which was fair.
The receipts are copied in here unedited and this page is the index. Every row is read from the JSON
named beside it; nothing is retyped.

| receipt | arm | elapsed | artifact | model | profile | rc | commit |
|---|---|---|---|---|---|---|---|
| `r64-pelican-none.json` | pelican-none | 82.0 s | 4426 B | gpt-6-luna-silicloud | bmnonesol | 0 | `f0f5352` |
| `r64-pelican-superpowers.json` | pelican-superpowers | 86.1 s | 4938 B | gpt-6-luna-silicloud | bmspowersol | 0 | `f0f5352` |
| `r67-pelican-ctt.json` | pelican-ctt | 1380.3 s | 3910 B | gpt-6-luna-silicloud | bmcttsol | 0 | `90e6ae0` |
| `r67-village-ctt.json` | village-ctt | 1581.8 s | 9935 B | gpt-6-luna-silicloud | bmcttsol | 0 | `0393eb1` |
| `r68-pelican-skill.json` | pelican-skill | 152.8 s | 3025 B | gpt-6-luna-silicloud | bmskillsol | 0 | `5f1456d` |
| `r70-pelican-goal.json` | pelican-goal | 466.3 s | 4718 B | gpt-6-luna-silicloud | bmgoalsol | 0 | `dc99be8` |
| `r71-pelican-goal.json` | pelican-goal | 124.5 s | 3718 B | gpt-6-luna-silicloud | bmgoalsol | 0 | `6819ff8` |

## What these receipts do **not** establish

- They cover **one topic** (pelican). The three-topic measurement is P2 and has not been run; that is
  why criterion 9 is graded unverified rather than passed.
- A receipt records what a run cost and produced. It does not say the artifact is good;
  `BLIND-10-REVIEWER.json` is the record for that and is copied beside these.
- The comparator arms come from **round 64**, the plugin arms from rounds 67-71. They are not the same
  round, so a cross-arm reading has to account for that rather than treating them as one experiment.
