---
categories:
  - "[[Clippings]]"
  - "[[AI Content Production]]"
tags:
  - clippings
  - ai-edit-video
  - hyperframes
  - remotion
author:
  - Huy Hiếu Lee
url: "https://drive.google.com/file/d/1uI7lzr1epKHVmO7Dn-VdERvJxyRmomaS/view?usp=drivesdk"
created: 2026-11-17
published:
topics:
  - AI Content Production
  - AI edit video
  - dựng video bằng code
  - HyperFrames
  - Remotion
tools:
  - ChatGPT
  - Codex
  - Claude Code
  - HyperFrames
  - Remotion
  - Whisper
  - FFmpeg
stage:
  - Scriptwriting
  - Asset Creation
  - Editing
applicability: "Cao — Quy trình 7 bước và công thức prompt áp dụng ngay vào workflow dựng video; cấp độ 3 (Claude Code + HyperFrames/Remotion) trùng với hướng Tuan đang làm."
type: clipping
origin: muse
content_access: full
status: processed
---

# Sách AI Edit Video của Huy Hiếu Lee

## Tổng quan nhanh

Cẩm nang miễn phí 33 trang của Huy Hiếu Lee: dựng video đẹp như editor chuyên nghiệp chỉ bằng vài câu lệnh. Đối tượng là người kinh doanh online muốn làm video ngắn mỗi ngày mà không mất hàng giờ edit. Công cụ chính: ChatGPT, Codex, Claude, HyperFrames, Remotion.

## Nội dung chính

- **Ba cấp độ dùng AI trong dựng video:** cấp 1, AI làm trợ lý ý tưởng (kịch bản, hook, tiêu đề, caption, tiết kiệm khoảng 30% thời gian); cấp 2, AI làm từng khâu kỹ thuật (phụ đề tự động, cắt khoảng lặng, xóa phông, khử ồn); cấp 3, AI tự dựng trọn vẹn theo phong cách của bạn, chỉ cần đưa video thô và ra một câu lệnh, agent tự nghe, cắt, viết hook, chèn phụ đề, thêm đồ họa, chuẩn hoá âm thanh và xuất MP4.
- **Chia việc theo công cụ:** ChatGPT lo ý tưởng, kịch bản và hook; Codex viết công cụ xử lý hàng loạt (cắt, nén, ghép), tư duy "một lần làm công cụ, dùng mãi mãi"; Claude Code dựng trọn video theo phong cách và đóng gói thành skill; kiểm tra chéo thì dùng công cụ còn lại để có góc nhìn khác.
- **Công thức prompt:** "Vai trò – Bối cảnh – Nhiệm vụ – Định dạng". ChatGPT còn dùng để "giải mã" video viral.
- **Quy trình 7 bước:** lên ý tưởng và kịch bản (ChatGPT) → quay video thô → chuyển giọng nói thành chữ (Whisper) → cắt thô (FFmpeg) → thêm chữ và đồ họa (HyperFrames hoặc Remotion) → hoàn thiện âm thanh và xuất file → kiểm tra và đăng (Claude hoặc ChatGPT hỗ trợ).
- **Bí quyết đẹp như editor chuyên nghiệp:** 3 giây đầu quyết định tất cả; phụ đề vì 80% người xem lướt video khi tắt tiếng; nhịp dựng xen kẽ người nói và đồ họa; màu sắc và font chữ ít mà chất; âm thanh sạch và đều; đa dạng phong cách nhưng nhất quán thương hiệu.
- **5 sai lầm thường gặp:** ra lệnh quá chung chung; kỳ vọng AI cứu được video quay kém; không kiểm tra lại kết quả; lạm dụng hiệu ứng; không lưu lại quy trình.
- **Chương cuối:** từ "biết dùng AI" đến "có hệ thống dựng video của riêng mình", giới thiệu app AI Edit Video và khóa học của tác giả.

## Điểm đáng chú ý

- Phần HyperFrames và Remotion trong sách trùng với các note đã có trong vault, nên note này chỉ tóm tắt vai trò của hai công cụ trong quy trình của sách, chi tiết map tới note "OpenMontage hệ thống sản xuất video agentic mã nguồn mở" và báo cáo "Đoàn phim của Opus 5.5 so sánh với OpenMontage".
- Trên Drive đang có hai bản copy của cùng file PDF này: bản Tuan gửi (tải lên 17/11) và một bản tải lên ngày 10/11. Note này trỏ tới bản Tuan gửi.

## Phân tích và ứng dụng

- Cấp độ 3 trong sách chính là hướng Tuan đang làm: Claude Code làm tổng đạo diễn, HyperFrames/Remotion làm máy dựng. Quy trình 7 bước của sách khớp với pipeline research → script → assets → edit → compose trong các note trước, chỉ khác ở chỗ sách thêm bước quay video thô và bước kiểm tra trước khi đăng.
- Giá trị lớn nhất của sách là khung tư duy cho người không chuyên: ba cấp độ, chia việc theo công cụ, công thức prompt và danh sách sai lầm. Độ sâu kỹ thuật thấp, không có gì mới về công cụ so với các note đã có.
- Công thức prompt "Vai trò – Bối cảnh – Nhiệm vụ – Định dạng" và quy tắc "mô tả cụ thể màu, font, vị trí, thời lượng, phong cách, hoặc đưa video mẫu" áp dụng ngay khi ra lệnh cho agent dựng video.

## Chú thích của mình

Tuan gửi link Drive lúc 15:46, không kèm chú thích.

## Những điều cần kiểm chứng

- Phụ lục A (bộ câu lệnh mẫu) và phụ lục B (checklist trước khi đăng) bị lỗi bookmark trong PDF nên không đọc được nội dung.
- Các con số trong sách là khẳng định của tác giả, chưa kiểm chứng độc lập: tiết kiệm khoảng 30% thời gian ở cấp 1, 80% người xem lướt video khi tắt tiếng, ánh sáng quyết định 50% độ "sang" của video.
- App AI Edit Video và khóa học ở chương 12 chưa kiểm chứng.

## Nguồn

- URL gốc (bản Tuan gửi): https://drive.google.com/file/d/1uI7lzr1epKHVmO7Dn-VdERvJxyRmomaS/view?usp=drivesdk
- Tác giả: Huy Hiếu Lee, Facebook https://www.facebook.com/huyhieulee9, trang quà tặng https://www.dungvideo.com/quatang/
- File PDF sửa lần cuối 09/11/2026; bản copy còn lại trên Drive: 1DeSSgt97BgXMjOWEFdW9P5cXhHLdP5Jh (tải lên 10/11/2026)
- Note liên quan trong vault: "OpenMontage hệ thống sản xuất video agentic mã nguồn mở", "Đoàn phim của Opus 5.5 so sánh với OpenMontage"
