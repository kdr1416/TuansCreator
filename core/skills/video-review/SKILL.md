---
name: video-review
description: Gate G4, both profiles. Use when all scenes have passed G3 and a full draft MP4 with voice, captions and SFX should be rendered, self-scored and sent to the Owner, and for every round of Owner feedback on a draft ("bản nháp", "nghe bị rè", "chói tai", "S0x lệch").
---

# Review (cổng G4 · bản nháp)

Owner duyệt trên một file MP4 thật, có đủ giọng, phụ đề và SFX. Agent tự chấm trước khi gửi, để Owner chỉ thấy lỗi còn lại.

## 1. Render nháp

| explainer | footage-edit |
| --- | --- |
| `python -B -m tools.render_scenes --episode <id> --out episodes/<id>/output/render-draft.mp4`, trộn SFX theo `build/sfx.json`, rồi `python -B -m tools.master_audio --in <render.mp4> --sfx <mix.wav> --out <final.mp4> --episode <id>`. Giữ nháp trước trong `build/` | `python -B -m tools.render_edit --episode <id> [--out output/draft-g4.mp4] [--sfx-trim <dB>]`: render, master {master.lufs} LUFS, `check_render`. Nháp trước tự chuyển vào `build/history/`, log ở `build/log/`. Chạy nền (khoảng 15–20 phút) |

## 2. Tự kiểm file

- footage-edit: `check_render` báo `ok` (so từng khung với nguồn; `--sheet` ghép ảnh tổng), `python -B -m tools.listen_cuts --episode <id>` và nghe lại chỗ nó báo `LOST`/`UNSURE`.
- explainer: `ffprobe -v error -count_frames -show_streams -show_format -of json <mp4>`: H.264 + AAC, 1080×1920, 30 fps, số khung = tổng khung của timeline, thời lượng hình = tiếng; `*.render-log.json`: lỗi trang và request ngoài = 0.
- Ảnh tổng một khung mỗi cảnh; nghe đầu, cuối, mọi chỗ có số và mọi điểm nối cảnh (âm lấn, thừa, cụt).

## 3. Tự chấm

| Mục | Trọng số | Đạt (≥ 3/5) khi |
| --- | ---: | --- |
| Nhịp và hook | 30% | Hook 3–5 s vào đúng vấn đề, mỗi ý đủ thời gian đọc |
| Chữ và phụ đề | 25% | Đọc rõ cỡ điện thoại, dấu/font đúng, khớp lời |
| Bố cục và tư liệu | 20% | Một điểm nhìn mỗi cảnh, hình giải thích đúng ý |
| Giọng, SFX, đồng bộ | 15% | Lời rõ, SFX không chói, cue khớp |
| Ổn định | 10% | Không frame lỗi, thiếu font hay media |

Mốc gửi: ≥ {work.score_min}/100 và không lỗi chặn. Lỗi chặn: sai dữ kiện, mất hoặc lệch lời, chữ không đọc được, tư liệu chưa đủ quyền. Kiểm hồ sơ: claim và asset xuất hiện có trong `claims.csv`/`assets.csv`; điểm chưa duyệt nằm trong danh sách treo. Ghi `review/qa.md`: revision, file, điểm, lỗi đã sửa, kèm lệnh và kết quả của mỗi điều nói là "đã kiểm".

## 4. Gửi và sửa

Gửi Owner: đường dẫn MP4, thời lượng, điểm tự chấm, thay đổi so với nháp trước, danh sách treo. Góp ý của Owner ghi theo `cảnh hoặc timecode · lỗi · cách sửa · kiểm lại bằng gì`; sửa ở skill sở hữu (build, voice, look), kiểm bằng ảnh tĩnh hoặc đoạn ngắn quanh chỗ sửa, chỉ gửi phần thay đổi; render lại cả video khi Owner yêu cầu. Owner duyệt → ghi mục G4 (`qa-artifact` nếu harness cần). Bài học lặp lại được → đề xuất vào style.

Sau G4 → [video-release](../video-release/SKILL.md).
