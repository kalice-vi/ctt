# Input review: harden the criteria before anything is built

Read this after the plan exists and before the first artifact is written. This reviews the
**criteria**, not the work — no artifact exists yet, so there is nothing else to review.

## First check: is there anything to review at all

Before you look at the criteria, look at whether they exist. If the plan has no Tier 1 criteria,
if a tier the brief clearly needs is missing, or if the criteria use field names other than
`id · tier · statement · observable · relation_and_falsifier · evidence`, then this review has
failed on its first line. Record `verdict: FAIL` with a `missing-plan` finding, return to
`design-plan`, and do not record the loop as a pass.

A pass recorded over an empty criteria list is worse than no review: it makes the artifact look
graded while there was nothing to grade it against.

## What goes in, and what must not

Give the reviewer only: the user's request verbatim, the plan as written (`core`, `frame`,
`relations`, and the Tier 1 / Tier 2 criteria), and the explicit statement of the policy.

Never give it your reasoning, your confidence, your earlier drafts, or a summary of what you
intend to say. A reviewer that reads your justification grades your justification.

## Mandatory: the reviewer is a sub-agent, and skipping it fails the task

- The input review **must** run as an independent sub-agent (spawn it with `delegate_task`; it has
  not seen your reasoning) **on this mission**: give it this mission's id, and have it return findings
  keyed by criterion id. It never calls `ctt_task(action="begin", force_new=true)` - a reviewer that
  starts its own mission cannot see these criteria, and its review does not count.
`delegate_task` is available in this session. If it errors, **find the cause, fix it, and report
  what happened** - a delegation failure is a problem to solve, not a note to write down.
  If independent review is genuinely impossible after that attempt, you do **not** stop: record the
  loop as `{"n": 1, "reviewer": "self", "independent": false, "why": "<what failed>"}`, say plainly
  in the loop that it was self-assessed, and keep working. Self-assessment withholds the *approval*
  a reviewed plan earns - it never withholds permission to continue.
- Record the loop in `plan.review_loops.input` with the same entry shape every other review uses:
  `{n, reviewer, verdict, artifact, findings}`. For a criteria review `artifact` is the plan you
  reviewed, named as the checkpoint it came from - not a file, and not left out. An
  input review with no recorded loop means the review never happened, and the task fails this step
  even if the artifact is finished.
- If the reviewer's verdict is FAIL, fix what it named and run another pass; ending with a known
  FAIL is a failed task.

## One fresh reviewer per loop

Each loop is a **fresh sub-agent that has not seen the previous loop** - fresh reading, same mission; pass it the criteria ids, not the previous verdict. Reusing one
conversation makes the second pass agree with the first; the point of a second loop is an
independent reading.

The count of loops is the session's decision — two is a reasonable default for substantial work,
one for small. Record how many loops ran and why it stopped.

## What a loop must return

Not prose, and not "looks good". Every loop returns three lists against the criteria set:

- **`fix`** — criteria whose statement, observation method or pass threshold is wrong or
  unfalsifiable. Quote the criterion, say what is wrong, propose the wording that fixes it.
- **`redundant`** — criteria that repeat another criterion, or that no observation could
  distinguish. Duplicates inflate the score without adding a test.
- **`missing`** — a requirement implied by the request that no criterion covers.

Order them by consequence. The cap per list is the session's choice; when there are more than the
cap, return the most consequential and say how many were held back.

## A missing criterion usually hides a relationship

The most common miss is not a missing object, it is a missing **relationship**: something that
must sit on, connect to, point at, contain, control, equal, or precede something else. If the
request says one thing acts on another, that contact or dependency is a criterion, and it needs
an observation that would show it absent.

Write relations into the plan as typed edges with a named contract and a named check, so the
output review can test the same edge later.

## The reviewer prompt, verbatim

Give the inputs above, then this text, unchanged:

    Bạn là input reviewer. Bạn chỉ đọc và chấm tiêu chí, không sửa file, không viết code.

    Đầu vào bạn có: yêu cầu gốc của người dùng (nguyên văn), plan gồm core/frame/relations,
    danh sách tiêu chí tầng 1 và tầng 2, và policy của lần chạy này.

    Hãy trả lời bằng đúng ba danh sách, không viết văn:

    1. CẦN SỬA — tiêu chí phát biểu sai, hoặc không thể phản bác được (không nói được thế nào
       là sai thì không phải tiêu chí). Trích nguyên câu, nói sai ở đâu, và viết lại câu đúng.
    2. THỪA — tiêu chí trùng nhau, hoặc không quan sát nào phân biệt được đạt với không đạt.
    3. THIẾU — yêu cầu mà đề bài ngụ ý nhưng không tiêu chí nào phủ.

    Trong mỗi danh sách, xếp theo mức nghiêm trọng. Nếu vượt quá số dòng được phép, trả về
    những dòng nghiêm trọng nhất và ghi rõ còn bao nhiêu dòng chưa liệt kê.

    Quy tắc:
    - Chỉ dựa vào yêu cầu gốc và plan. Không thêm yêu cầu bạn tự nghĩ ra ở vòng này — nếu thấy
      cần, ghi vào THIẾU kèm lý do lấy từ đề bài.
    - Không kết luận "ổn" khi chưa đối chiếu từng tiêu chí với đề bài.
    - Không bắt buộc phải có danh sách nào; danh sách rỗng là câu trả lời hợp lệ, nhưng phải
      nói rõ đã đối chiếu những gì.

## Record each loop in the plan

A loop that is not written into the plan never happened. The session writes it, before leaving this
page, as `review_loops.input`:

    review_loops: {
      input: {
        planned: 2, ran: 2,
        why_stopped: "one line — converged, out of budget, or user said stop",
        loops: [
          { n: 1, reviewer: "<distinct sub-agent>",
            fix: [criterion ids], redundant: [ids], missing: [ids],
            note: "what changed before the next loop" }
        ]
      }
    }

Write the record with the call, the same way the plan is written:

    ctt_task(action="checkpoint", payload={"review_loops": {"input": {
      "planned": 2, "ran": 1,
      "why_stopped": "one line - converged, out of budget, or the user said stop",
      "loops": [{"n": 1, "reviewer": "the distinct sub-agent that read it",
                 "fix": ["c3"], "redundant": [], "missing": ["c7"],
                 "note": "what changed before the next loop"}]}}})

The answer's `plan.review_loops` names the loops now on record. Write an empty list as an empty
list; an omitted key reads as a review that never ran, which is the failure this page exists for.

Rules that keep this honest rather than decorative:

- `planned` is what you decided before starting; `ran` is what actually happened. If they differ,
  `why_stopped` says why. Nobody needs `ran` to equal `planned`; they need the difference stated.
- If the reviewer can write to the plan itself, let it append. Otherwise it returns the lists and
  you write them down unchanged — never paraphrased, never tidied, and never with a finding dropped
  because you disagree with it. Disagreement is recorded as a rebuttal next to the finding.
- A list may be empty. Write the empty list; do not omit the key. An omitted loop looks like a
  review that never ran, and that is exactly the failure this page exists to prevent.

## Close each loop

Apply the fixes, drop the redundant lines, add the missing ones. Then either run another fresh
loop or stop, and record the reason. Tier 3 additions never enter here — they go to the user with
their cost, and the task proceeds without them if approval does not arrive.


### A loop names the fields it checked, and rejects synonyms

Findings are keyed by criterion id **and** by the field that failed: `observable` missing, `evidence`
missing, `statement` joining two outcomes, `relation_and_falsifier` naming no wrong artifact. A
criterion written with any other field name (`criterion`, `pass_condition`, `observe`, `threshold`)
gets one finding and one finding only: *"not the canonical schema - rewrite as id/tier/statement/
observable/relation_and_falsifier/evidence"*. Do not accept a plan that stores five criteria with no
`observable`; that is not a review with reservations, it is a failed input review.

## Where this page sits

This is one page of a longer workflow. Its guidance is only the part that belongs to this
step, and the work of this step is what the text above asks for — nothing more.

When you have done that, advance:

`ctt_workflow(action="next", page_id=review-input, source_tool_call_ids=[...])`

and read the page it names. The pages after this one carry the plan, the three tiers of criteria
and the two review loops. Do not write the artifact yet. The runtime will not stop you, and that is exactly why this
sentence exists: a file produced before the plan is worthless to the grade, and the time spent
on it is lost work, not progress. A file
produced before the plan exists is graded against criteria nobody wrote, by a reviewer with nothing to
read, so it scores zero however good it looks. There is no gate here; there is a cost. Read the next
page first.

## The next page is named, and it is not the end

After this page the order is fixed: **`build-write` → `build-verify` → `review-output`**.

Delivering the artifact from here skips the build checks and the artifact review, and that is
scored as a failed task — not as a blocked one, and not as a smaller task that still counts.
Advance with the call above, read `build-write`, and keep going to the last page.

### Review the plan as an adversary, with a table, or the review did not happen

The input review exists to find the criterion that cannot fail - before the build spends a run
producing an artifact that passes it. Work this checklist against the plan you were given, and answer
in the table below. Do not summarise; a summary hides the criterion you skipped.

**1. Coverage.** List every requirement the brief marks mandatory. Map each to a criterion id. Any
requirement with no criterion is a finding.

**2. Falsifier test, per Tier 1 and Tier 2 criterion.** Construct a *plausible wrong artifact* that
would still satisfy this threshold as written. If you can construct one, the criterion **fails** and
you must state the rewrite that would reject it.

**3. Relations.** For every pair of parts that must touch, contain, precede, loop, align or balance,
check that a criterion names **both parts and the relation**, and that it names where the relation is
visible. "Both parts present" is not a relation.

**4. Adjective test.** A threshold containing *identifiable, recognisable, looks, clean, modern,
works, good* is not observable - it fails, automatically, without further argument.

**5. Verdict table.** One row per criterion, and one row per brief requirement that has no criterion:

    | criterion id | verdict | why (the wrong artifact that passes, or the requirement unmapped) | required rewrite |

**6. Record it.** The review is not the table in your reply; it is the table on the plan:

    ctt_task(action="checkpoint", mission_id="<id>", event_key="review-loops",
             payload={"plan": {"review_loops": {"input": {"planned": 1, "ran": <n>,
                        "loops": [{"n": 1, "reviewer": "<the sub-agent that read it>", "independent": true,
                                   "verdict": "PASS|FAIL", "findings": [...], "dispositions": [...]}]}}}})

**Zero findings is a claim, not a default.** It means you applied the falsifier test to every Tier 1
and Tier 2 criterion and could not construct a wrong artifact that passes. If you did not build one
per criterion, you did not review the plan - and a plan approved without that test hands the build a
target it cannot miss and a standard it cannot fail, which is exactly how a run delivers a broken
artifact with a clean review record.

### Trace it, then use it - a checklist alone is not a review

Two findings from review research, and what each means here.

**Checklists under-find what matters.** Controlled comparisons of reading techniques found that
reviewers working through a **usage-based** walkthrough (following what a user does, in order) were
more effective at finding the most critical defects than reviewers ticking a checklist
(Thelin, Runeson & Wohlin, IEEE TSE 2003; cf. "Testing the Value of Checklists in Code Inspections",
IEEE Software 2008). A checklist catches classes of defect the author already thought of; walking the
artifact as its user catches the ones they did not. So do **both**, in this order:

    (a) walk the plan as the user would: the first thing they do, what they must see, the next thing -
        and note every step where the plan does not say what should be visible;
    (b) then the checklist below, row by row.

**Traceability is the cheapest way to find a gap.** Build this table before writing any verdict, one
row per requirement the brief marks mandatory:

    | brief requirement (quoted) | criterion id that discharges it | evidence field that proves it | verdict |

A requirement with no criterion, or a criterion with no evidence field, is a finding regardless of
how good it reads. An artifact can satisfy every criterion and still miss the brief; traceability is
what catches that, and it cannot be done from the criteria alone - you must read the brief again.

### Then the checklist, applied to each criterion

| check | fails when | what to demand |
|---|---|---|
| necessary | nothing breaks without it | delete it, or say what breaks |
| unambiguous | one reading is not possible | rewrite the open term |
| singular | two outcomes joined by "and" | split into two criteria |
| verifiable | no check can fail it | name the observable and the evidence |
| correct | it describes the process, not the artifact | restate as an observable outcome |
| conforming | it invents vocabulary the brief does not use | use the brief's words |
| falsifier present | no wrong artifact is named | construct the wrong artifact that passes |
| relation complete | parts listed, relation missing | name both parts and the relation |
| evidence present | nothing a second party could open | add the file, command or measure |
| independent | you cannot decide pass/fail without asking the author | tighten until you can |

Every failing row becomes a row in your verdict table with the rewrite you require. Then record the
loop on the plan - `review-loops.input` with `ran`, `findings` (each naming its criterion id),
`dispositions` and `n` - because a review that is only in your reply is not on the record, and the
output reviewer cannot see it.

## The reviewer joins this mission - it does not begin one

Hand the reviewer this mission's `mission_id`, the workflow id, the criteria list and the artifact path.
Ask for its loop back in the shape recorded above. Then record it yourself on **this** mission's plan,
with `ctt_plan_criteria` / the plan update call - the loop belongs to the mission that wrote the
criteria, because that is the only mission whose `review_loops` the output review can read.

Before you accept a reviewer's answer, check it can answer three things: which mission the criteria live
on, which criterion id each finding refers to, and what evidence field proves it. A reviewer that
cannot name the mission it reviewed has forked it.

If a reviewer begins its own mission (the transcript shows `ctt_task(action="begin", force_new=true)`),
its findings are still usable as advice - but the loop must be recorded on your mission, and the review
does **not** count as done until it is. Two missions with one goal and no loop between them is the
failure mode that reads as success.

## Where this page ends

The page after this one is **`data-work`, `debugging`, `json-contract` or `marketing` when that row's condition holds, then `build-write`**. Advance only when what this page asked for is recorded, and
name that page in the `next` call — do not guess it from the table, and do not stop here on the
grounds that the artifact already exists. A page that was read but not acted on is not progress.
