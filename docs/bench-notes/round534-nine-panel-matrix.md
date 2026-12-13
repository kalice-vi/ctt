# Round 534 — historical panel, acceptance withdrawn

## Correction

The previous report over-interpreted the instrument and described 90 responses as 90 valid independent reviews. That is not supported. There were 90 API responses and zero recorded transport failures, but two response records contain scores of zero outside the requested 1–5 range: `pelican-none` reviewer 4 and `pelican-three-tier` reviewer 3. There are 88 in-range response records, not a complete valid ten-reviewer panel for every topic. Raw response JSON is preserved locally outside the pruned scratch directory.

The independent-score script also showed one still per SVG. It cannot grade required animation from that one still. A harbour reviewer explicitly rejected an artifact because no animation was visible; that criticism is not established by the image it was shown. No new pass threshold is retroactively applied to these responses.

## The matrix

Historical unvalidated aggregate of ten API responses per cell. Two pelican responses contain zero scores outside the requested 1–5 scale. Values are retained for traceability, not valid acceptance results.

| Subject | Arm | requirements | craft | inspection | mean |
|:---|:---|:---:|:---:|:---:|:---:|
| village | Hermes only | **4.50** | 3.90 | 3.10 | **3.83** |
| village | + Superpowers | 3.70 | 3.80 | 2.90 | 3.47 |
| village | + CTT | 4.40 | 3.90 | 3.10 | 3.80 |
| harbour | Hermes only | **2.10** | 3.90 | 3.10 | **3.03** |
| harbour | + Superpowers | 1.90 | 3.60 | 2.80 | 2.77 |
| harbour | + CTT | **2.10** | 3.60 | 2.90 | 2.87 |
| pelican | Hermes only | 2.10 | 2.90 | 2.30 | 2.43 |
| pelican | + Superpowers | 2.00 | **3.80** | **2.90** | **2.90** |
| pelican | + CTT | **2.40** | 3.30 | 2.50 | 2.73 |

## What the historical arithmetic says

On the unvalidated aggregate, CTT trails the highest mean comparator on every topic. Its requirements score loses village, ties harbour, and leads pelican: one lead, one tie, one loss, not two wins. Under the original +1.0 margin rule, no topic establishes the requested superiority. Because the panel contains invalid scores and incomplete visual evidence, it is not a clean final acceptance panel.

## Claims withdrawn

- **“The +1.0 rule is impossible.”** False. The highest observed mean was 3.8333; adding 1.0 requires 4.8333, which is below 5. The criterion is demanding, not mathematically unreachable. An observed sample maximum is not a ceiling on future results, and the threshold is not lowered after seeing a failed run.
- **“Equal sorted score distributions prove a broken reviewer.”** False. Two different artifacts can receive identical coarse ratings. Sorting also discards any reviewer pairing. This observation can motivate calibration, not diagnose an instrument defect or exact artifact equality.
- **“Every reported interval is a paired 95% confidence interval.”** False. The calculation combined separate sample variances as an independent-samples normal approximation; no matched reviewer covariance was measured. Ten repeated calls to one model are not ten human judges or ten independent generation runs. Best-comparator selection and shared-model dependence were not accounted for. The numeric intervals are withdrawn as confirmatory evidence.
- **“264 ballots detect 0.10 at 95% confidence.”** Unsupported. The calculation targeted an approximate normal-interval width using an averaged empirical standard deviation; it specified no statistical power, assumed independence, and did not account for multiple topics or comparator selection. It is not a validated sample-size requirement.
- **“A free-tier reviewer quadruples variance / forced choice removes bias.”** Not measured. Score compression, model quality and positional bias are possible issues to test, not established causes. Forced choice can hide ties and still needs blinded inputs and calibration.
- **“The CTT artwork is better or worse in population.”** Neither conclusion follows from these particular repeated model ratings. The narrower supported conclusion is: the required markedly-better result was not established on this attempt.

## Next valid review

Keep the published failing result and the original acceptance threshold. For the next candidate set, use ten real isolated subagents, neutral lettered packages without author notes or arm names, full renders at a common intrinsic viewport, and multiple motion samples plus source checks where necessary. Persist each raw answer and unique child/session provenance. A pairwise explanation may supplement scores; it does not replace the original margin rule or turn a slight preference into “markedly better.”

A candidate comparison using saved comparators from an earlier round must disclose that provenance. It is not a synchronized nine-run causal experiment. Missing or unverified visual evidence remains a gap; XML PASS alone is not artwork acceptance.
