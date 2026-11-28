# Two isolated pelican SVG runs: with and without CTT

This is a small, **unscored illustration**, not a claim that CTT improves drawing quality or a result in the official [pelican-bench](https://github.com/delirious6423/pelican-bench) leaderboard. The two SVGs are the actual artifacts from one fresh Hermes session per condition. Both used the same user prompt, model and provider. There was no blind human rating and no repeated seeded sampling.

## Reproducible task and extraction boundary

The prompt is copied exactly from [pelican-bench's pinned `pelican.py`](https://github.com/delirious6423/pelican-bench/blob/07d7f7b26f825fb6c928fdf9b8b0ae87881861e8/harness/pelican.py):

> Generate an SVG of a pelican riding a bicycle

We applied its **v1-first-balanced-svg** rule to the final visible answer, without adding or repairing markup. This matters: the baseline agent saved a valid SVG to a file but replied with a file path only, so its *visible-answer extraction status is `none`*. The CTT agent saved a valid SVG and also included a complete SVG in its final answer, so its extraction status is `complete`. Both files are shown below as **agent-created artifacts**; the baseline file must not be counted as a passing output under the upstream extraction rule.

| Observation, one run per condition | Without CTT | With CTT |
|---|---:|---:|
| Hermes version | v0.23.4 | v0.23.4 |
| Main model / provider | `gpt-6-sol` / `vilao` | `gpt-6-sol` / `vilao` |
| CTT plugin loaded | No | Yes, source-only v3.0.0 at [`f81e67b`](https://github.com/kalice-vi/ctt/tree/f81e67b3ce184213a85e6ec618d9e3b2660de406) |
| Same exact user prompt | Yes | Yes |
| Complete SVG in final answer (upstream rule) | **No** (`none`) | **Yes** (`complete`) |
| Saved SVG file, well-formed XML, browser-rendered | Yes | Yes |
| Unsafe construct flags from pinned `pelican.svg_flags` | None reported | None reported |
| Agent main-model API calls | 9 | 25 |
| Agent-reported input / output tokens | 38,938 / 21,537 | 68,191 / 20,402 |
| End-to-end agent elapsed time | 228.779 s | 318.149 s |
| CTT mission state at capture | Not applicable | `verifying` (not closed) |
| Blind human score | **Not measured** | **Not measured** |

The source SVGs are [without CTT](https://raw.githubusercontent.com/kalice-vi/ctt/6aaa4d237c389f6826aef327cd3e6c51447fddfc/pelican-without-ctt.svg) and [with CTT](https://raw.githubusercontent.com/kalice-vi/ctt/6aaa4d237c389f6826aef327cd3e6c51447fddfc/pelican-with-ctt.svg). The files are unmodified copies of the generated artifacts (SHA-256: `e97c10763e12c6d6e3b41174c87493521280c99460a0a3103acf724fc2bc4caf` and `00ace3f9acd083ac39fc7ceea76bec86d9a6e6461436165f1b9a82c37ae0e8f1`, respectively). Their copyright is the producing model's output; no upstream example image was copied.

## What this comparison cannot tell you

- Upstream [methods](https://github.com/delirious6423/pelican-bench/blob/07d7f7b26f825fb6c928fdf9b8b0ae87881861e8/docs/METHODS.md) use direct streaming model calls, no client-supplied system instruction, configured seeds/efforts, a Linux bubblewrap/librsvg renderer and blind scoring. Here, Hermes added agent instructions and tools, the runs had no matched seed, and rendering was checked in a browser on Windows. These are **not** two cells from that dataset and are not an official pelican-bench score.
- Fresh isolated Hermes homes had the same minimal model/provider and tool surface, except the candidate enabled CTT. Both had memory and other optional user plugins disabled. CTT itself adds prompts, tools and auxiliary decisions, so the conditions do **not** have equal total prompt size or inference-call count. Token counts above are the agent's main-model counters; CTT auxiliary decision calls are not included in them. A zero/unknown cost field was not treated as free usage.
- The baseline agent chose an absolute output path outside its isolated home; the file was read and copied as observed, not retroactively relocated or attributed to an isolated workspace. The CTT agent's SVG stayed under its isolated task directory. No private path is included in the published SVGs.
- The CTT run produced its SVG and an inline answer, but the plugin's own mission had not reached a successful `done` state when captured. Its Verify entry alone is not proof of full CTT workflow completion.
- Two images from one sample per side cannot establish a quality winner, reliability, causal benefit, token savings or cost savings. Inspect the images and the omissions above rather than treating a pretty preview as a measured result.

The generated SVGs were parsed as XML, inspected for scripts/handlers/external references using the pinned upstream flags, and opened independently in a browser. This is a **different render check**, not a claim that the upstream sandbox renderer ran on Windows. For a proper CTT impact study, use several matched prompts and independent blinded graders, track raw final-answer extraction failures, and measure total main + auxiliary inference usage and task closure.
