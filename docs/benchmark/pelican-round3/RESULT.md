# Pelican arm, round 3: the three-tier architecture is never reached

Three isolated arms, one brief, one model (`gpt-6-luna-silicloud`), identical turn and time
ceilings. Comparators frozen from round 2; only the CTT arm was re-run.

| | pelican-none (frozen) | pelican-superpowers (frozen) | pelican-ctt (new) |
|---|---|---|---|
| elapsed | 372.5 s | 119.5 s | **163.3 s** |
| `index.html` | 8,125 B | 6,179 B | 4,972 B |
| returncode / timeout | 0 / no | 0 / no | 0 / no |
| `matches_release` | — | — | **true**, 485 files |

Moved capture window, all arms at 24 s / 193 frames: CTT moves the least
(motion energy 1.43 against 2.21 and 1.62; motion area 3.22 % against 5.09 % and 4.16 %).

## What the CTT arm actually did

18 observed calls, and not one `ctt_task` or `ctt_workflow` reached the runtime:

```
pyramid: selection={}  current_page=null  completed_pages=[]  gate_id=root
plan.steps: []
status: active   verification: pending
```

Its eleven bridge calls all carry `"arguments": {}`:

```
 3. tool_call  ctt_task     {}   refused: missing required argument(s): action
 4. tool_call  ctt_workflow {}   refused: missing required argument(s): action
 5. tool_call  ctt_task     {}   refused
 ...
12. tool_call  ctt_workflow {}   refused
16. tool_call  ctt_workflow {}   refused
17. write_file -> index.html
```

Three distinct shapes across eleven attempts, all of them empty:

```
[{"name":"ctt_task","arguments":{}}]        x 5   (key order varies)
[{"arguments":{},"name":"ctt_workflow"}]    x 6
```

The same model drove `terminal`, `read_file` and `write_file` with correct arguments on the
first try in the same session. It repeated the empty call eleven times and never varied it,
then wrote the artifact by hand.

## What this rules out, and what it does not

**Ruled out.** The tools are registered correctly: `required: ['action']`, a full enum, and
`ctt` is in the profile's `platform_toolsets.cli`. `menu`, `select` and `page` all answer
correctly when called directly in a probe against the same catalogue and the same tree.

**Ruled out, and this corrects an earlier claim of mine.** I said `tool_describe` truncates the
schema at 280 characters. It does not — `dispatch_tool_describe` in `tools/tool_search.py`
returns the whole schema. The 280 characters I was reading is
`str(payload.get("summary") or "")[:280]` inside `ctt_runtime.record_tool`: CTT's own journal
entry, not what the model received. The claim was wrong and is withdrawn.

**Not established.** Why the arguments arrive empty. The remaining difference between the tools
that work and the tools that do not is schema complexity — `read_file` has three or four
parameters, `ctt_task` has seventeen and `ctt_workflow` twelve actions over fourteen parameters,
both with `additionalProperties: false`. That is a hypothesis, not a finding.

## Guidance changes carried in this commit

These were made before the run and are kept, but none of them can address the empty-argument
call, and this round does not credit them with the improvement:

1. `nodes/design/guide.md` — the art-direction paragraph moved from character 789 of 7,263 (11 %
   into the guide, behind nine paragraphs of governance prose) to character 163, first.
2. `skills/ctt/references/01-gate.md` — the Gate is `ctt_task(action="decision")`; the bundled
   `decision_call.py` shell route is demoted to hosts with no CTT tool, because a refused shell
   route previously read as "the Gate is unavailable" and the arm abandoned the workflow.
3. `skills/ctt/SKILL.md` step 4a — a refused shell command is not evidence CTT is missing, and is
   never grounds to drop the workflow and write the artifact by hand.
4. `bench/run_pelican.py` — the CTT arm is pinned to `CTT_CATALOG=markdown`. The default is
   `json`, whose `build-app` and `creative-asset` plans are six pages with no separate projection
   page; the markdown plans are thirteen and do carry `design-visual` and `design-projection`.

## Next, and it is a discriminating test rather than another guess

Shrink `ctt_task` to `action` plus `mission_id` in a throwaway copy and re-run the CTT arm.

- If the call succeeds, schema complexity is the cause and the fix belongs in CTT: fewer
  parameters per action, or one tool per action.
- If it still arrives as `{}`, the cause is the bridge and the fix belongs in Hermes; CTT cannot
  fix it from the plugin side.

`verification.result` is `pending` for all three arms and no arm closed its mission, so condition
2 of the goal — three tiers plus reviewer in and out — is **not** met by this round.
