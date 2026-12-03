---
categories:
  - "[[Clippings]]"
  - "[[AI Content Production]]"
tags:
  - clippings
  - skill
  - opus-video-skills
  - painted-animation
  - kinetic-reel
  - opus-5-5
author:
  - tuzhechen2005
url: "https://github.com/tuzhechen2005/opus-video-skills"
created: 2026-11-17
published:
topics:
  - AI Content Production
  - skill làm video bằng code
  - phim hoạt hình vẽ tay
  - kinetic typography
  - Opus 5.5
tools:
  - Claude Code
  - Opus 5.5
  - Node.js
  - Chrome
  - FFmpeg
  - Python
  - p5.js
  - three.js
stage:
  - Storyboarding
  - Asset Creation
applicability: "Cao — Cài hai skill dưới dạng plugin rồi dùng ngay cho video hoạt hình vẽ tay và reel kinetic typography: thử painted-animation trước cho video giải thích có nhân vật, kinetic-reel cho portfolio và intro."
type: clipping
origin: muse
content_access: partial
status: processed
---

# Opus Video Skills làm video hoạt hình và kinetic typography

## Tổng quan nhanh

Repo `opus-video-skills` của tuzhechen2005 gồm hai skill Claude Code làm video bằng Opus 5.5, mỗi skill một phong cách hình ảnh. Mọi hình ảnh và nhạc đều sinh bằng code, không dùng model sinh ảnh, video hay nhạc. Mỗi khung hình là một hàm thuần túy của thời gian, render bằng headless Chrome rồi mã hóa bằng ffmpeg.

## Nội dung chính

### Hai skill trong repo

Skill painted-animation làm phim hoạt hình vẽ tay màu nước và mực. Engine vẽ mọi shot bằng p5.js và thư viện màu nước p5.brush. Nhân vật diễn xuất qua thư viện biểu cảm và nguyên tắc chuyển động. Video nhạc cắt theo nhịp đo được, lyric video có phụ đề karaoke từng từ. Ví dụ trong repo là lyric video 31 giây cho bài 陶喆《小镇姑娘》.

Skill kinetic-reel làm reel kinetic typography. Engine kết hợp canvas chữ 2D với các lớp three.js như địa hình hạt, đá cẩm thạch lỏng, nút chrome và đám mây hạt tụ thành hình, cộng một bước hậu kỳ WebGL. Các shot nối nhau bằng chuyển cảnh liên tục theo hình dạng, và nhạc tổng hợp từ cùng timeline với hình ảnh. Ví dụ trong repo là "Work Reel '26", reel portfolio dài 84 giây.

### Yêu cầu

Cần Claude Code với Opus 5.5, Node.js, Google Chrome và ffmpeg. Riêng painted-animation cần thêm Python 3 với numpy để đo tempo.

### Cài đặt

Cách khuyến nghị là cài dưới dạng plugin trong Claude Code: thêm marketplace `tuzhechen2005/opus-video-skills` rồi cài từng skill, có thể cài một hoặc cả hai. Lệnh `/plugin update` lấy bản mới. Cách còn lại là clone repo rồi symlink skill muốn dùng vào thư mục skill cá nhân, cập nhật bằng `git pull`.

Repo này trước đây chỉ là skill painted-animation đơn lẻ, clone thẳng vào `~/.claude/skills/painted-animation`. Cách đó không còn dùng được vì skill giờ nằm ở `skills/painted-animation/`. README dặn xóa clone cũ rồi cài lại theo hai cách trên.

### Cách dùng

Mô tả video trong Claude Code, skill phù hợp tự được chọn hoặc gọi tên trực tiếp. Ví dụ trong README là làm video 15 giây về Clawd đuổi bắt bướm, hoặc reel kinetic-type 60 giây về ba dự án trong CV. Mỗi skill dựng project, trình storyboard, dựng và rà từng shot, rồi ghi MP4 hoàn chỉnh vào thư mục `out/` của project.

### Quy ước chung của hai skill

Hai skill chia sẻ một quy ước: khung hình là hàm thuần của thời gian, `render.mjs` tạo contact sheet và render khung song song, mọi shot đều được rà từ ảnh đã render trước khi mã hóa cuối. Muốn thêm phong cách mới thì tạo thư mục mới dưới `skills/` gồm `SKILL.md`, một template chạy được và ít nhất một ví dụ đã làm, cộng một mục trong file marketplace.

### Nguồn gốc và giấy phép

Engine và hướng dẫn của painted-animation phỏng theo ClaudeAnimationBase của John Heibel (giấy phép MIT), theo phương pháp trong PDoomVideo của tác giả này. Renderer của kinetic-reel cũng lấy từ cùng bộ kit. Repo dùng p5.js, p5.brush, three.js, Puppeteer và ffmpeg. Skill và ví dụ được làm bằng Opus 5.5 trong Claude Code. Giấy phép MIT, bản quyền 2026 thuộc tuzhechen2005, một phần template thuộc John Heibel.

## Điểm đáng chú ý

- Điểm khác biệt lớn nhất của repo này so với công cụ text-to-video là mọi thứ đều sinh bằng code và có thể rà từng shot bằng contact sheet trước khi mã hóa. Quy trình này khớp với cổng storyboard và cổng rà shot trong workflow của Tuan.
- Painted-animation là lớp áp dụng trực tiếp của ClaudeAnimationBase, tức repo thứ hai trong bộ 4 repo này. Đọc note về ClaudeAnimationBase sẽ thấy rõ quy tắc vẽ tay và workflow mà skill này dựa vào.
- Repo chỉ có hai phong cách, nhưng mỗi phong cách đi sâu: painted-animation có cả nhạc theo nhịp và karaoke từng từ, kinetic-reel có cả nhạc tổng hợp khóa theo nhịp hình.

## Phân tích và ứng dụng

*Phần này là nhận định riêng của AI, không phải nội dung trong repo.*

- Hai skill này dùng được ngay cho workflow nội dung của Tuan. Painted-animation phù hợp nhất cho video giải thích hoặc cảm xúc có nhân vật, nhất là lyric video và video nhạc. Kinetic-reel phù hợp cho portfolio, showreel và intro kênh.
- So với Lemo Opuscar trong cùng bộ 4 repo, repo này hẹp nhưng sâu: chỉ hai phong cách, đổi lại mỗi phong cách có engine riêng, ví dụ thật và quy trình rà shot rõ ràng. Lemo Opuscar rộng hơn nhiều với 99 phong cách, nhưng mỗi phong cách chỉ là một file STYLE.md hướng dẫn agent.
- Hạn chế thực tế: cần Opus 5.5, tức gói Claude trả phí hoặc API credits; render bằng headless Chrome tốn máy, nhất là phần màu nước. Chưa kiểm chứng thời gian render thực tế cho một video dài 60 giây.
- Cách thử an toàn nhất là cài painted-animation dưới dạng plugin, làm một video ngắn 15 giây theo ví dụ trong README, xem storyboard và contact sheet rồi mới quyết dùng lâu dài.

## Chú thích của mình

Tuan gửi 4 repo của TechDaily lúc 14:42, rồi nói rõ lúc 14:53 là muốn nghiên cứu bộ 4 skill này. Đây là note thứ nhất trong 4 note.

## Những điều cần kiểm chứng

- Mức độ tiếp cận là `partial`: đã đọc toàn bộ README (93 dòng) và file marketplace, đọc phần đầu file SKILL.md của painted-animation, chưa đọc toàn bộ hai file SKILL.md và chưa chạy thử skill nào.
- Chưa kiểm chứng thời gian render và chi phí token cho một video 60 giây.
- Chưa kiểm chứng hai skill có chạy tốt với model khác ngoài Opus 5.5 không, vì README chỉ nhắc Opus 5.5.

## Nguồn

- URL gốc: https://github.com/tuzhechen2005/opus-video-skills
- Tác giả: tuzhechen2005, giấy phép MIT
- Repo liên quan trong bộ 4: ClaudeAnimationBase (bộ kit gốc mà painted-animation dựa vào), Lemo Opuscar (thư viện 99 phong cách)
- Note guide TechDaily đã lưu trước đó cũng nhắc tới skill Lemo-Opuscar, không phải repo này
