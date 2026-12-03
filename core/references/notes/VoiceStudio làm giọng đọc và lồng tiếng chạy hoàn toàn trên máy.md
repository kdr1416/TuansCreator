---
categories:
  - "[[Clippings]]"
  - "[[AI Content Production]]"
tags:
  - clippings
  - voicestudio
  - giong-doc-ai
  - long-tieng
  - voice-cloning
  - tts-local
author:
  - Hoang Viet AI
url: "https://facebook.com/groups/openclawxvn/permalink/1369096325153650/"
created: 2026-11-17
published: 2026-11-11
topics:
  - AI Content Production
  - giọng đọc AI
  - lồng tiếng video
  - voice cloning
  - TTS chạy local
tools:
  - VoiceStudio
  - OmniVoice
  - CosyVoice
  - IndexTTS
  - Whisper
  - Electron
  - MCP
stage:
  - Asset Creation
applicability: "Cao — Cài bản desktop miễn phí để làm giọng đọc và lồng tiếng cho video thay cho ElevenLabs trả phí: thử voice cloning bằng một đoạn thu sạch, rồi thử lồng tiếng video; chỉ clone giọng khi có sự cho phép của chủ giọng."
type: clipping
origin: muse
content_access: partial
status: processed
---

# VoiceStudio làm giọng đọc và lồng tiếng chạy hoàn toàn trên máy

## Tổng quan nhanh

Bài đăng của Hoang Viet AI trong nhóm OpenClaw VN, ngày 11/11/2026, giới thiệu VoiceStudio: một công cụ thay thế ElevenLabs miễn phí, chạy hoàn toàn trên máy của người dùng. Repo gốc là `debpalash/VoiceStudio` của Palash Debnath. Theo README, đây là "AI voice studio" chạy trên thiết bị của mình: clone giọng, thiết kế giọng, lồng tiếng, đọc dictation, phiên âm và đọc sách nói bằng 646 ngôn ngữ.

## Nội dung chính

### Bài đăng nói gì

Bài đăng viết rằng một nhà phát triển làm một mình vừa ra mắt lựa chọn thay thế ElevenLabs miễn phí 100%, chạy hoàn toàn trên máy tính, đã có 19.400 sao trên GitHub. Công cụ cho phép sao chép giọng nói từ một đoạn clip tham chiếu sạch, lồng tiếng bất kỳ video nào sang 646 ngôn ngữ, tạo sách nói, đọc dictation và chuyển văn bản thành giọng nói, chọn giữa 14 công cụ TTS thay vì chỉ một. Bài đăng so sánh ElevenLabs có 32 ngôn ngữ với 646 ngôn ngữ của công cụ này, và nhấn mạnh không trả phí theo ký tự, không giới hạn, âm thanh không bao giờ rời khỏi máy tính.

### VoiceStudio làm được gì

Theo README, các tính năng chính gồm voice cloning (biến một đoạn thu tham chiếu sạch thành giọng nói quen thuộc), video dubbing (dịch và lồng tiếng video với lời thoại khớp thời gian với bản gốc), voice design (mô tả giọng bằng lời rồi tạo ra giọng đó), local models (chọn engine và chỉ tải model cần dùng), dictate và transcribe (widget đọc chính tả nổi và phiên âm local), narrate và batch (truyện, sách nói và hàng đợi công việc), connect và automate (API local, MCP, recipe dùng lại được và thư mục theo dõi). Engine mặc định là VoiceStudio, chạy bằng k2-fsa/OmniVoice; Model Manager có hàng chục engine khác để chọn. Danh sách tính năng và engine đầy đủ nằm trong file docs/feature-catalog.md của repo.

### Miễn phí tới đâu

Mọi tính năng trên đều miễn phí, chạy trên phần cứng của mình và không cần tài khoản. Pro và Cloud là lựa chọn thêm. VoiceStudio Pro là bản closed-source cần tài khoản, dành cho làm việc cho khách trên nhiều máy: giấy phép thương mại, một người dùng trên tối đa 3 thiết bị, gửi job sang GPU khác trong khi project vẫn ở local, tính năng mới trước. App AGPL-3.0 vẫn miễn phí, kể cả dùng thương mại theo điều khoản của giấy phép. VoiceStudio Cloud là API lồng tiếng và giọng đọc chạy trên máy chủ, chưa ra mắt, đang cho đăng ký early access.

### Chạy trên máy nào

Có bản cho macOS (Apple Silicon ổn định, dùng Metal; máy Intel bị hạn chế), Windows 10/11 x64 (CUDA, ROCm tùy chọn, CPU), Linux (AUR, Snap, DEB, AppImage, Nix; CUDA, CPU, Vulkan cho engine GGUF), Docker (GHCR, CPU, CUDA, ROCm), Android 10 trở lên bản xem trước và iOS 17 trở lên bản xem trước (cài IPA bằng sideload). Không có GPU thì app vẫn dùng được hoàn toàn trên CPU, chỉ chậm hơn. Engine GGUF có thể dùng Vulkan trên GPU AMD, Intel và NVIDIA; OmniVoice GGUF tự chọn GPU và kích thước model trên Windows và Linux.

### Bắt đầu dùng

Cài đặt xong thì mở mục Voice cloning, chọn giọng hoặc thêm một đoạn thu tham chiếu sạch, gõ văn bản và tạo giọng đọc. App hỏi trước khi tải bất kỳ model nào. Cài từ mã nguồn bằng git clone rồi chạy `bun run dev`. Dùng với coding agent bằng cách dán câu lệnh cài đặt theo file docs/install/agent.md. Repo còn có agent skill, cài bằng `npx skills add debpalash/VoiceStudio`, gồm skill voicestudio cho công việc âm thanh và skill voicestudio-maintainer cho repo.

### Giấy phép và dùng có trách nhiệm

Giấy phép AGPL-3.0 bao phủ app, kể cả dùng thương mại theo điều khoản của nó. Trọng số model, giọng và đầu ra có giấy phép riêng, Model Manager hiển thị giấy phép của từng model. README dặn chỉ clone giọng khi có sự cho phép của chủ giọng. Phần disclaimer cấm dùng để clone giọng không phép, mạo danh, lừa đảo hoặc hoạt động phi pháp, phi đạo đức, và nhà phát triển không chịu trách nhiệm với việc lạm dụng.

## Điểm đáng chú ý

- Con số sao trong bài đăng đã cũ. Bài đăng ngày 11/11 ghi 19.400 sao. Mình kiểm chứng qua GitHub API lúc 15:05 ngày 17/11, repo có 112.168 sao và 12.448 fork, cập nhật lần cuối cùng ngày hôm đó. Repo đang tăng rất nhanh.
- Con số 646 ngôn ngữ khớp với README, xuất hiện ngay dưới tiêu đề của repo. Con số 32 ngôn ngữ của ElevenLabs trong bài đăng thì mình chưa kiểm chứng độc lập.
- Con số 14 engine trong bài đăng chưa kiểm chứng được. README nói "hàng chục engine khác" trong Model Manager, thư mục docs/engines/ có 35 file, và file feature-catalog liệt kê các engine như OmniVoice, CosyVoice 3 và IndexTTS 2.5. Con số chính xác cần đếm trong file catalog.
- Trên Drive đã có một file tên gần giống, `LVH_Voice_Studio_Ban_Gui_Khach.zip`, nhưng đó là một file ZIP khác, không phải note về repo này, nên không tính là trùng lặp. Mình chưa mở file ZIP đó để xem nó là gì.
- Bài đăng có 8 bình luận, mình chưa đọc bình luận.

## Phân tích và ứng dụng

*Phần này là nhận định riêng của AI, không phải nội dung trong bài đăng hay repo.*

- Đây là công cụ giọng đọc phù hợp nhất cho workflow nội dung của Tuan tính tới lúc này: miễn phí, chạy local, không tính phí theo ký tự, làm được cả giọng đọc, lồng tiếng video và sách nói. Nó thay được ElevenLabs ở hai chỗ đã gặp trong ngày: bước đọc giọng trong quy trình làm video 2.5D bằng Blender, và công cụ giọng đọc trong skill làm Shorts 3D phong cách RicksClips.
- Với kênh của Tuan, hai tính năng đáng thử đầu tiên là voice cloning cho giọng dẫn chuyện cố định và video dubbing để làm bản tiếng Anh cho video tiếng Việt, hoặc ngược lại.
- Về giấy phép, app AGPL-3.0 miễn phí kể cả dùng thương mại theo điều khoản của nó, nên làm video cho kênh của mình thì dùng bản miễn phí là đủ. Chỉ khi làm việc cho khách trên nhiều máy hoặc muốn giấy phép thương mại riêng thì mới cần Pro. Nếu Tuan sửa hoặc phân phối lại app thì cần đọc kỹ nghĩa vụ của AGPL.
- Hạn chế thực tế: chạy trên CPU thì chậm hơn, cần tải model về máy trước khi dùng, và bản mobile mới ở dạng xem trước. Chất lượng giọng của engine local so với ElevenLabs vẫn cần nghe thử trực tiếp mới kết luận được.

## Chú thích của mình

Tuan gửi link bài đăng lúc 15:04, rồi lúc 15:06 nhắn làm xong bài này rồi tiếp tục với repo claude-3d-animated-shorts.

## Những điều cần kiểm chứng

- Mức độ tiếp cận là `partial`: đã đọc toàn bộ caption và ảnh chụp màn hình qua Facebook, đọc toàn bộ README của repo (570 dòng), kiểm chứng số sao qua GitHub API. Chưa đọc 8 bình luận của bài đăng, chưa đọc kỹ file feature-catalog và tài liệu từng engine, chưa cài và chạy thử app.
- Chưa kiểm chứng con số 14 engine và 32 ngôn ngữ của ElevenLabs trong bài đăng.
- Chưa kiểm chứng chất lượng giọng đọc tiếng Việt của các engine local.

## Nguồn

- URL gốc (bài đăng): https://facebook.com/groups/openclawxvn/permalink/1369096325153650/
- Tác giả bài đăng: Hoang Viet AI, đăng 11/11/2026 19:23 +07 trong nhóm OpenClaw VN
- Repo: https://github.com/debpalash/VoiceStudio, tác giả Palash Debnath, giấy phép AGPL-3.0
- Trang chủ: https://voicestudio.sh
