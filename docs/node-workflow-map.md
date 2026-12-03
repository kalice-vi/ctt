# Node x workflow map

| node | workflows | has mandatory text |
|---|---|---|
| `authority` | 25 | - |
| `contract` | 25 | - |
| `delivery` | 25 | - |
| `delivery-emit` | 25 | - |
| `review-process` | 25 | yes |
| `review-visual` | 25 | yes |
| `design-plan` | 11 | yes |
| `design-projection` | 11 | - |
| `design-visual` | 11 | - |
| `research` | 11 | - |
| `research-unavailable` | 10 | - |
| `test` | 10 | - |
| `test-unverified` | 10 | - |
| `build-verify` | 8 | - |
| `build-write` | 8 | - |
| `data-work` | 6 | - |
| `source-work` | 6 | - |
| `marketing` | 2 | - |
| `debugging` | 1 | - |
| `json-contract` | 1 | - |
| `policy` | 1 | - |
| `reflection` | 1 | - |
| `review-input` | 1 | yes |
| `review-output` | 1 | yes |

## Why this matters

The review requirement was first written into `review-input`/`review-output`, which 1 of 25
workflows uses, so a run selecting `creative-asset` never saw it. `review-process` and
`review-visual` are used by all 25: wording that must hold for every task belongs on the
universal nodes - `authority`, `contract`, `review-process`, `review-visual`, `delivery`, `delivery-emit`.
