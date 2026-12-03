# Output review: grade the artifact against the criteria, loop until it holds

## Mandatory: review the artifact itself, then record the loop

**Look at the picture, not at the source.** A source read sees structure and misses contact: the
best review recorded so far found a leg-phase bug in the animation and did not notice that the
bicycle had **no chain at all**, because a chain missing is invisible in code and obvious in the
render. Capture the artifact with the browser tool, look at the image, and only then say whether
the criterion holds. A verdict reached without looking is `UNVERIFIED`, not `PASS`.

`artifact` is the exact path or handle you opened, **together with the tool call that opened it**.
A path with no observed inspection call behind it is `UNVERIFIED` and cannot pass this page: writing
a filename is not evidence that anything was seen. For a visual artifact the observation must be a
captured render, not a read of the source.

- The output review **must** look at the produced artifact — open it, capture it, read it back.
  A loop recorded with only `{n, reviewer, verdict}` is a claim, not a review. Record
  `{n, reviewer, verdict, artifact, findings}`: `artifact` is the exact path or handle you opened,
  and `findings` names each Tier 1 criterion with the contact or measurement you saw. A loop whose
  `findings` is empty while Tier 1 has criteria is not a review and does not close this page.
- A verdict that was never recorded did not happen: reading this page and writing nothing to the
  plan fails this step.
- Checks that answer none of the plan's criteria are not evidence. For each Tier 1 criterion, the
  recorded check must show what that criterion says in its `observable`.
- If a check refuses or errors, **find the cause and report it**; do not drop the review and do not
  deliver as if it passed.
- **Write the loop into the plan** — a review that is not in `plan.review_loops.output` did not
  happen: `ctt_task(action="checkpoint", payload={"plan": {"review_loops": {"output": {"planned":
  1, "ran": 1, "loops": [{"n": 1, "reviewer": "<sub-agent>", "independent": true,
  "verdict": "PASS|FAIL|UNVERIFIED", "artifact": "<path opened, plus the tool call that opened it>",
  "findings": [...], "repaired": [...]}]}}}})`. If the verdict is FAIL, fix and run another pass
  before delivering.
- A criterion that says one thing acts on another (rides, holds, carries, plugs into, feeds, sits
  on) is met by the **relationship**, not by both objects existing. Check the contact: feet on the
  pedals and body on the saddle, hand on the handle, plug in the socket. Two objects side by side
  is the failure this rule exists to catch, and it is the most common one.

Read this after the artifact exists and after the test page. This reviews the **artifact**, not
the plan and not the process.

## What goes in

- the three tiers of criteria exactly as the plan holds them now;
- the plan's `relations`, each with its contract and its check;
- the artifact itself, plus the strongest evidence you can produce of it: rendered frames at real
  display size for anything meant to be seen, the running page or player for interactive work,
  the real files or the real command output for everything else.

Never the build log, your intentions, your own confidence, or a previous review's verdict.

## Progress lives in the criteria, not in a paragraph

Every criterion in the plan carries its own state, and the review updates that state in place:

    { id, tier, statement, observable, relation_and_falsifier, evidence,
      status: open | met | failed | unverified,
      findings: [ { loop, reviewer, verdict, where, note } ] }

`where` is the location that justifies the verdict — a region of the frame, a frame number, a
file and line, a row of output. A verdict with no `where` is not a verdict, and the next loop
must not treat it as one.

Because `findings` accumulates, the reviewer of loop 3 reads what loop 1 and loop 2 observed and
what the builder changed in between. It is reviewing a history, not a fresh opinion, and it must
say explicitly whether each earlier finding is now resolved, still present, or was answered with
a rebuttal it accepts.

## Additions are allowed, moving the goalposts is not

A loop may add Tier 1 or Tier 2 criteria. It may never edit, weaken, merge away or delete one that
is already agreed.

A new criterion is only usable against this artifact when it is **derivable from the original
request** — the request already implied it. Mark those `apply_now`. A criterion invented because
of something the reviewer happened to notice is marked `next_run`: it is recorded, it does not
fail this artifact, and it becomes part of the plan for the next task of this kind.

Without that split, a reviewer that keeps finding new things never lets the work finish. With it,
the reviewer stays free to be exacting and the task still converges.

## Never certify what you did not observe

`unverified` is a legitimate verdict and is not `met`. A criterion whose check could not run is
recorded as unverified with the reason and the exact condition that would unblock it — never
rounded up to a pass because the artifact looked fine.

## The reviewer prompt, verbatim

Give the inputs above, then this text, unchanged:

    Bạn là output reviewer. Bạn chỉ đọc và chấm, không sửa file.

    Đầu vào bạn có: yêu cầu gốc của người dùng (nguyên văn), plan kèm toàn bộ tiêu chí ba tầng
    và lịch sử từng vòng review trước, danh sách relations (từ → đến → loại → hợp đồng → cách
    kiểm), và artifact kèm bằng chứng tốt nhất có thể có (ảnh render ở kích thước hiển thị thật,
    trang đang chạy, file thật, output thật).

    Trả lời theo đúng thứ tự sau, không viết văn:

    1. BẢNG TIẾN ĐỘ — với từng tiêu chí đã có, một dòng:
       mã tiêu chí | đã quan sát ở đâu | thấy gì | đạt / không đạt / chưa xác minh.
       Nếu tiêu chí đã có finding từ vòng trước, ghi thêm: đã khắc phục / còn nguyên / phản biện
       được chấp nhận.

    2. QUAN HỆ — với từng relation trong plan: hai đầu có thật sự nối/tiếp xúc/phụ thuộc như
       hợp đồng nói không, thấy ở đâu. Quan hệ đã khẳng định mà không thấy tiếp xúc là KHÔNG ĐẠT.

    3. TIÊU CHÍ THÊM — tiêu chí mới thuộc tầng 1 hoặc tầng 2. Mỗi dòng ghi rõ:
       phát biểu, cách quan sát, ngưỡng đạt, và nhãn `apply_now` (suy ra được từ yêu cầu gốc)
       hoặc `next_run` (do nhìn artifact mới nghĩ ra). Không được sửa hay bỏ tiêu chí đã có.

    4. KẾT LUẬN — PASS / FAIL. Kèm danh sách mã tiêu chí tầng 1 chưa đạt. Tầng 1 còn một tiêu
       chí chưa đạt thì kết luận là FAIL, không được gọi là "cần trau chuốt".

    Quy tắc:
    - Giả định là artifact sẽ fail. Tìm trường hợp phản bác mạnh nhất trước khi cho pass.
    - Không quan sát được thì ghi "chưa xác minh". Chưa xác minh không phải đạt.
    - Không có `where` thì không phải một finding; bỏ dòng đó thay vì đoán.
    - Tầng 3 không dùng để đánh trượt. Nó chỉ được ghi nhận.

## Record each loop in the plan

The findings do not live in the reviewer's reply, and they do not live in your summary of it. They
live in the plan, because the plan is what the next loop reads.

Two writes per loop:

1. **Per criterion** — update `status` and append to `findings`:
   `{ loop, reviewer, verdict, where, note }`. Append only; an earlier loop's finding is never
   edited, only answered.
2. **Per loop** — `review_loops.output`:

       { planned: 3, ran: 2,
         why_stopped: "one line — tier 1 met and the score stopped moving",
         loops: [ { n: 1, reviewer: "<distinct sub-agent>",
                    verdict: "FAIL", tier1_open: [ids],
                    added: [ { id, tier, label: "apply_now" | "next_run" } ] } ] }

If the reviewer can write to the plan itself, let it append directly. If not, transcribe its output
unchanged — same ids, same `where`, same verdicts. Dropping a finding because you disagree is not
allowed; record the disagreement as a rebuttal in that finding's `note`.

`planned` and `ran` are allowed to differ. What is not allowed is leaving the difference unexplained:
`why_stopped` is what makes a short loop honest instead of suspicious.

## Write each output loop back the same way

    ctt_task(action="checkpoint", payload={"review_loops": {"output": {
      "planned": 1, "ran": 1,
      "why_stopped": "one line - Tier 1 met and the Tier 2 score stopped improving",
      "loops": [{"n": 1, "reviewer": "the distinct sub-agent that read it",
                 "verdict": "FAIL", "findings": ["what it named, unchanged"],
                 "repaired": ["what you changed"], "rebutted": ["what you answered, with the evidence"],
                 "tier1": "met", "tier2": "score and what it cost",
                 "note": "what changed before the next loop"}]}}})

Tier 3 findings never enter this loop: they go to the user with their cost, and the task carries
on without them if approval does not arrive. The answer's `plan.review_loops` names the loops on
record - if `output` is missing there, no output review is on record.

## Close the loop honestly

Answer every finding: repair it, or rebut it with evidence. Keep a revision only if the findings
strictly decrease; otherwise restore the previous snapshot. Stop when Tier 1 is fully met and the
Tier 2 score stops improving — not when the reviewer runs out of patience, and not before.


## Where this page sits

This is one page of a longer workflow. Its guidance is only the part that belongs to this
step, and the work of this step is what the text above asks for — nothing more.

When you have done what this page asks, advance - and record it in the same mission:

    ctt_task(action="checkpoint", mission_id="<mission id>", event_key="review-output",
             payload={"plan": {"review_loops": ...}})
    ctt_workflow(action="next", page_id="review-output", source_tool_call_ids=["<the checkpoint call id>"])

An advance with an empty `source_tool_call_ids` is a page you read and did not act on. Reading is
necessary and it is not the work.

### A verdict must name each contact point, or it is not a verdict

"Recognisable", "looks good" and "the pelican is there" are not verdicts. Hand the reviewer the
**rendered image** and the criteria, and require, per Tier 1 criterion, one line in this shape:

    <criterion id>: PASS|FAIL — what is visible where the criterion says to look: <the contact>

A review that does not name the contact it checked did not check it. Measured case: a delegated
reviewer given a browser returned *"found the pelican, bicycle, and motion recognisable"* while the
bicycle had **no pedals, no saddle and no chain**, and the run delivered it. The contacts were the
criteria — feet on pedals, body on saddle, wing on handlebars — and none was named.

So: if the answer does not name each contact, send the reviewer the image path again and ask for the
table. If a contact is missing, the verdict is FAIL, you fix it, and the loop runs again with `n`
incremented. Then write the loop, with the verdict:

    ctt_task(action="checkpoint", mission_id="<id>", event_key="review-loops",
             payload={"plan": {"review_loops": {"output": {"planned": 1, "ran": <n>,
                        "loops": [{"n": 1, "reviewer": "<sub-agent>", "verdict": "PASS|FAIL",
                                   "findings": [...], "repaired": [...]}]}}}})

## Grade the mission's own criteria, and prove they are that mission's

Before the first verdict, print the mission id and the criteria ids you are grading. If the list is
empty, you are not reviewing this goal - you are reviewing a fork of it, and the only correct finding
is that the criteria are missing from this mission.

Then grade the artifact against those ids, one line per id, plus the trace against the brief. A review
whose criteria came from a different mission than the artifact is not a review.

## What "done" requires, spelled out

- one mission holds the goal;
- that mission read every page of its workflow, or named the pages it did not read and why;
- its `plan.criteria` is non-empty, with evidence fields;
- its `review_loops` contains at least one input loop and one output loop;
- the artifact path is inside that mission's work.

## Where this page ends

The page after this one is **`review-process` when that row's condition holds, then `delivery`**. Advance only when what this page asked for is recorded, and
name that page in the `next` call — do not guess it from the table, and do not stop here on the
grounds that the artifact already exists. A page that was read but not acted on is not progress.
