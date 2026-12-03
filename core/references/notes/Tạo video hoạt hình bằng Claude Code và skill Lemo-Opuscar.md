---
categories:
  - "[[Clippings]]"
  - "[[AI Content Production]]"
tags:
  - clippings
  - claude-code
  - video-hoat-hinh
  - lemo-opuscar
author:
  - TechDaily.ai
url: "https://docs.google.com/document/d/1fKjs8u9rQaeFEcdcVvAkB52VeKdlo4YkRlW4eC85em8/edit?usp=sharing"
created: 2026-11-17
published:
topics:
  - AI Content Production
  - video hoạt hình dọc 9:16
  - storyboard
  - animation bằng code
tools:
  - Claude Code
  - Lemo-Opuscar
  - FFmpeg
  - Node.js
  - Python
stage:
  - Storyboarding
  - Asset Creation
  - Editing
applicability: "Trung bình — Áp dụng ngay bước duyệt storyboard trước khi render vào workflow dựng video; dùng cấu trúc prompt mẫu cho video dọc 9:16. Kiểm chứng lại lệnh cài skill và yêu cầu hệ thống trước khi cài theo guide."
type: clipping
origin: muse
content_access: full
status: processed
---

# Tạo video hoạt hình bằng Claude Code và skill Lemo-Opuscar

## Tổng quan nhanh

Guide miễn phí của TechDaily.ai hướng dẫn làm video hoạt hình dọc 9:16 bằng Claude Code và skill Lemo-Opuscar. Điểm khác biệt so với công cụ text-to-video quen thuộc: skill này viết code animation rồi render từng frame thành video, thay vì sinh video trực tiếp từ chữ. Quy trình bắt buộc trong guide là duyệt storyboard trước, rồi mới cho render file MP4 cuối.

## Nội dung chính

### Trước khi bắt đầu

- Cần Claude Code đã cài và đăng nhập bằng gói Claude trả phí đủ điều kiện hoặc tài khoản API được hỗ trợ.
- Công cụ local theo guide: Node.js 20 trở lên, FFmpeg 7 trở lên, Python 3.11 trở lên (hoặc dùng uv).
- Máy chạy: macOS hoặc Linux. Trên Windows thì dùng WSL2 (Ubuntu) cho bộ style này.

### Cài đặt

- Cài Claude Code theo hướng dẫn chính thức tại code.claude.com/docs/en/setup, dùng lệnh cài theo từng hệ điều hành. Trên macOS/Linux/WSL dùng script cài qua curl, trên Windows PowerShell dùng lệnh cài riêng cho Claude Code. Sau đó mở terminal mới và gõ `claude` để đăng nhập.
- Cài skill bằng hai lệnh plugin của Claude Code: thêm marketplace rồi cài skill Lemo-Opuscar. Lần dùng đầu, skill tải về công cụ làm video và hướng dẫn style của nó.
- Ghi chú về chính tả: guide ghi tên marketplace là `lemomo-ai/lemo-opuscar` và trang skill là `lemomo-ai.github.io/lemo-opuscar`. Guide cũng dặn nếu cài lỗi thì kiểm tra lại chính tả ở trang skill chính thức.

### Quy trình làm

1. Mở thư mục project mới, chạy Claude Code.
2. Gọi skill bằng lệnh slash của nó, chọn một style trong thư viện.
3. Mô tả câu chuyện, chỉ định video dọc 9:16.
4. Yêu cầu xem storyboard trước. Duyệt hoặc yêu cầu sửa, rồi mới cho render MP4.
5. Bắt đầu với ý tưởng ngắn 20-30 giây cho lần đầu.

### Prompt mẫu trong guide

- Prompt đầu tiên: video dọc 25 giây, phong cách Mid-century Cartoon, giải thích cách tiền hoạt động trong ba cảnh đơn giản. Yêu cầu màu phẳng sáng, nhân vật chuyển động rõ, có người dẫn chuyện, phụ đề dễ đọc, nhạc nền gốc. Phải đưa kế hoạch cảnh và storyboard trước, sau khi duyệt mới render MP4, kiểm tra lỗi hình ảnh rồi báo vị trí file.
- Ba prompt thử tiếp theo, cùng cấu trúc 25 giây dọc 9:16, storyboard trước rồi mới render: một câu chuyện lịch sử theo phong cách phim tin tức thập niên 1920 (đen trắng, hạt phim, nhấp nháy, phụ đề kiểu thời đó); một cảnh họa sĩ vẽ tranh phong cảnh theo phong cách sơn dầu Impasto (nét cọ dày, ánh sáng ấm, chất liệu rõ); một video giải thích cách trò chơi máy tính hoạt động theo phong cách game show nhịp điệu (đồ họa game đậm, màu sáng, nhịp nhanh).

### Kiểm tra trước khi đăng

- Hai giây đầu phải thấy rõ ý chính.
- Kiểm tra giọng nói, cắt cảnh, style và phụ đề có nhất quán không.
- Sửa chữ méo, timing lệch hay cạnh bị cắt rồi mới xuất lại.
- Giữ bản MP4 9:16 cho Reels và Shorts; cần bản vuông thì yêu cầu tỉ lệ 1:1.

### Cơ chế thật và chi phí

- Skill viết code animation rồi render từng frame thành video. Hầu hết style không cần model text-to-video truyền thống, nhưng render vẫn tốn máy local và lượt dùng Claude.
- Repo skill là mã nguồn mở, nhưng tiền dùng Claude, máy tính, dịch vụ giọng nói hay công cụ ảnh bên ngoài vẫn có thể tốn phí.

### Xử lý lỗi

- Lệnh `claude` không tìm thấy: mở lại terminal, cài lại, kiểm tra PATH.
- Không cài được skill: kiểm tra chính tả ở trang skill chính thức, khởi động lại Claude Code rồi thử lại lệnh slash.
- Prompt không dùng được style: xác nhận skill đã cài và tên style khớp đúng mục trong thư viện của skill.
- Render lỗi: kiểm tra lại phiên bản Node, FFmpeg và Python. Một số style 3D cần GPU đủ mạnh.
- Guide khuyên ghi lại ngắn gọn prompt, tên style và vị trí file đã dùng.

## Điểm đáng chú ý

- Nguyên tắc cốt lõi của guide: storyboard trước, render sau. Không cho render MP4 cuối khi chưa duyệt storyboard.
- Số style: Reel gốc nhắc 66 style, repo chính thức thông báo 99 style vào ngày 12/11. Trong guide chỉ nêu tên 4 style: Mid-century Cartoon, 1920s Newsreel, Impasto Oil Painting, Rhythm Game Show.
- Guide ghi đã kiểm chứng ngày 13/11/2026 và nói rõ đây là guide giáo dục độc lập, không phải ấn phẩm chính thức của Anthropic hay LemoLab.
- Yêu cầu hệ thống trong lần đọc này cao hơn bản tóm tắt buổi sáng (Node.js 20+, FFmpeg 7+, Python 3.11+, macOS/Linux, Windows dùng WSL2). Lấy số liệu lần đọc lại lúc 13:41 làm chuẩn cho note này, xem thêm mục cần kiểm chứng.

## Phân tích và ứng dụng

*Phần này là nhận định riêng của AI, không phải nội dung trong guide.*

- Quy trình "storyboard trước, render sau" khớp với cổng duyệt story/storyboard mà dự án creator-agent của Tuan đang dùng. Đây là điểm có thể áp dụng ngay: dù dùng công cụ nào, cũng giữ một bước duyệt storyboard trước khi render tốn máy.
- Skill này là một công cụ khác, tách biệt với dự án creator-agent của Tuan (style chính là Kurzgesagt). Đừng nhầm Lemo-Opuscar với công cụ đang dùng cho dự án đó, và đừng coi 4 style trong guide là style của dự án.
- Giá trị thực tế nhất của guide không phải là số 99 style, mà là bộ prompt mẫu có cấu trúc lặp lại được: thời lượng, tỉ lệ, style, chủ đề, yêu cầu hình ảnh/âm thanh, storyboard trước, kiểm tra lỗi sau. Cấu trúc này dùng được cho cả khi đổi style hay đổi chủ đề.

## Chú thích của mình

Tuan gửi lại link guide này kèm lời nhắn gốc của post @techdailyai, để thử lưu theo quy trình Collector sau khi các thư mục và Category đã xong.

## Những điều cần kiểm chứng

- Mức độ tiếp cận là `full`: đã đọc toàn bộ tài liệu bằng trình duyệt lúc 13:41, không cần đăng nhập, không chỉnh sửa hay tải xuống gì. Tài liệu hiển thị 3 trang nội dung.
- Số liệu yêu cầu hệ thống khác với bản tóm tắt buổi sáng (buổi sáng ghi Node.js 18+, Python 3.10+, chạy macOS/Windows, Linux không ổn định). Lần đọc lại này ghi Node.js 20+, FFmpeg 7+, Python 3.11+ (hoặc uv), macOS/Linux, Windows dùng WSL2. Cần đối chiếu với trang cài đặt chính thức của Claude Code và repo skill trước khi cài theo số nào.
- Chính tả marketplace `lemomo-ai/lemo-opuscar` lấy nguyên văn từ guide; guide cũng dặn kiểm tra chính tả ở trang skill nếu cài lỗi. Chưa đối chiếu với repo thật.
- Con số 99 style chưa kiểm chứng được từ guide, vì guide chỉ nêu tên 4 style. Cần mở thư viện style của skill để đối chiếu trước khi chọn style.
- Chưa kiểm chứng guide có cập nhật sau ngày 13/11/2026 hay không.

## Nguồn

- URL gốc: https://docs.google.com/document/d/1fKjs8u9rQaeFEcdcVvAkB52VeKdlo4YkRlW4eC85em8/edit?usp=sharing
- Tác giả: TechDaily.ai (post của @techdailyai)
- Tài liệu bổ sung guide nhắc tới (chưa mở đọc trong lần này): hướng dẫn cài Claude Code tại code.claude.com/docs/en/setup, trang skill tại lemomo-ai.github.io/lemo-opuscar
- Bản nháp local buổi sáng cùng URL (workspace/notes/obsidian/2026-11-17-lam-video-hoat-hinh-bang-claude-code.md) chưa từng lên Drive, không phải bản trùng trên Drive; note này viết lại từ lần đọc đầy đủ lúc 13:41 với số liệu mới.
