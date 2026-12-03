---
categories:
  - "[[Clippings]]"
  - "[[AI Content Production]]"
tags:
  - clippings
  - openmontage
  - agentic-video
  - pipeline
  - remotion
  - hyperframes
  - backlot
author:
  - OpenMontageInc
url: "https://github.com/OpenMontageInc/OpenMontage"
created: 2026-11-17
published:
topics:
  - AI Content Production
  - hệ thống sản xuất video agentic
  - pipeline sản xuất video
  - Remotion
  - HyperFrames
  - Backlot
tools:
  - Claude Code
  - Cursor
  - Copilot
  - Windsurf
  - Codex
  - Remotion
  - HyperFrames
  - FFmpeg
  - Blender
  - Piper TTS
stage:
  - Research
  - Scriptwriting
  - Storyboarding
  - Asset Creation
  - Editing
applicability: "Cao — Thử với một video ngắn không cần key trả phí trước (explainer 45 giây hoặc documentary montage dùng footage thật), xem Backlot và các cổng duyệt, rồi mới quyết có dùng làm hệ thống chính không."
type: clipping
origin: muse
content_access: partial
status: processed
---

# OpenMontage hệ thống sản xuất video agentic mã nguồn mở

## Tổng quan nhanh

OpenMontage là hệ thống sản xuất video agentic mã nguồn mở đầu tiên: mô tả bằng ngôn ngữ thường, agent lo nghiên cứu, kịch bản, sinh tài sản, dựng và hoàn thiện. 81.126 sao, 10.985 fork, AGPLv3, trang chủ openmontage.video. Tự giới thiệu 12 pipeline, hơn 100 tool, hơn 60 provider, hơn 700 file skill và kiến thức.

## Nội dung chính

- **Điểm khác biệt:** làm được video thật từ footage thật (stock miễn phí + archive mở, CLIP-search, cắt thành timeline), không chỉ animate ảnh tĩnh.
- **Backlot:** board local tự điền khi pipeline chạy; storyboard là cổng duyệt thật, sinh asset tạm dừng ở contact sheet từng scene để duyệt hình trước khi render; có thư viện mọi production và nút REPLAY RUN.
- **Cài đặt:** Python 3.10+, FFmpeg, Node 22/24/26, AI coding assistant; git clone rồi make setup. Mọi API key đều tùy chọn (FAL, Kling, Pexels, Suno, ElevenLabs, Google...). Có GPU thì sinh video local miễn phí bằng Wan, Hunyuan, LTX2, CogVideo.
- **Không cần key vẫn làm được:** Piper TTS offline, footage mở từ Archive.org/NASA/Wikimedia, stock Pexels/Unsplash/Pixabay, composition bằng Remotion (React) hoặc HyperFrames (HTML/CSS/GSAP), hậu kỳ FFmpeg, phụ đề tự sinh.
- **12 pipeline, cùng flow:** research → proposal → script → scene_plan → assets → edit → compose; mỗi stage có director skill riêng; nghiên cứu web là stage đầu (15-25+ tìm kiếm).
- **Governance:** cổng duyệt bắt buộc ở proposal, script, scene plan, asset và publish; kiểm tra pre-compose chặn render khi vi phạm delivery promise; tự review sau render bằng ffprobe và kiểm tra khung hình; chấm provider 7 chiều; budget cap mặc định 10 đô, duyệt từng action trên 0,50 đô.
- **Chi phí ví dụ trong README:** phim ngắn 0,15-1,50 đô với provider ảnh/video, full setup 1-3 đô; short "THE LAST BANANA" tốn 1,33 đô.
- **Lưu ý:** README vẫn ghi lệnh clone đường dẫn cũ calesthio/OpenMontage; repo hiện tại là OpenMontageInc/OpenMontage.

## Điểm đáng chú ý

- Đây là dự án Tuan từng đưa làm tham khảo ngày 03/11 ở đường dẫn calesthio/openmontage; đường dẫn cũ giờ không truy cập được qua API, repo hiện tại là cùng dự án đã chuyển org (mô tả khớp bản đọc 03/11) nhưng chưa xác minh chính thức.
- Theo quy tắc mapping: Remotion, HyperFrames và style anime-ghibli chỉ tóm tắt vai trò trong OpenMontage, chi tiết map tới các note đã có.

## Phân tích và ứng dụng

- Hệ thống lớn nhất đã nghiên cứu trong ngày (81k sao, 700+ file); khác các skill nhỏ ở chỗ đây là hệ điều hành sản xuất: pipeline + tool registry + chấm điểm provider + governance + ngân sách.
- Ba điểm khớp thói quen Tuan: Backlot dùng storyboard làm cổng duyệt thật; bắt đầu từ video yêu thích; tự review sau render.
- Hạn chế: repo nặng 163MB, cần cả Python và Node, nhiều key cần quản lý, AGPLv3; ví dụ video dùng model trả phí (Veo, Kling).
- Cách thử: cài rồi làm một video ngắn không cần key trả phí (explainer 45 giây hoặc documentary montage footage thật), xem Backlot và cổng duyệt, rồi mới quyết.

## Chú thích của mình

Tuan gửi link repo lúc 15:12. Trước đó ngày 03/11 Tuan đã đưa repo này (khi đó ở đường dẫn calesthio/openmontage) làm tham khảo cho dự án video, nhưng lúc đó chỉ đọc README và chưa đánh giá sâu, chưa khuyến nghị áp dụng.

## Những điều cần kiểm chứng

- Partial: đọc hết README 776 dòng, kiểm chứng sao qua API; chưa đọc AGENT_GUIDE, pipeline_defs, skills chi tiết; chưa cài/chạy thử.
- Chưa xác minh chính thức mối liên hệ giữa calesthio/openmontage và OpenMontageInc/OpenMontage.
- Chưa kiểm chứng chi phí ví dụ và Backlot chạy được trên máy Tuan không.

## Nguồn

- URL gốc: https://github.com/OpenMontageInc/OpenMontage
- Tác giả: OpenMontageInc, giấy phép AGPLv3, trang chủ https://openmontage.video
- Đường dẫn cũ Tuan từng tham chiếu ngày 03/11/2026: https://github.com/calesthio/openmontage (hiện không truy cập được)
- Note liên quan trong vault: "Tạo video hoạt hình bằng Claude Code và skill Lemo-Opuscar", "Lemo Opuscar 99 phong cách phim làm bằng code", "Cinecode làm phim bằng code từ kịch bản tới MP4", "Opus Video Skills làm video hoạt hình và kinetic typography", "Claude Animation Base làm phim hoạt hình vẽ tay bằng code"
