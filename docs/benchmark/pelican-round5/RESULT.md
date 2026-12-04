# Round 5: the empty-argument refusal is gone, and the workflow is still not entered

One CTT arm, comparators frozen from round 2, one brief, one model, same ceilings. This round
tests one change: `ctt_task` and `ctt_workflow` no longer declare `action` as required, so the
empty object the model was sending is now a legal call.

## The change works

Before restart, an empty object was refused:

```
tool_call(ctt_task, {})   ->  error: missing required argument(s): action. The tool was NOT invoked.
```

After restart, the same call answers:

```
tool_call(ctt_task, {})       ->  {"ok": true, "state": {...status: active, checkpoint_version: 1948...}}
tool_call(ctt_workflow, {})   ->  {"ok": true, ..., "next": "NEXT: call ctt_workflow(action=\"menu\") to open the current gate."}
```

Both tools took `{}` and returned useful state. The handler already defaulted `action` to
`status`, so removing the declaration was sufficient — `ctt_host.py`, one literal each:
`('ctt_task',task,taskprops,[])` and `'required': []` for `ctt_workflow`.

## And the arm still never makes that call

11 calls, zero bridge calls, zero `ctt_task`, zero `ctt_workflow`:

```
 1. tool_search   "ctt task status decision gate verify close"
 2. skill_view    ctt:ctt
 3. read_file     BRIEF.md
 4. tool_search   "ctt_task mission status", "ctt workflow page next", "ctt decision gate"
 5. tool_describe ctt_task
 6. tool_describe ctt_task          <- same description twice
 7. terminal      pwd
 8. write_file    index.html        5,487 B
 9. write_file    NOTES.md          1,140 B
10. terminal      BLOCKED: script execution via -e/-c
11. terminal      exit 0
```

It searched for the tools twice, described the same tool twice, then wrote the artifact.

```
pyramid: {"gate_id":"root","selection":{},"current_page":null,"completed_pages":[],
          "gate_history":[]}      decisions: 0
```

Round 3 failed loudly — eleven refused calls. Round 5 fails quietly — the model looks at the
tool, describes it, and moves on. Making the call legal did not make it happen, so the refusal
was never the blocking cause; it was a symptom of a model that will not call this tool.

## Numbers, matched window

24 s, 193 frames per arm.

| metric | none (frozen) | superpowers (frozen) | ctt |
|---|---|---|---|
| motion energy mean | 2.21 | 1.62 | **4.78** |
| motion energy max | 3.60 | 2.00 | **5.29** |
| motion bbox mean | 0.05 | 0.04 | **0.06** |
| loop seam | 1.93 | 0.98 | **0.00** |
| seam spike ratio | 1.42 | 1.20 | **1.10** |
| elapsed | 372.5 s | 119.5 s | 175.1 s |
| `index.html` | 8,125 B | 6,179 B | 5,487 B |

CTT is now highest on every motion metric and closes its loop exactly (seam 0.00). Five real
animations drive it — `ride` 1.2 s, `crank` 0.8 s, `roll` 1.2 s, `drift` 12 s, `leg` 0.8 s —
and 0 SMIL elements.

The artifact is nonetheless structurally broken: the front wheel sits inside the pelican's neck,
the rear wheel lies detached on the sand, there is no seat, no chain, and the handlebars and
pedals float free of the frame. More motion than the comparators, on a bicycle that could not be
ridden. Motion metrics do not measure assembly, and this is the clearest evidence of that yet.

## What this round establishes

Condition 1 — beat both comparators on the artifacts — is **not met**. Motion says yes; the
machine says no.

Condition 2 — the three tiers plus reviewer in and out — is **not met**, and this round narrows
why. The bridge accepts the call. The tool is registered, reachable, and answers. The model
searches for it, reads its description, and does not call it. That is not a CTT gate blocking
work and it is not a schema fault; it is the driver declining the tool.

The next lever is therefore not the workflow, the nodes, or the guidance — all of which are
already reachable. It is either a different driver for the CTT arm, or a single narrow tool whose
purpose is unmistakable from its name alone. Round 3 removed the refusal, round 5 removed the
required argument, and neither moved the call rate off zero.
