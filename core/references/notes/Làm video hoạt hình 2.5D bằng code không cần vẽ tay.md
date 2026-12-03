---
categories:
  - "[[Clippings]]"
  - "[[AI Content Production]]"
tags:
  - clippings
  - video-hoat-hinh-2-5d
  - blender
  - reels
author:
  - Nhật Ký Sinh Tồn 15 Ngày Của Lộc
url: "https://www.facebook.com/reel/41108455812086326"
created: 2026-11-17
published: 2026-11-13
topics:
  - AI Content Production
  - video hoạt hình 2.5D
  - Blender
  - shot list
  - render Eevee
tools:
  - ElevenLabs
  - Whisper
  - Blender
  - Python
  - FFmpeg
stage:
  - Scriptwriting
  - Storyboarding
  - Asset Creation
  - Editing
applicability: "Cao — Áp dụng trực tiếp quy trình 9 bước làm video hoạt hình 2.5D bằng code vào workflow dựng video: giọng đọc chia câu + mốc thời gian Whisper, shot list 2 giây/cảnh, dựng set và nhân vật bằng script Blender, render Eevee rồi ghép bằng FFmpeg. Bộ script tác giả hẹn gửi qua comment chưa có trong reel, cần tự viết script bằng AI hoặc xin từ tác giả."
type: clipping
origin: muse
content_access: partial
status: processed
---

# Làm video hoạt hình 2.5D bằng code không cần vẽ tay

## Tổng quan nhanh

Reel của tác giả "Nhật Ký Sinh Tồn 15 Ngày Của Lộc" (đăng 13/11/2026) mở toàn bộ quy trình 9 bước làm video hoạt hình 2.5D mà không vẽ tay một nét nào: giọng đọc bằng AI, căn thời gian bằng Whisper, dựng bối cảnh và nhân vật bằng code trong Blender, rồi render và ghép thành video dọc 9:16. Điểm tác giả nhấn mạnh nhất là không cần máy khủng — laptop card onboard vẫn render được.

## Nội dung chính

Quy trình 9 bước theo caption của reel:

1. **Giọng đọc (Voice):** dùng ElevenLabs v3, mỗi câu một file, thêm audio tag để giọng có cảm xúc.
2. **Mốc thời gian:** dùng Whisper để bắt đúng giây của từng chữ trong lời thoại. Tác giả dặn đọc lại và sửa những chữ Whisper nghe sai.
3. **Shot list:** mỗi ý một cảnh, khoảng 2 giây mỗi cảnh, cắt cảnh sớm hơn câu nói một chút.
4. **Dựng set:** dùng Blender + Python, nhờ AI viết script để dựng bối cảnh, không kéo thả bằng tay. Ví dụ trong video: khối hộp thành cái bàn, khối trụ thành cây đèn, ghép lại thành căn phòng.
5. **Nhân vật:** vẽ nhân vật bằng code, xuất ra ảnh PNG nền trong suốt, dán lên một tấm phẳng. Dùng vật liệu Emission để đèn không làm bẩn màu nhân vật, thêm một vệt bóng mờ dưới chân để nhân vật đứng vững trên sàn.
6. **Ánh sáng:** một đèn ấm làm đèn chính, một đèn trăng lạnh từ cửa sổ, thêm khói bụi (volume), bật viền Freestyle để có nét viền như tranh vẽ.
7. **Camera:** mỗi shot một camera riêng, đẩy vào thật chậm. Gắn camera vào sequencer (bộ sắp xếp cảnh) để tự cắt cảnh.
8. **Render:** render bằng Eevee, 8 sample. Máy yếu thì render "on twos" — tức 15 hình mỗi giây rồi nhân đôi lên 30 hình/giây.
9. **Xuất video:** dùng FFmpeg ghép hình, tiếng và phụ đề lại, xuất khổ dọc 9:16.

Tác giả cho biết laptop card onboard của mình render xong chưa tới 1 tiếng. Tác giả hẹn ở cuối reel: ai comment chữ "code" sẽ được gửi bộ script đã dùng làm video này; tập 3 sẽ làm theo câu chuyện do người xem bình luận chọn.

## Điểm đáng chú ý

- Toàn bộ phần hình ảnh được tạo bằng code (script Blender do AI viết), không vẽ tay, khác với cách làm animation truyền thống vẽ từng khung hình.
- Chuỗi công cụ đi theo đúng trình tự sản xuất: giọng đọc → mốc thời gian → shot list → dựng set → nhân vật → ánh sáng → camera → render → ghép xuất.
- Hai "cổng kiểm tra" nằm ngay trong quy trình: đọc lại và sửa lỗi Whisper nghe sai ở bước 2, và cắt cảnh sớm hơn câu nói một chút ở bước 3.
- Chi phí phần cứng thấp là điểm tác giả dùng để thuyết phục người mới: card onboard, Eevee 8 sample, render on twos.

## Phân tích và ứng dụng

*Phần này là nhận định riêng của AI, không phải nội dung trong reel.*

- Quy trình này là một ví dụ chạy được của đúng mục tiêu AI Content Production Workflow mà Tuan đang xây: AI viết code (script Blender), AI đọc giọng (ElevenLabs), AI căn thời gian (Whisper), con người giữ vai trò duyệt storyboard/shot list và kiểm tra lỗi.
- Điểm dùng được ngay nhất là thứ tự các bước và hai mốc kiểm tra (sửa lỗi Whisper, cắt cảnh sớm hơn câu nói). Đây là kỷ luật quy trình, không phụ thuộc công cụ cụ thể, nên áp dụng được cả khi đổi tool.
- So với guide TechDaily (Claude Code + skill Lemo-Opuscar) đã lưu trước đó: guide kia render animation bằng code rồi xuất MP4 thẳng, còn reel này tách riêng bước dựng set/nhân vật trong Blender và bước ghép bằng FFmpeg. Hai cách bổ sung cho nhau — guide kia mạnh ở tự động hóa bằng skill, reel này mạnh ở kiểm soát hình ảnh từng bước trong Blender.
- Hạn chế thực tế: bộ script Blender không kèm trong reel, chỉ hẹn gửi qua comment. Muốn làm theo đúng thì hoặc xin script từ tác giả, hoặc tự nhờ AI viết script dựng set/nhân vật theo mô tả trong reel rồi kiểm tra lại bằng cách render thử.

## Chú thích của mình

Tuan chỉ gửi link reel, không kèm chú thích.

## Những điều cần kiểm chứng

- Mức độ tiếp cận là `partial`: đã đọc toàn bộ caption và transcript tự động của video qua Facebook, chưa xem từng khung hình của video. Transcript tự động có chỗ nghe sai và bỏ tên công cụ (ví dụ tên ElevenLabs, Whisper, Blender bị rớt ở một số câu), nên bản tóm tắt này lấy caption làm căn cứ chính, transcript chỉ dùng để đối chiếu các bước.
- Thời gian render mâu thuẫn giữa hai nguồn trong cùng reel: caption ghi laptop card onboard render hết "chưa tới 1 tiếng", transcript ghi "mất hai tiếng". Chưa xác minh được con số nào đúng; cần hỏi tác giả hoặc tự render thử mới biết.
- Bộ script Blender tác giả hẹn gửi khi comment chữ "code" chưa được kiểm chứng — chưa đọc bình luận của reel để xem tác giả đã gửi hay chưa.
- Reel này là tập 2 trong một chuỗi (tập trước khoe thành phẩm, tập 3 sẽ làm theo câu chuyện người xem chọn). Chưa xem tập trước để đối chiếu thành phẩm với quy trình.

## Nguồn

- URL gốc (reel Tuan gửi): https://www.facebook.com/reel/41108455812086326
- Bài đăng gốc (permalink trong nhóm Học và làm YouTuber): https://facebook.com/groups/hocvalamyoutuber/permalink/2733228677140250/
- Tác giả: Nhật Ký Sinh Tồn 15 Ngày Của Lộc
- Đăng ngày 13/11/2026 lúc 19:14 (giờ Việt Nam), 48 bình luận tại thời điểm đọc (chưa đọc nội dung bình luận).
