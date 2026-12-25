---
name: video-episode
description: Entry point for any work on a video episode, both profiles. Use when opening or creating an episode, resuming in a new chat, or when the Owner asks "tới đâu rồi", "làm tiếp tập …", "tạo tập mới". Reports the current gate, the pending doctor/legal list and which skill to run next.
---

# Episode (mở tập, báo cổng kế tiếp)

Gọi đầu tiên mỗi khi bắt đầu làm việc trên một tập. Workflow: [rules/workflow.md](../../rules/workflow.md) (cổng G1–G4 và phát hành).

## Mở tập có sẵn

1. `python -B -m harness.context --episode <id>`: cổng, `edit.json` đang dùng, góp ý mới nhất, lint, mục "Mở", bước kế.
2. Đọc `episode.json` (`profile`, `overrides`) và đúng các file ở dòng `Đọc:`. Chỉ sửa nhỏ thì đọc theo bảng "Sửa gì đọc nấy" ở [brand/AGENTS.md](../../../brand/AGENTS.md).
3. Báo Owner ngắn: cổng hiện tại, việc kế tiếp, danh sách treo (bác sĩ/pháp lý), skill sẽ dùng (bảng ở `AGENTS.md` gốc).

## Tạo tập mới

1. Thư mục `episodes/<id>/`: `episode.json` (`profile`, nền tảng, đối tượng, thời lượng mục tiêu, ghim phiên bản core/brand), `AGENTS.md` (con trỏ tới episode.json, PROFILE, style, decisions), `decisions.md`, `source/` (tư liệu, `claims.csv`, `assets.csv`), `voice/`, `review/` (thứ Owner xem), `build/` (sinh lại được; `build/history/` giữ bản cũ), `output/` (nháp, bản cuối). Script dùng từ tập thứ hai thì đưa vào `tools/`.
2. Đăng ký harness `harness/episodes/<id>.json` (`rules` trỏ `brand/`).
3. Ghi mục "Tạo tập" trong `decisions.md`: lời Owner, quyền tư liệu đã xác nhận, ngoại lệ style (nếu có, vào `overrides` với `rule: "brand:styles/<profile>:<mã luật>"`, lý do, người duyệt).

## Ghi duyệt

- Mỗi cổng một mục `decisions.md`: ngày, câu Owner nói nguyên văn, phạm vi (cảnh, revision; duyệt một phần ghi rõ phần nào). Ghi xong nhắc Owner mở phiên mới cho cổng kế.
- Im lặng, file mới tạo hay mặc định trong HTML đều là `pending`.
- Mục "Mở" giữ danh sách treo: điểm, người cần duyệt (bác sĩ/pháp lý), cổng bị chặn. Xoá khỏi "Mở" khi Owner báo đã duyệt.
- Bài học dùng lại cho kênh: đề xuất vào `brand/styles/<profile>.md` (Owner duyệt).
