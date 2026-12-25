# Bước 1: đo quota, chạy test song song, lệnh sửa edit.json

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Một lệnh sửa trọn `edit.json` (sửa, lint, build, ảnh kiểm), bộ test dưới 1 phút, và số đo quota theo tập.

**Architecture:** Bốn module Python mỏng gọi lại hàm có sẵn (`lint_edit`, `build_props`, `render_edit.remotion`, `check_render`). Ảnh tĩnh do một script Node trong `engines/remotion/scripts/` chụp bằng một trình duyệt.

**Tech Stack:** Python 3.12 (stdlib, PIL có sẵn), `unittest`, Remotion 4.0.242.

**Spec:** [2026-12-25-tai-cau-truc-opus-design.md](../specs/2026-12-25-tai-cau-truc-opus-design.md), bước 1.

## Global Constraints

- Phần quota tăng thêm không quá 15% hạn mức tuần; trên 10% thì báo Owner. 1% tuần ≈ 4,25 USD.
- Không commit, không hoàn tác thay đổi có sẵn của Owner, không xoá file không do công cụ tạo.
- Không thêm thư viện, không tải trình duyệt mới.
- Đầu ra in gọn, tiếng Việt hoặc theo kiểu tool hiện có.

## Review Focus

- `edit.json` dùng CRLF hoặc thụt 2: ghi lại phải giữ nguyên kiểu, chỉ dòng sửa thay đổi (task 3).
- `id` gõ sai: báo lỗi, file giữ nguyên từng byte (task 3).
- Build lỗi sau khi lint đạt: trả lại cả `edit.json` và `props.json` (task 3).
- Xoá B-roll đang được `holdUntil` hoặc SFX `on` trỏ tới: báo lỗi (task 3).
- Bundle cũ sau khi sửa mã dựng hình, hoặc media của tập khác: phải tạo lại, nối lại media mỗi lần (task 4).

---

### Task 1: `tools/session_cost.py`

**Files:** Create `tools/session_cost.py`, `tests/test_session_cost.py`

**Interfaces:** Produces `cost_of(model: str, usage: dict) -> float`; `read_session(path: Path) -> list[Turn]`, `Turn(day, episode, kind, usd, agent)`; `main(["--days", "7"])`.

- [x] Test: `cost_of("claude-opus-5-6", …)` với 1M mỗi loại (vào 4, ra 20, đọc cache 0,2, ghi cache 1 giờ 8, 5 phút 5) = 37,2; Sonnet bằng nửa. Hai dòng cùng `message.id` tính một lượt. Lượt sau khi nhắc `episodes/<id>` thuộc tập đó tới khi nhắc tập khác. File trong `subagents/` tính vào phần agent và vào tập của phiên cha.
- [x] Viết code. In mỗi tập: lượt, USD, phần agent; dòng cuối: tổng và ≈ % hạn mức tuần.
- [x] `python -B -m unittest tests.test_session_cost` đạt; chạy thật dưới 1 phút.

### Task 2: `tools/run_tests.py` và hai test lỗi

**Files:** Create `tools/run_tests.py`, `tests/test_run_tests.py`. Modify `tools/render_edit.py` (`put_media`), `tests/test_policy.py` (import)

**Interfaces:** Produces `related(paths: list[str]) -> set[str]` (tên module test có import bắc cầu tới file); `main(argv) -> int`, mã thoát khác 0 khi có test lỗi hoặc số chạy khác số tìm thấy.

Đổi so với thiết kế: thay `--changed` bằng nêu tên file (`run_tests tools/edit.py`), vì cây làm việc luôn có hàng chục file đổi nên `--changed` sẽ luôn chạy cả bộ.

- [x] Test: `related(["tools/plan_edit.py"])` chứa `test_plan_edit`, `test_build_edit`, không chứa `test_session_cost`; file không phải Python → mọi module.
- [x] Code: 5 tiến trình, tách từng test của `test_check_seek`, `test_lint_scene`.
- [x] Gọi `filecmp.clear_cache()` trước khi so trong `put_media`; `test_policy` import được bằng cả hai cách gọi.
- [x] Chạy cả bộ: đạt hết, dưới 1 phút.

### Task 3: `tools/edit.py`

**Files:** Create `tools/edit.py`, `tests/test_edit.py`. Modify `tools/lint_edit.py` (tách `save_log(edit, result)` khỏi `main`)

**Interfaces:** Produces `apply_change(edit: dict, change: dict) -> dict` (bản mới, ném `EditError`); `dump_like(text: str, data: dict) -> str`; `diff(before, after) -> list[str]`; `main(argv) -> int`: 0 đạt, 2 không ghi.

Quy tắc: thứ tự `remove` → `set` → `add`. `set` là JSON Merge Patch (dict gộp, `null` bỏ trường, danh sách thay cả). Mục trong `add` nhận `"after": "<id>"` (`null` = đầu danh sách), mặc định cuối. Trường trỏ tới id khác: `segment`, `on`, `pairWith`, `holdUntil`. Lỗi lint so trước/sau bằng mã và nội dung đã thay số bằng `#`, để mốc giờ dời không thành lỗi mới.

- [x] Test các mục trong Review Focus (trừ bundle), thêm: lỗi chặn mới thì không ghi; lỗi chặn cũ thì ghi nhưng không build; `--dry-run` không ghi; bản cũ nằm ở `build/history/`.
- [x] Viết code, chạy `tests.test_edit`, `tests.test_lint_edit` đạt.

### Task 4: Ảnh kiểm

**Files:** Create `tools/still_sheet.py`, `engines/remotion/scripts/stills.mjs`, `tests/test_still_sheet.py`. Modify `tools/check_render.py` (tách `board`), `tools/edit.py` (`--sheet`, `--at`)

**Interfaces:** Produces `board(pictures, labels, out, cols=6) -> Path`; `moments(props, ids) -> list[tuple[int, str]]`; `make(episode: Path, props: dict, shots: list[tuple[int, str]]) -> Path` ghi `build/tmp/edit-sheet.jpg`.

- [x] Test: `moments` cho ba khung nằm trong mục (kể cả mục 3 khung); khoá bundle đổi khi một file nguồn đổi; media là file của đúng tập sau hai lần gọi.
- [x] Code: bundle ở `build/tmp/still-bundle/`, media nối bằng hard link (không được thì chép).

### Task 5: Thử thật

- [x] Chép một tập thành tập thử, sửa một chữ nhấn với `--sheet`, xem ảnh, thử một lỗi chặn, rồi xoá bản thử.
- [x] Chạy cả bộ test và `sync_skills --check`. Thêm một dòng `tools.edit`, `tools.run_tests` vào `video-build` và `AGENTS.md`; phần tài liệu còn lại thuộc bước 2.
