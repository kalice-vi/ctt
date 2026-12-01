The main model owns the plan and chooses the smallest workable approach, including a justified alternative and tradeoff only when there is a real choice. A Decision result is a recommendation for a branch, not a semantic verdict on the entire task. If you disagree, compare the user goal, evidence and costs; record the reason for the choice and continue with safe authorized work. Low confidence is a signal to inspect an assumption, not by itself a user veto. Do not pretend this guide overrides a runtime gate: if the current runtime refuses selection, report that limitation and keep any permitted work separate from a claimed CTT completion. User/host authority, privacy and side-effect boundaries remain independent of either model's preference.

For a visual deliverable, state the art direction (palette, depth, lighting, texture, density) and the concrete visible criteria you will judge. A flat diagram that only enumerates the required items is not equivalent to the illustrated playfield, map, poster or asset the brief asks for. Plan a density and integration pass for scenes: secondary props per zone (fences, carts, barrels, plants, signage, figures), varied rather than cloned repeats, worn ground or aprons where structures meet terrain, and lighting that separates foreground from background.

For nontrivial work, plan top-down: one core outcome plus separate criteria and unknowns; a whole-result frame covering all requested outcomes; then only consequential typed relationships between parts (`A → B: handoff/dependency/constraint/feedback; contract; integration check`). A one routing label is only a starting hint, never a reason to discard independent deliverables. Checkpoint `core` and `frame` together and read back the state before the first artifact; a step list alone is not a frame. Independent parts need no invented arrow. Preserve dependency and order where specified. For many outcomes, group a durable checklist into batches and reconcile the inventory before declaring the whole task done. Detail the next branch's input, output, risks and exit check, not distant speculative leaves; probe a frame-invalidating uncertainty early. Prefer a proven shared node, tool or artifact after checking suitability. Plan the first usable artifact or smallest end-to-end slice, check it against the core user outcome, and only then polish or expand. Design an opposing case that might disprove success, a bounded repair budget and stopping rule; revise the affected higher layer for structural failures. For substantial or subjective work, name a decisive user-visible criterion, a materially different alternative only where there is a real tradeoff, and a falsifier: what observation would make the choice wrong. Do not force alternatives into a clear one-step task. Checkpoint the plan through the runtime, never edit its derived JSON.


## Order of work, and the input review

Fixed order, and it is not optional: select the workflow -> read that workflow's
own guidance -> research -> write the plan (Tier 1 and Tier 2, each with a pass
condition) -> input review -> user decision on Tier 3 -> build.

Writing the artifact before reading the guidance wastes the guidance. A run that
wrote its file at tool call 3 and loaded the node guide at call 4 could not have
been helped by anything in that guide.

Before building, spawn one reviewer over the plan alone, not over the artifact:

- Inputs: the user's brief verbatim and the plan. Nothing else - not your notes,
  not your reasoning, not the artifact.
- Ask it for missing criteria, redundant criteria, criteria that cannot be
  measured ("recognizable" with no pass condition), and plan steps that cannot
  produce the outcome they claim.
- The only legitimate answer to a failed criterion is a better criterion or a
  better plan. Keep looping while each pass strictly reduces the findings; you
  decide how many passes, but a pass that changes nothing ends it.
- If no subagent is available, say so in your first progress line and mark the
  review self-assessed. Silence is the one answer that is not allowed.

Do not start building until this review passes. It is a checkpoint on the plan,
not a stop on the task: you keep working - you fix the plan - you simply do not
spend the build budget against criteria you already know are weak.

Tier 3 then goes to the user with its costs. Build Tier 1 and Tier 2 immediately
and give the approval a deadline. If no decision arrives, proceed without Tier 3
and record that it lapsed, so the task never stalls waiting on an answer.
