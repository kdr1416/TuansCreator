---
name: video-release
description: After the draft is approved, both profiles. Use when the person likes the draft or asks to export ("xuất video", "render bản cuối"). Gets the video ready for the export button, invites the person to press it, then makes the thumbnail and tidies up. Never exports for the person.
---

# Bản cuối

**Người dùng tự xuất** bằng nút trên trang "Video của tôi". Trợ lý không chạy lệnh xuất, không bấm nút thay, kể cả khi được nhờ: giải thích một câu rằng nút này để họ xem lần cuối.

## Trước khi mời xuất

- Người dùng đã ưng bản nháp mới nhất, và từ lúc đó video không đổi. Có đổi thì render nháp lại và mời xem.
- Mục "Mở" trống: mọi số liệu trong `claims.csv` có `source_url` và `source_locator`; mọi tư liệu xuất hiện có `rights_status=cleared`.
- Kiểm tra hết lỗi chặn (`tools.lint_edit` hoặc `tools.lint_scene`).

Rồi mời: "Video sẵn sàng. Bạn bấm biểu tượng Video của tôi ngoài màn hình, chọn video này rồi bấm xuất." Trang tự kiểm lại, xuất, lưu bản sao và ghi lại. Trang báo thiếu gì thì sửa phần đó, render nháp lại nếu video đổi.

## Sau khi người dùng xuất xong

1. **Ảnh bìa.** Từ bản nháp đã duyệt, lấy khung đứng yên, chữ đọc được ở cỡ nhỏ, nội dung trung tính: `ffmpeg -v error -ss <t> -i <bản nháp> -map 0:v:0 -frames:v 1 output/thumbnail.png`. Gửi hai, ba khung để chọn.
2. **Lời đăng** khi được nhờ: ngắn, không hứa kết quả điều trị, không tên người bệnh.
3. **Ghi** mục "Bản cuối" trong `decisions.md`.
4. **Dọn.** `python -B -m tools.clean_episode --episode <id>` liệt kê nháp cũ và file sinh lại được; nói dung lượng lấy lại, người dùng đồng ý thì thêm `--apply`.

Sửa sau khi đã xuất: sửa như bình thường, render nháp mới, mời xem và xuất lại. Bản đã xuất trước đó được giữ.
