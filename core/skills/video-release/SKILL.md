---
name: video-release
description: Final render after G4, both profiles. Use only when the Owner explicitly asks to render the final version ("render bản cuối", "xuất bản cuối") and confirms on the terminal; checks the pending doctor/legal list, renders, verifies with ffprobe, makes the thumbnail and RENDER-REPORT.
---

# Release (phát hành)

**Chỉ chạy khi Owner xác nhận trực tiếp** bản cuối; không commit thay Owner. Harness M1 luôn chặn `final-render` (`final_execution_unavailable`): ghi lý do render ngoài harness vào `decisions.md`.

## Điều kiện

- G4 đã duyệt trên đúng revision (hoặc Owner duyệt rõ bỏ qua).
- Danh sách treo rỗng: mọi claim xuất hiện có `medical_status` và `legal_status` = `approved`; hình giải phẫu, bản đồ, học vị đã duyệt. Owner báo "bác sĩ, pháp lý đã duyệt" → cập nhật `claims.csv` và ghi lời nguyên văn.
- Mọi asset xuất hiện `cleared` cho bản giao.
- `official-timing` eligible.

## Các bước

1. **Render** cùng lệnh với bản nháp ([video-review](../video-review/SKILL.md) bước 1), có SFX, master theo PROFILE (footage-edit: `--out output/final.mp4`). Bản cuối cũ vào `build/history/`, không ghi đè.
2. **Kiểm file** như bản nháp (ffprobe, ebur128, render log). Thêm: sha256, so số khung với bản nháp đã duyệt.
3. **Xem bản thật.** Một khung mỗi cảnh (`review/final-sheet.png`); nghe đầu, cuối, chỗ có số và các điểm nối.
4. **Ảnh bìa.** Khung đứng yên, chữ đọc được ở cỡ nhỏ, nội dung trung tính: `ffmpeg -v error -ss <t> -i <mp4> -map 0:v:0 -frames:v 1 output/thumbnail.png`.
5. **Giao.** `output/final.mp4`, `output/thumbnail.png`, `review/RENDER-REPORT.md` (revision, sha256, ffprobe, độ to, lệnh đã chạy, timestamp ảnh bìa, ghi công asset, điểm lưu ý), `review/SFX-LIST.md`. Ghi mục "Duyệt cuối và render" trong `decisions.md`; Owner duyệt MP4 thì thêm dòng duyệt.
6. **Dọn.** Owner duyệt MP4 cuối: `python -B -m tools.clean_episode --episode <id>` liệt kê nháp cũ, bundle; Owner đồng ý thì thêm `--apply`.

Sửa sau phát hành (đổi cảnh, thêm tư liệu): quay về cổng sở hữu thay đổi, rồi G4 và phát hành lại.
