# CTT tái cấu trúc: bỏ máy móc từ chối, thay bằng goal nội bộ + gate

Trạng thái: **đề xuất để duyệt**. Chưa xoá gì. Mọi bước dưới đây là một commit riêng, revert được.

## 1. Vì sao đổi — bằng chứng, không phải cảm tính

Cùng một brief pelican, cùng model `gpt-6-luna-silicloud`, cùng budget 1800s:

| arm | thời gian | artifact | input review | output review | tự nhận xong? |
|---|---|---|---|---|---|
| none | 114s | 4426 B | – | – | – |
| superpowers | 92s | 4938 B | – | – | – |
| **ctt (plugin, r67)** | **1380s** | 3910 B | **không** | **không** | không, kẹt `active` |
| skill (chữ, không plugin) | 153s | 3025 B | không | không | **có — NOTES khai sai** |
| **goal (chữ + hợp đồng, r70)** | **466s** | **4718 B** | **có, bắt được lỗi thật** | có | **không — tự từ chối** |

Arm **không có plugin nào** là arm duy nhất chạy đủ hai tầng review, artifact lớn nhất, và là arm
duy nhất tự nói *"Tier 1 is therefore unverified; I can't call the task complete"*.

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

## 2. Hiện trạng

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

## 3. Kiến trúc đích

**CTT = 1 tool + 1 goal contract + markdown.** Ba thứ, không hơn.

```
┌─ md-catalog/ ────────────────────────────┐   sửa chữ = sửa hành vi. Không cần code.
│  9 node bắt buộc + 18 node tùy chọn       │   đây là nơi 94% giá trị đang nằm
└───────────────────────────────────────────┘
                   │
┌─ tool duy nhất: ctt_start(workflow) ─────┐   mở menu chọn workflow, ghi vào workspace:
│  WORKFLOW.json  (danh sách trang)         │   - WORKFLOW.json
│  GOAL.md        (chữ + hợp đồng hoàn thành)│   - GOAL.md (9 stage + FINISH LINE)
│  trả về goal text để host arm goal        │
└───────────────────────────────────────────┘
                   │
┌─ Hermes goal ────────────────────────────┐   judge model riêng, không phải session tự chấm
│  /subgoal  = 3 điều kiện của anh          │
│  gates     = scripts/goal_gates.py        │
└───────────────────────────────────────────┘
                   │
┌─ 3 gate tất định (đã dựng, 8 test) ──────┐
│  pages      mọi trang trong WORKFLOW.json có trong walk.json
│  tier1      mọi tiêu chí tầng 1 có verdict từ output reviewer
│  reviewers  verdict trỏ tới delegation id resolve được → chống tự chấm
└───────────────────────────────────────────┘
```

**Điểm mấu chốt:** ba điều kiện anh đặt ra trở thành ba lệnh shell. Gate không thể bị model thuyết
phục. Và điều kiện 3 ("không spawn reviewer thì vi phạm") kiểm được **bằng file system**: run không
thể bịa một thư mục trong `cache/delegation/live/` do host tạo.

## 4. Xoá gì, giữ gì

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
| menu chọn workflow (`rank`/`inspect`/`compose`) | đúng đặc tả anh đã chốt |
| `ctt_context` | chọn context theo nguồn, không phải từ chối |
| `scripts/measure_artifact.py` | đo khách quan, không từ chối |
| `scripts/goal_gates.py` | **cái thay thế toàn bộ phần từ chối** |

Kết quả dự kiến: **~10k dòng → dưới 1.5k** (chủ yếu là đọc catalogue + menu), 15 điểm từ chối → 0.

## 5. Lộ trình — 5 giai đoạn, mỗi giai đoạn revert được

**P0 — chốt mốc.** Tag `runtime-v3.4.10-last` tại HEAD hiện tại. Nhánh `refactor/goal-native`.
Việc: 5 phút. Không sửa gì.

**P1 — dựng đường song song, chưa xoá gì.** (đã xong phần lớn)
- `scripts/goal_gates.py` + 8 test ✅
- `GOAL.md` generator từ catalogue ✅
- `ctt_start` trả goal text + ghi WORKFLOW.json ⬜
- Sửa nốt: gate `pages` đọc danh sách trang từ **catalogue**, không từ file run tự ghi (lỗ đã biết)

**P2 — đo trên 3 chủ đề, không phải 1.** village / city / pelican, mỗi chủ đề 5 arm
(none, superpowers, ctt, skill, goal), chấm mù. Tiêu chí chuyển tiếp:
- goal arm chạy đủ 2 tầng review trên **≥2/3** chủ đề, **và**
- không tệ hơn ctt arm ở `would-pay-for`, **và**
- `tier1_all_met` đạt được ít nhất 1 lần (chứng minh đường đi tới "đạt" tồn tại)

**P3 — xoá.** Nếu P2 đạt: xoá theo bảng §4, từng nhóm một commit. Test cũ: xoá test của code đã
xoá, giữ test của hành vi còn (chuyển sang test gate).

**P4 — đóng.** README + plugin index; bump `4.0.0`; ghi rõ trong README rằng từ 4.0 CTT cần Hermes
có goal gates.

**Rollback ở bất kỳ bước nào:** `git revert <commit>` của giai đoạn đó. P0 tag là mốc quay về
nguyên trạng runtime.

## 6. Rủi ro — nói thẳng

1. **Gate 3 phụ thuộc `cache/delegation/live/`.** Đó là chi tiết của Hermes. Trên host khác phải có
   handle tương đương (id subagent nào cũng được, miễn host ghi ra đĩa). Nếu không có, gate 3 yếu
   đi và điều kiện 3 quay về là lời khai.
2. **Goal gate là tính năng của Hermes** → CTT gắn với Hermes hơn. Đúng tinh thần "CTT là lớp
   guidance", nhưng cần ghi rõ trong README.
3. **Mất mission state** → resume qua session khác dựa vào file trong workspace. Chấp nhận được vì
   file là thứ người đọc được, còn sqlite thì không.
4. **P2 có thể fail.** Khi đó không xoá gì, và ta biết runtime đang mua thứ gì — bằng số.

## 7. Việc làm ngay sau bản này

1. P0 tag.
2. Vá lỗ đã biết: gate `pages` đọc từ catalogue.
3. Chạy P2 trên 3 chủ đề (chủ đề village/city cần arm `goal`).
4. Chỉ xoá khi P2 đạt. Trước đó không xoá dòng nào.
