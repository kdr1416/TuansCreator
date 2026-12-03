---
categories:
  - "[[Clippings]]"
  - "[[AI Content Production]]"
tags:
  - clippings
  - video-use
  - video-editing
  - browser-use
author:
  - browser-use
url: "https://github.com/browser-use/video-use"
created: 2026-11-17
published:
topics:
  - AI Content Production
  - dựng video bằng hội thoại
  - video editing
  - coding agent
tools:
  - Claude Code
  - Codex
  - ElevenLabs
  - FFmpeg
  - HyperFrames
  - Remotion
  - Manim
stage:
  - Asset Creation
  - Editing
applicability: "Cao — 12 hard rule áp dụng ngay cho mọi lần dựng, kể cả không cài skill; skill dùng được khi có footage thật cần cắt và dựng."
type: clipping
origin: muse
content_access: partial
status: processed
---

# Video-use dựng video bằng hội thoại với coding agent

## Tổng quan nhanh

Video-use của team browser-use: một Agent Skill kèm bộ tool Python, cho phép dựng video bằng cách chat với Claude Code. Bỏ footage thô vào một thư mục, nói muốn gì, nhận lại `final.mp4`. 31.163 sao, 3.609 fork, MIT, viết bằng Python, trang chủ video-use.com.

## Nội dung chính

- **Ý tưởng lõi:** LLM không xem video mà đọc video. Lớp 1 là transcript từ ElevenLabs Scribe, có timestamp từng từ và phân biệt người nói, nén toàn bộ các take thành một file text khoảng 12KB. Lớp 2 là ảnh filmstrip + waveform, chỉ gọi khi cần quyết định. Tác giả so sánh: dump frame tốn 45 triệu token nhiễu, còn cách này chỉ cần 12KB text và vài ảnh PNG.
- **Pipeline:** Transcribe → Pack → LLM suy luận → EDL (danh sách cắt) → Render → Tự đánh giá. Tự đánh giá chạy trên output đã render, không phải trên source, sai thì sửa và render lại tối đa 3 lần.
- **Làm được:** cắt từ thừa và khoảng lặng, tự color grade, fade âm thanh 30ms ở mọi điểm cắt, đốt phụ đề, sinh overlay bằng HyperFrames, Remotion, Manim hoặc PIL chạy song song, ghi nhớ phiên làm việc trong `project.md` để tuần sau mở lại tiếp tục được.
- **Quy trình làm việc:** inventory bằng ffprobe và phiên âm hàng loạt → quét một lượt để ghi lỗi nói vấp → trò chuyện hỏi theo chất liệu, không dùng checklist cố định → đề xuất chiến lược 4-8 câu, chờ duyệt → thực thi → preview → tự đánh giá → lặp và lưu.
- **12 hard rule (đúng kỹ thuật, không được vi phạm):** phụ đề đốt CUỐI CÙNG trong chuỗi filter; extract từng đoạn rồi concat lossless thay vì filtergraph một lần; fade 30ms ở mọi biên đoạn; overlay dùng PTS-shift; SRT theo timeline output; không cắt giữa một từ; pad mỗi điểm cắt 30-200ms; chỉ dùng ASR verbatim từng từ; cache transcript; animation chạy song song; duyệt chiến lược trước khi cắt; mọi output nằm trong `<videos_dir>/edit/`.
- **Cài đặt:** clone rồi symlink vào `~/.claude/skills/video-use` (hoặc Codex), `uv sync`, cài ffmpeg, thêm key ElevenLabs. Key này bắt buộc vì transcript là đầu vào chính. Repo kèm sẵn sub-skill manim-video.

## Điểm đáng chú ý

- Khác OpenMontage: OpenMontage sinh video từ prompt và footage; video-use dựng footage có sẵn bằng hội thoại, cho talking head, montage, tutorial, phỏng vấn. Hai công cụ bổ sung nhau chứ không thay thế nhau.
- Dùng đúng stack của Tuan: HyperFrames, Remotion, FFmpeg. Skill còn dặn chọn engine theo từng slot animation, không mặc định Remotion chỉ vì quen.
- Bản cloud đang sắp ra, chờ đăng ký tại video-use.com.

## Phân tích và ứng dụng

- Phần giá trị nhất là 12 hard rule, áp dụng ngay cho mọi lần dựng kể cả không cài skill: phụ đề đốt cuối, fade 30ms, không cắt giữa từ, pad 30-200ms.
- Ý tưởng "đọc transcript thay vì xem frame" là mẫu đáng học cho agent xử lý video: rẻ token, cắt chính xác tới biên từ, và tự đánh giá được trên output.
- Hạn chế: cần key ElevenLabs trả phí để phiên âm; chất lượng phụ thuộc transcript, độ chính xác của Scribe với tiếng Việt chưa kiểm chứng; không làm phim hoạt hình sinh từ đầu như các skill khác trong vault.

## Chú thích của mình

Tuan hỏi "này là skill hay gì vậy" lúc 16:22, sau khi nghe giải thích thì bảo phân tích ngắn lúc 16:28.

## Những điều cần kiểm chứng

- Partial: đọc hết README và 220/342 dòng SKILL.md (phần chính: nguyên tắc, hard rule, quy trình, cut craft, grade, phụ đề, animation); chưa đọc hết phần cuối SKILL.md, chưa cài và chạy thử.
- Chưa kiểm chứng độ chính xác của ElevenLabs Scribe với tiếng Việt và chi phí phiên âm thực tế.

## Nguồn

- URL gốc: https://github.com/browser-use/video-use
- Tác giả: browser-use, giấy phép MIT, trang chủ https://video-use.com
- Note liên quan trong vault: "OpenMontage hệ thống sản xuất video agentic mã nguồn mở", "Đoàn phim của Opus 5.5 so sánh với OpenMontage"
