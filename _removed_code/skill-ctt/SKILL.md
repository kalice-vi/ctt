---
name: ctt
description: "Use for artifact work, research, inspection, multi-step tasks, continuation, ambiguity, risk, or external effects. Ordinary self-contained conversation is exempt."
version: 5.1.0
---

# CTT — Complete The Tasks

## Admission
Answer greetings and self-contained questions directly; normal safety and tool rules still apply. Use CTT for artifacts, research, inspection, multi-step or continuing work, ambiguity, high stakes, or external effects. Respect an explicit runtime bypass. Keep private goals and evidence local unless authorized.

## For admitted work
Use the active task supplied by the runtime; call `ctt_task(action="status")` and do not create a duplicate mission. CTT records observations and checkpoints; it does not replace real checks or authorize actions. Make consequential assumptions explicit. Preserve user/host authority and privacy boundaries.

Workflow pages are useful, task-specific guidance: they help choose relevant criteria, uncover risks, and improve the result. When available, call `ctt_workflow()` with no arguments — that opens the current page and returns its full text plus what to call next; pass `action` only for the named follow-up the previous response asked for. Choose a fitting workflow, and read relevant pages as you work. Ranking and previews are advice, not decisions. Follow useful guidance, but keep moving toward the user's outcome.

**No page, open workflow, missing page, gate, Decision, or incomplete walkthrough blocks file writes or other otherwise-authorized work.** These are not permissions. If a page/tool is unavailable or the walk is unfinished, record and report that limitation; continue safe, feasible work and verify the result. Never claim a page was read or a workflow completed when it was not. Do not stop merely to finish the walk.

## Plan, execute, review
For substantial work, write a brief plan before the artifact: one core outcome plus observable criteria with pass conditions. Checkpoint the plan when CTT is available; update it if assumptions or scope change. Keep optional scope separate and seek approval before adding cost or risk.

Create a usable result early. Use tools for facts and changes; distinguish evidence from assumptions. A failed command or missing CTT feature is a limitation, not proof that authorized work cannot continue. Do not invent sources, artifacts, decisions, checks, or counts.

For work requiring judgment, run both review loops: (1) review the brief and criteria for coverage before or during execution; (2) have an independent reviewer inspect the finished artifact against those criteria. Give the reviewer the brief, criteria, and artifact—not your self-assessment. Address findings and rerun affected checks after edits. If an independent reviewer or artifact access is unavailable, say so and label any fallback as self-review; never present it as independent.

The task goal reads the **output reviewer's** grade and nothing else: `ctt_task(action="verify")` records what you ran, not what a reviewer concluded. Record the grade with `ctt_workflow(action="grade", reviewer=..., criteria=[{criterion_id, verdict, source_tool_call_id, evidence}])`, where verdict is `done-review`, `failed` or `unverified`. `goal_met` stays false until every Tier 1 criterion is `done-review` — so a clean build does not close the task, and a self-certified artifact never does. Tiers: 1 is the floor, 2 is depth that never blocks, 3 needs the user's approval and is therefore never owed.

Verify the actual deliverable against the criteria on its real consumption surface. Use fresh checks after repairs. A checkpoint is not proof, and a model Decision is advice—not user authority or a substitute for checks. Record unresolved gaps. Close with `ctt_task(action="verify")` and `ctt_task(action="close")` when available, using observed evidence; otherwise report verification limits plainly.

## Reviewer capability — warn before promising it
For work whose quality must be judged, prefer an independent reviewer over trusting your own notes: hand over only the brief, the criteria and the artifact handle — never your plan or self-assessment. Announce the capability in your first progress line, before building: can the host start a subagent; can the reviewer model see the artifact (vision for stills, running the page/player for interactive work); can it reach the path. If any is absent, say so up front, name what is missing, and fall back to measured self-review explicitly labelled **self-assessed**; silently reviewing your own work and calling it review is a violation. Keep the reviewer read-only; answer every finding; keep a revision only if findings strictly decrease.

## Tool and context notes
Use `ctt_task` for status, checkpoint, route, verify, and close; use `ctt_workflow` for task-specific guidance. Check tool schemas/help when needed rather than guessing. Load detailed references only when relevant: `00-contract.md` (state/evidence), `01-gate.md` (intake), `09-router.md` (routing), `02-research.md`–`05-execute.md` (work), `06-verify.md`–`07-close.md` (completion), `08-context.md` (source-preserving context), and `workflow.md` (workflow arguments). Use absolute paths for local files. Do not expose secrets or read credential files. A lightweight task that becomes difficult should expand its criteria, not lower them.