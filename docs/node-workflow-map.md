# Node x workflow map

generated: 25 workflows parsed

| node | workflows | mandatory text |
|---|---|---|
| `authority` | 25 | - |
| `build-verify` | 25 | - |
| `build-write` | 25 | - |
| `contract` | 25 | - |
| `delivery` | 25 | - |
| `delivery-emit` | 25 | - |
| `design-plan` | 25 | yes |
| `policy` | 25 | - |
| `research` | 25 | - |
| `review-input` | 25 | yes |
| `review-output` | 25 | yes |
| `review-process` | 25 | yes |
| `review-visual` | 25 | yes |
| `design-projection` | 11 | - |
| `design-visual` | 11 | - |
| `research-unavailable` | 10 | - |
| `test` | 10 | - |
| `test-unverified` | 10 | - |
| `data-work` | 6 | - |
| `source-work` | 6 | - |
| `marketing` | 2 | - |
| `debugging` | 1 | - |
| `json-contract` | 1 | - |
| `reflection` | 1 | - |

## The seven mandated steps, and where they live

| step | node | workflows |
|---|---|---|
| 1 choose workflow | gate router (data) | 25 |
| 2 read policy | `policy` | 25 |
| 3 research first | `research` | 25 |
| 4 plan with 3-tier criteria | `design-plan` | 25 |
| 5 input review of tiers 1-2 | `review-input` | 25 |
| 6 build / test / fix | `build-write`,`build-verify` | 25 |
| 7 output review of tiers+artifact | `review-output` | 25 |

Every workflow now carries all seven, and the review requirement also sits on `review-process`
and `review-visual`, which were already universal.
