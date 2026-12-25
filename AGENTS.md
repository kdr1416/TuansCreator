# VideoCreatorAI

Dùng skill codebase-memory đã cài khi khảo sát cấu trúc code.

Việc trên một tập: chạy `python -B -m harness.context --episode <id>` rồi đọc đúng các file ở dòng `Đọc:`. Góp ý sửa nhỏ: chỉ đọc theo bảng "Sửa gì đọc nấy" ở [brand/AGENTS.md](brand/AGENTS.md). Việc trên hệ thống: đọc [core/rules](core/rules/), [brand/AGENTS.md](brand/AGENTS.md) và file sẽ sửa.

Khi mâu thuẫn, ưu tiên dữ kiện và quyền sử dụng > quy tắc cứng core > brand > tập. Ghi ngoại lệ của tập trong `overrides` kèm lý do và người duyệt.

## Skill theo việc

Việc trên một tập: gọi skill `video-episode` trước, rồi skill theo yêu cầu. Skill dùng chung cho `explainer` và `footage-edit`; quy trình 4 cổng ở [core/rules/workflow.md](core/rules/workflow.md).

| Yêu cầu | Skill |
| --- | --- |
| Tập mới, kịch bản, lời thoại, storyboard, paper edit (G1) | `video-script` |
| Tư liệu, frame xem trước, hướng hình (G2) | `video-look` |
| Giọng, cắt đoạn, cue, transcript (G2) | `video-voice` |
| Dựng hoặc sửa cảnh, SFX, ảnh tổng theo lô (G3) | `video-build` |
| Bản nháp MP4, tự chấm, góp ý của Owner (G4) | `video-review` |
| Bản ngôn ngữ khác | `video-localize` |
| Render bản cuối (Owner xác nhận) | `video-release` |

## Harness

Dùng `status` và `check` theo [hướng dẫn harness](docs/harness/README.md). Owner xác nhận render bản cuối tại terminal tương tác qua harness. M1 chưa có lệnh render bản cuối.

Sửa code thì chạy `python -B -m tools.run_tests <file đã sửa>`, trước khi giao chạy cả bộ `python -B -m tools.run_tests`. Quota theo tập: `python -B -m tools.session_cost`.

Chỉ dẫn lấy `AGENTS.md` làm nguồn duy nhất (`CLAUDE.md` và `GEMINI.md` chỉ là con trỏ `@AGENTS.md`). Mỗi file chỉ dẫn, quy tắc hoặc skill phải < 12.000 ký tự. Skill chỉ sửa ở `core/skills/`; sinh bản sao vật lý sang `.claude/skills/`, `.agents/skills/`, `.codex/skills/`, `.gemini/skills/` bằng `python -B -m tools.sync_skills` (không dùng symlink), kiểm bằng `--check`. Skill bỏ đi: lưu bản gốc vào `core/archive/` rồi chạy `--prune`.
