---
name: video-episode
description: Entry point for any work on a video, both profiles. Use when starting a new video, resuming in a new chat, or when the person says "làm video mới", "làm tiếp", "tới đâu rồi". Finds the next step, sets up the folder and says which skill to run next.
---

# Episode (mở video, biết bước kế)

Gọi đầu tiên mỗi khi bắt đầu làm việc trên một video. Các bước và lần dừng: [rules/workflow.md](../../rules/workflow.md).

## Làm tiếp

1. `python -B -m harness.context` (video gần nhất) hoặc thêm `--episode <id>`: cổng, `edit.json` đang dùng, góp ý mới nhất, lint, mục "Mở", bước kế.
2. Đọc `episode.json` (`profile`, `overrides`) và đúng các file ở dòng `Đọc:`. Chỉ sửa nhỏ thì đọc theo bảng "Sửa gì đọc nấy" ở [brand/AGENTS.md](../../../brand/AGENTS.md).
3. Nói với người dùng một, hai câu: video nào, đã xong tới đâu, giờ làm gì. Rồi làm luôn, không đợi.

## Làm video mới

1. Hỏi lần lượt, mỗi lần một câu, kèm đề xuất; điều đã biết thì bỏ qua:
   - Video quay sẵn, hay video minh hoạ có giọng đọc?
   - Tư liệu (video quay, bài viết, ảnh, giọng) nằm ở thư mục nào?
   - Người xem cần nhớ điều gì nhất sau khi xem?
2. Tạo `episodes/<id>/`. `<id>` đặt theo chủ đề, không dấu, nối bằng gạch ngang, **không chứa tên người bệnh**:
   - `episode.json`, `topic` là tên dễ đọc hiện trên trang; số phiên bản lấy ở `core/VERSION` và `brand/VERSION`, `brand.id` ở `brand/brand.json`; video minh hoạ dùng `"profile": "explainer"` và bỏ `style`:
     `{"id": "<id>", "version": "0.0.1", "profile": "footage-edit", "style": "footage-edit-punchy", "core": {"version": "…"}, "brand": {"id": "…", "version": "…"}, "topic": "…", "language": "vi", "distribution_platform": ["tiktok", "instagram-reels"], "audience": ["…"], "overrides": [], "target_duration_sec": {"min": 55, "max": 80}, "frame": {"width": 1080, "height": 1920, "fps": 30, "aspect": "9:16"}}`
   - `AGENTS.md` (con trỏ tới episode.json, PROFILE, style, decisions), `decisions.md`.
   - `source/` (tư liệu, `claims.csv`, `assets.csv`), `voice/`, `review/` (thứ người dùng xem), `build/` (sinh lại được; `build/history/` giữ bản cũ), `output/`.
3. **Chép** tư liệu vào `source/`, không dời hay sửa file gốc của người dùng. Tên file có họ tên người bệnh thì đổi tên bản chép.
4. Ghi mục "Tạo tập" trong `decisions.md`: lời người dùng, nguồn tư liệu và quyền dùng, ngoại lệ (nếu có, vào `overrides` với `rule: "brand:styles/<profile>:<mã luật>"`, lý do).
5. Sang [video-script](../video-script/SKILL.md), làm tới lần dừng đầu tiên.

## Ghi duyệt

- Mỗi cổng một mục `decisions.md`: ngày, câu người dùng nói, phạm vi (cảnh, revision; duyệt một phần ghi rõ phần nào).
- Im lặng, file mới tạo hay mặc định trong HTML đều là `pending`. Chỗ `work.stops` không dừng thì ghi "làm luôn" và đi tiếp.
- Mục "Mở" giữ điều còn thiếu: nguồn, quyền tư liệu. Xoá khi đã có.
- Góp ý lặp lại ở video khác: đề xuất ghi vào quy tắc riêng, cách làm ở `AGENTS.md` gốc.
