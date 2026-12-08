# CTT tái cấu trúc: bỏ máy móc từ chối, thay bằng goal nội bộ + gate

Trạng thái: **P0, P1 gần xong và đã đẩy. P2 chưa chạy. Chưa xoá một dòng nào.**

Bản này viết lại sau khi một người đọc độc lập (`deleg_1437cbd5`, không phải tác giả) chấm bản trước
là `partly-readable` với `can_implement_p1: false` và bốn câu nó phải hỏi tác giả. Mọi mục nó nêu là
**MISSING** đã có ở đây: hợp đồng từng giai đoạn (§7), lệnh revert theo giai đoạn (§7), giá của từng
rủi ro (§7), lệnh quay về mốc (§7), và hợp đồng `ctt_start` / `WORKFLOW.json` / `GOAL.md` (§5).

Nguyên tắc: **một người không đọc transcript nào vẫn chạy được P1→P4.**

## 1. Vì sao đổi — bằng chứng, không phải cảm tính

Cùng một brief pelican, cùng model `gpt-6-luna-silicloud`, cùng budget 1800s:

| arm | thời gian | artifact | input review | output review | tự nhận xong? |
|---|---|---|---|---|---|
| none | 82s | 4426 B | – | – | – |
| superpowers | 86s | 4938 B | – | – | – |
| **ctt (plugin, r67)** | **1380s** | 3910 B | **không** | **không** | không, kẹt `active` |
| skill (chữ, không plugin) | 153s | 3025 B | không | không | **có — NOTES khai sai** |
| **goal (chữ + hợp đồng, r70)** | **466s** | **4718 B** | **có, bắt được lỗi thật** | có | **không — tự từ chối** |

*Số trong bảng đọc từ receipt, không từ trí nhớ. Bản trước ghi `none 114s` và `superpowers 92s`; người đọc thứ tư đối chiếu `docs/benchmark/receipts/` và bắt được — hai con số đúng là **82.04s** và **86.14s**. Kết luận không đổi, nhưng một bảng sai số là một bảng phải sửa, không phải một bảng cần bào chữa.*

Arm **không có plugin nào** là arm duy nhất chạy đủ hai tầng review, artifact lớn nhất, và là arm
duy nhất tự nói *"Tier 1 is therefore unverified; I can't call the task complete"*.

Receipt của từng lượt nằm trong `docs/benchmark/receipts/`, chỉ mục ở `docs/BENCH-RECEIPTS.md`.

Chấm mù 10 reviewer, 4 artifact, giấu tên:

```
arm               1st   mean rank
ctt-r64            5      2.10   ← dẫn đầu
skill-r68          2      2.40
superpowers-r64    1      2.60
none-r64           2      2.90
```

CTT thắng 5/10 nhưng **bét ở `drawing-craft` và `would-pay-for`** — cả hai vì cùng một lỗi: bánh
méo, nan hoa không gặp trục. Tức là: phần *quyết định chất lượng* không nằm ở runtime.

Và Hermes đã có sẵn thứ tôi đang xây lại bằng Python: `hermes_cli/goals.py` có **judge model riêng**
+ **quality gates là lệnh shell tất định**, gate chạy **trước** judge, gate fail thì chặn judge và
output của gate *thành* prompt tiếp theo. Judge lỗi thì fail-open. Không treo việc.

## 2. Ba điều kiện mà goal phải cưỡng chế

Bản trước gọi đây là "3 điều kiện của anh" mà không chép ra. Đây là nội dung:

1. **Đọc đủ các trang trong workflow.** Không nhảy trang, không đoán yêu cầu của một trang chưa mở.
2. **Hoàn thành toàn bộ tiêu chí tầng 1.** Tầng 1 là sàn; tầng 2 là chất lượng; tầng 3 là đề xuất
   kèm giá, không bao giờ làm fail.
3. **Tuân thủ hướng dẫn trong các node bắt buộc** — nghĩa là phải review **bằng reviewer độc lập**.
   Không spawn reviewer, hoặc tự chấm bài mình, là vi phạm điều 3.

Ba điều kiện này trở thành ba lệnh shell. Gate không thể bị model thuyết phục, vì gate không đọc lời
của model — nó đọc file mà run buộc phải tạo ra, và thư mục delegation do **host** tạo.

**Giới hạn của bảng §1, nói rõ:** đó là **một** chủ đề (pelican). Chưa có phép đo ba chủ đề — xem P2.
Tiêu chí 9 hiện bị chấm chưa đạt vì đúng lý do đó.

## 3. Hiện trạng

```
9,822 dòng Python / 10 module      246K markdown / 51 file / 9 node bắt buộc
140 file test / 1,003 hàm test     15 điểm có quyền từ chối
```

Chi tiết code:

```
3123  ctt_runtime.py          ← engine: page walk, mission state, guard close
2119  ctt_workflow_service.py ← tool: menu/next/grade/grade-guard
1548  ctt_workflows.py        ← workflow definitions (7 điểm từ chối)
 866  ctt_host.py             ← bootstrap, notice mỗi lượt
 671  ctt_context.py          ← chọn context
 631  ctt_intent_frames.py
 499  ctt_workflows_md.py     ← đọc catalogue
 271  ctt_policy.py           ← continuation/machinery text
  72  catalog_contract.py
  22  ctt_retrieval.py
```

## 4. Kiến trúc đích

**CTT = 1 tool + 1 goal contract + markdown.** Ba thứ, không hơn.

```
┌─ md-catalog/ ────────────────────────────┐   sửa chữ = sửa hành vi. Không cần code.
│  9 node bắt buộc + 18 node tùy chọn       │   đây là nơi 94% giá trị đang nằm
└───────────────────────────────────────────┘
                   │
┌─ tool duy nhất: ctt_start(workflow) ─────┐   mở menu chọn workflow, ghi vào workspace:
│  WORKFLOW.json  (danh sách trang)         │   - WORKFLOW.json
│  GOAL.md        (5 mục, §5.5)              │   - GOAL.md (5 mục: goal, pages, finish line, gate-red, evidence)
│  trả về goal text để host arm goal        │
└───────────────────────────────────────────┘
                   │
┌─ Hermes goal ────────────────────────────┐   judge model riêng, không phải session tự chấm
│  /subgoal  = 3 điều kiện ở §2             │
│  gates     = scripts/goal_gates.py        │
└───────────────────────────────────────────┘
                   │
┌─ 3 gate tất định (đã dựng, 8 test) ──────┐
│  pages      mọi trang trong WORKFLOW.json có trong walk.json
│  tier1      mọi tiêu chí tầng 1 có verdict từ output reviewer
│  reviewers  verdict trỏ tới delegation id resolve được → chống tự chấm
└───────────────────────────────────────────┘
```

**Điểm mấu chốt:** ba điều kiện ở §2 trở thành ba lệnh shell. Gate không thể bị model thuyết
phục. Và điều kiện 3 ("không spawn reviewer thì vi phạm") kiểm được **bằng file system**: run không
thể bịa một thư mục trong `cache/delegation/live/` do host tạo.

## 5. Hợp đồng — thứ bản trước thiếu

Người đọc độc lập hỏi bốn câu; đây là câu trả lời, dưới dạng hợp đồng.

### 5.1 `ctt_start(workflow)`

```
input :  workflow (string, bắt buộc)  - id workflow đã chọn từ menu
         workdir  (path, mặc định = cwd)
output:  {goal_text: str, workflow_json: path, goal_md: path, pages: [str]}
side effects: ghi 2 file; không sửa gì khác; không gọi model

workflow_json = <workdir>/WORKFLOW.json      goal_md = <workdir>/GOAL.md
`<workdir>` mặc định = cwd. Không ghi vào plugin, không ghi vào plugin-data.

`pages`     : thứ tự node của workflow, đọc từ md-catalog/workflows/<id>.md
`selection_hash` : **cách lấy**: `ctt_start` không tự băm. Nó đọc workflow từ
                   `md-catalog/workflows/<id>.md` bằng loader catalogue hiện có, và lấy đúng giá trị
                   `content_hash` mà `ctt_workflows.py` đặt vào `result['content_hash'] = digest(result)`
                   (dòng 855) - cùng giá trị đang nằm ở `pyramid.selection.content_hash` của mission
                   (ví dụ `99d0d70c0810…`). Không có hàm băm thứ hai: hai cách băm là hai nguồn lệch.
                   `pages` lấy từ `steps` của cùng kết quả đó, theo đúng thứ tự catalogue trả về.
`goal_text` : nội dung GOAL.md, dựng theo §5.5
```

### 5.2 `WORKFLOW.json` — `ctt_start` ghi, run không sửa

```json
{"workflow": "fix-app", "selection_hash": "<content_hash đã chọn>",
 "pages": ["authority", "contract", "policy", "..."]}
```

`pages` là **thứ tự đọc**, lấy từ catalogue, không lấy từ run. Gate `pages` đọc chính file này.

### 5.3 `walk.json` — run ghi, mỗi lần đọc một trang

```json
{"read": [{"page": "authority", "at": "2026-12-08T19:40:00Z", "tool_call_id": "call_..."}]}
```

### 5.4 `reviewers.json` — schema đầy đủ ở `scripts/reviewers.schema.json`

```json
{"input":  {"reviewer": "sa-0-...", "delegation_id": "deleg_...", "verdict": "PASS",
            "criteria_review": {"criteria": [{"id": "...", "tier": 1}]}},
 "output": {"reviewer": "sa-0-...", "delegation_id": "deleg_...", "verdict": "FAIL",
            "grades": [{"id": "...", "verdict": "met|failed|unverified", "evidence": "..."}]}}
```

`delegation_id` phải khớp `^deleg_[0-9a-f]+$` và resolve tới một thư mục host tạo. Một grade **không
có evidence** bị schema từ chối, vì verdict không kèm quan sát đúng là lỗi gate sinh ra để bắt.

### 5.5 `GOAL.md` — chữ, không phải JSON

**Sửa một chỗ lệch:** sơ đồ §4 từng ghi "GOAL.md (9 stage + FINISH LINE)" - sai. 9 stage là
**các trang** của workflow, không phải các mục của GOAL.md. Một người đọc bắt được chỗ đó, nên nó
được sửa ở đây thay vì để hai mô tả cùng tồn tại.

Đúng năm mục, theo thứ tự:

1. `# Goal` — một câu, lấy từ request của người dùng.
2. `# Pages` — danh sách trang theo thứ tự, mỗi trang một dòng `- <page_id>`.
3. `# Finish line` — ba điều kiện ở §2, nguyên văn, đánh số 1–3.
4. `# When a gate is red` — "đọc output của gate và làm tiếp; không được tuyên bố xong".
5. `# Evidence` — ba đường dẫn sẽ tồn tại: `WORKFLOW.json`, `walk.json`, `reviewers.json`.

Không có mục thứ sáu. Một GOAL.md dài hơn năm mục là dấu hiệu đang nhét quy trình vào prompt..

## 6. Xoá gì, giữ gì

**XOÁ** (đây là chỗ máy móc từ chối):

| thứ | ở đâu | thay bằng |
|---|---|---|
| page walk engine (`_open_page`, `_selection_steps`, advance-on-evidence) | ctt_runtime, workflow_service | thứ tự trang trong GOAL.md; gate `pages` kiểm |
| notice mỗi lượt | ctt_host | gate fail → output thành prompt (Hermes tự làm) |
| guard close (`_ungraded_commitments`) | ctt_runtime | gate `tier1` |
| guard đề (`_approved_criteria`, `_unruled_exam`) | ctt_runtime | gate `tier1` + chữ trong node review-input |
| `_adopt_or_refuse` / `_merge_plan` / drift | ctt_runtime | không cần: không còn mission state để lệch |
| `grade()` + giới hạn theo approved-set | workflow_service | verdict nằm trong `reviewers.json`; gate đọc |
| mission store (sqlite) | plugin-data | `WORKFLOW.json` / `walk.json` / `reviewers.json` trong workspace |
| `ctt_policy.machinery_text` / `is_continuation` | ctt_policy | Hermes goal tự tiếp; không cần đoán continuation |

**GIỮ**:

| thứ | vì sao |
|---|---|
| `md-catalog/` + 9 node + workflow md | 94% giá trị; sửa chữ là sửa hành vi |
| menu chọn workflow (`rank`/`inspect`/`compose`) | **đặc tả**: Decision chỉ xếp hạng các workflow *anh em* cùng cấp; model chính đọc từ hạng cao xuống, dừng ở ứng viên đầu tiên đủ khớp, hoặc `compose` workflow riêng từ plan/node nếu không có cái nào khớp; không bao giờ bắt quét hết |
| `ctt_context` | chọn context theo nguồn, không phải từ chối |
| `scripts/measure_artifact.py` | đo khách quan, không từ chối |
| `scripts/goal_gates.py` | **cái thay thế toàn bộ phần từ chối** |

Kết quả dự kiến: **~10k dòng → dưới 1.5k** (chủ yếu là đọc catalogue + menu), 15 điểm từ chối → 0.

## 7. Lộ trình — mỗi giai đoạn có hợp đồng, không chỉ có tên

Mỗi giai đoạn là **một hoặc vài commit liền nhau trên cùng nhánh**, mỗi commit đẩy lên GitHub ngay.
"Commit boundary" là mốc để `git revert` trúng.

### P0 — chốt mốc

| | |
|---|---|
| Inputs | HEAD hiện tại của nhánh đang chạy |
| Outputs | tag `runtime-v3.4.10-last` = `ef58e42`, đã push; nhánh `refactor/goal-native` |
| Verification | `git ls-remote origin refs/tags/runtime-v3.4.10-last` → `ef58e42d73164ca2ac414bccb6b6a4575fc66455` |
| Commit boundary | tag, không phải commit |
| Revert | không cần — P0 không sửa gì |
| Trạng thái | ✅ xong |

### P1 — dựng đường song song, chưa xoá gì

| | |
|---|---|
| Inputs | P0 xong; `md-catalog/` hiện có |
| Outputs | `ctt_goal.py`, `ctt-goal.md`, `_arm_goal` trong `ctt_host.py`, 3 gate trong `scripts/goal_gates.py`, `scripts/reviewers.schema.json`, `docs/REFUSAL-INVENTORY.md`, `docs/ROLLBACK-RECORD.md`, test cho tất cả |
| Verification | `pytest tests/test_ctt_goal.py tests/test_ctt_goal_gaps.py tests/test_goal_arms_at_mission_entry.py tests/test_goal_gates.py tests/test_refusal_inventory.py -q` → 42 passed. Và: mission vào → `goal_armed` với 3 gate đọc từ `ctt-goal.md`; bản khai hỏng → `goal_arm_failed`, mission vẫn chạy |
| Commit boundary | toàn bộ dải `1534295..HEAD`: `e993158` → `569784c` → `1e72ef2` → `53bb174` → `3358363` → `c15a9e3` → `f268c14` → `0ee78ff`. Biên là commit cuối cùng của dải, và dải mới là thứ được revert |
| Revert | `git revert --no-commit 1534295..HEAD` — đo trên tip `0ee78ff`: **8 commit revert sạch**, xoá đúng mọi thứ P1 thêm. Revert **một** commit ở giữa sẽ xung đột; đó là lý do lệnh ở đây là dải, không phải danh sách hash |
| Còn lại | `ctt_start(workflow)` chưa viết (§5.1). Gate `pages` tạm đọc `WORKFLOW.json` **hoặc** `mission-state.json`; khi `ctt_start` có thì bỏ đường thứ hai |
| Trạng thái | 🟡 phần lớn xong, `ctt_start` còn thiếu |

### P2 — đo trên 3 chủ đề, không phải 1

| | |
|---|---|
| Inputs | P1 xong; brief village/city/pelican; 5 arm: none, superpowers, ctt, skill, goal |
| Outputs | `docs/P2-RESULT.md` + receipt từng lượt (JSON: arm, chủ đề, thời gian, byte, hash artifact, `tier1_all_met`) + bảng chấm mù |
| Verification | Reviewer chấm **không biết tên arm**; mọi con số trong `P2-RESULT.md` trỏ được về một receipt |
| Điều kiện sang P3 (đủ cả ba) | (a) arm `goal` chạy đủ 2 tầng review trên **≥2/3** chủ đề; (b) không tệ hơn arm `ctt` ở `would-pay-for`; (c) `tier1_all_met` đạt **ít nhất 1 lần** |
| Ai ghi, ở đâu | agent chính ghi `docs/P2-RESULT.md` + receipt và commit cùng mẻ chạy. Kết quả P2 là một file trong repo, không phải "ai đó nhớ" |
| Commit boundary | commit của mẻ chạy + commit `docs/P2-RESULT.md` |
| Revert | `git revert <commit P2>` — chỉ revert tài liệu và receipt; P2 không sửa code |
| Trạng thái | ⬜ **chưa chạy** — đây là lý do tiêu chí 9 bị chấm chưa đạt |

### P3 — xoá

| | |
|---|---|
| Inputs | P2 đạt **cả ba** điều kiện |
| Outputs | các nhóm ở §6 bị xoá, mỗi nhóm một commit; test của code đã xoá bị xoá, test hành vi còn chuyển sang test gate |
| Verification | `docs/REFUSAL-INVENTORY.md` cập nhật cột "Done?" = yes từng dòng; `tests/test_refusal_inventory.py` xanh (nó fail nếu bảng và code lệch); toàn bộ suite xanh |
| Commit boundary | một commit mỗi nhóm — **chưa tồn tại**, nên chưa có hash. Thành viên từng nhóm, theo `file:function` để không phải đoán:\n\n**Quy tắc biên, để không mơ hồ lần nữa.** Mỗi hàm **thuộc đúng một nhóm để XOÁ**. Bất kỳ nhóm nào
cũng được **SỬA** một hàm, kể cả hàm không xoá. Ràng buộc thứ tự chỉ phát sinh khi hàm bị sửa **cũng**
bị xoá ở nhóm khác: khi đó nhóm **sửa** phải land trước nhóm **xoá** (thứ tự triển khai G1→G7).

Bản trước tôi viết "chỉ được sửa hàm mà nhóm sau xoá" - **sai**, và vòng đọc thứ 7 bắt được: G3 sửa
`_open_page`, hàm này **được giữ** (chỉ bỏ phần dựng notice), nên không nhóm nào xoá nó và không có
ràng buộc thứ tự nào. Luật đúng là cái ngay trên, không phải câu tôi viết trước đó.

| nhóm | xoá (DELETE) | sửa (EDIT, hàm thuộc nhóm sau) |
|---|---|---|
| G1 | `ctt_host.py:_WORKFLOW_REFUSAL` (đn :26; đọc ~:735; ghi ~:798; xoá ở ~:739) | – |
| G2 | `ctt_policy.py:is_continuation`, `ctt_policy.py:machinery_text` | – |
| G3 | `ctt_runtime.py:goal_progress` | `_open_page`: bỏ phần dựng notice |
| G4 | `ctt_runtime.py:_approved_criteria:266`, `_unruled_exam:283`, `_ungraded_commitments:301` | `checkpoint:1692` - xoá **hai lời gọi guard** ở `:1745` và `:1756`. `checkpoint` **thuộc G7**, G4 chỉ sửa nó |
| G5 | `ctt_workflow_service.py:_adopt_or_refuse`, `ctt_runtime.py:_merge_plan` | nhánh drift trong `checkpoint` |
| G6 | `ctt_workflow_service.py:_refuse`, `ctt_workflow_service.py:next_page` | advance-on-evidence trong `ctt_runtime.py` |
| G7 | `ctt_runtime.py:close_task:2640`, `checkpoint:1692`, `journal:2679`, `journal_count:2671`, `ensure:1538`, `resolve:1648` | – |

Vì G4 và G5 **sửa** `checkpoint` - hàm G7 sẽ xoá - nên chúng phải land trước G7; còn G3 sửa `_open_page` (được giữ) nên không ràng buộc gì. Thứ tự xoá G7→G1 là bắt buộc: xoá `checkpoint` trước
khi G4 rút guard khỏi nó là xoá một hàm còn việc. `scripts/check_plan_groups.py` đọc chính bảng này
và fail nếu một hàm xuất hiện ở hai cột xoá. Revert ngược **G7→G1**; hai nhóm chồng file thì revert nhóm sau trước |
| Revert | `git revert <hash nhóm đó>`; nhiều nhóm chồng file thì revert ngược thứ tự như P1 |
| Trạng thái | ⬜ chưa tới |

### P4 — đóng

| | |
|---|---|
| Inputs | P3 xong |
| Outputs | README nói rõ từ 4.0 CTT cần goal nội bộ + 3 gate; `plugin.yaml` bump `4.0.0`; entry plugin index |
| Verification | `hermes plugins doctor .` sạch; README mô tả đúng ba gate |
| Commit boundary | một commit |
| Revert | `git revert <hash>` |
| Trạng thái | ⬜ chưa tới |

### Quay về mốc — lệnh cụ thể

```bash
# 1. xem đang cách mốc bao xa
git log --oneline ef58e42..HEAD

# 2. quay về mốc, giữ lịch sử (an toàn, đẩy được). Dùng DẢI, không liệt kê hash:
#    liệt kê hash sẽ lệch ngay khi có commit mới, và đã lệch một lần.
git revert --no-commit 1534295..HEAD      # toàn bộ P1, mới-nhất-trước, git tự sắp
git commit -m "rollback: return to runtime-v3.4.10-last"

# 3. hoặc nhánh sạch đúng bằng mốc (không giữ lịch sử)
git checkout -B refactor/rollback ef58e42

# 4. kiểm sau khi quay
git diff --stat ef58e42 HEAD    # cách 3 phải rỗng
```

## 8. Rủi ro — kèm giá

| # | rủi ro | giá nếu xảy ra | giảm thiểu |
|---|---|---|---|
| 1 | Gate 3 phụ thuộc `cache/delegation/live/`, một chi tiết của Hermes | Điều kiện 3 quay về là **lời khai**; cơ chế chống tự chấm mất giá trị trên host khác | Định nghĩa "handle" trừu tượng: id nào host ghi ra đĩa. Host không có thì gate 3 báo rõ "no delegation handle on this host" thay vì xanh giả |
| 2 | Goal nội bộ là code plugin, phải tự bảo trì | ~300 dòng phải theo dõi khi Hermes đổi; nếu Hermes mở API goal thì thành nợ | Module nhỏ, một file, chỉ stdlib; ghi trong README |
| 3 | Mất mission state (sqlite) | Resume qua session khác chỉ dựa vào file workspace; run dở dang không có lịch sử checkpoint | Chấp nhận: file người đọc được, sqlite thì không. `walk.json` ghi mỗi trang kèm `tool_call_id` nên vẫn truy được |
| 4 | P2 fail | Không xoá gì; mất một mẻ đo — ước tính **3 chủ đề × 5 arm ≈ 6–8 giờ máy** | Đó là mục đích: biết runtime đang mua gì, bằng số, trước khi xoá |
| 5 | Gate có lỗ như lỗi đã tìm thấy (`failed` bị tính là "có verdict") | Gate **chứng nhận** một artifact đã hỏng — tệ hơn không có gate | Mỗi nhánh của gate có test riêng; lỗ đó đã có regression test `test_a_failed_grade_keeps_the_gate_red` |

## 9. Việc làm ngay sau bản này

1. Viết `ctt_start(workflow)` theo §5.1 — thứ duy nhất P1 còn thiếu.
2. Chạy P2 trên 3 chủ đề, ghi `docs/P2-RESULT.md` kèm receipt.
3. Chỉ xoá khi P2 đạt cả ba điều kiện. Trước đó không xoá dòng nào.
