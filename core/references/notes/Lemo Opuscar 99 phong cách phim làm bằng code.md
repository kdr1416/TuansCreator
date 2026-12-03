---
categories:
  - "[[Clippings]]"
  - "[[AI Content Production]]"
tags:
  - clippings
  - lemo-opuscar
  - opuscar
  - phong-cach-phim
  - opus-5-5
author:
  - Lemomo
url: "https://github.com/lemomo-ai/lemo-opuscar"
created: 2026-11-17
published:
topics:
  - AI Content Production
  - thư viện phong cách phim
  - skill làm phim bằng code
  - storyboard
  - phong cách riêng
tools:
  - Claude Code
  - Node.js
  - FFmpeg
  - Python
  - Codex CLI
stage:
  - Storyboarding
  - Asset Creation
  - Editing
applicability: "Cao — Cài một lần rồi dùng cho nhiều phong cách: thử 1-2 style trước (Whiteboard Explainer cho video giải thích, Swiss Motion Graphics cho intro), bật xem storyboard trước khi render, tính trước 30-60 phút và token cho mỗi phim."
type: clipping
origin: muse
content_access: partial
status: processed
---

# Lemo Opuscar 99 phong cách phim làm bằng code

## Tổng quan nhanh

Lemo Opuscar là thư viện 99 phong cách phim cho coding agent, của Lemomo. Mỗi phong cách có một phim demo làm bằng code, một trang riêng với ảnh tĩnh, mô tả hợp với loại phim nào, và file STYLE.md để agent làm theo. Gallery có bản tiếng Anh và tiếng Trung. Repo ghi rõ bản này đã được rà soát và cải thiện cùng Claude Fable 5.2, và được làm cho Claude Fable, Opus và Sonnet, nên đặt effort ở mức high. Model khác có thể không tái hiện phong cách tốt bằng.

## Nội dung chính

### Cách hoạt động

Chọn một phong cách trong gallery theo hình ảnh hoặc theo loại phim cần làm như giải thích, ra mắt, tin tức hay video nhạc. Xem phim demo của phong cách đó. Cài skill một lần rồi nói với agent bằng một câu, ví dụ làm phim phong cách Neon Tubes về trang trại cà phê của gia đình. Có thể thêm độ dài, người dẫn chuyện, ảnh hoặc nhạc của mình.

Khi làm phim, agent đọc ba file hướng dẫn: DIRECTOR.md dạy cách đạo diễn về câu chuyện, âm thanh, nhịp, camera, diễn xuất và tự kiểm; TECHNIQUE.md dạy cách dựng về render từng khung, giọng, nhạc và mix; file STYLE.md của phong cách đó mô tả hình ảnh và âm thanh của phong cách, còn câu chuyện là của người dùng. Mọi phim đều do agent viết code: trang canvas và WebGL render từng khung, nhạc gốc từ thư viện sample miễn phí, lời dẫn bằng text-to-speech. Không dùng video generation, không dùng stock footage.

### Cài đặt

Cách khuyến nghị là cài skill trong terminal: thêm marketplace `lemomo-ai/lemo-opuscar` rồi cài `lemo-opuscar@lemolab`. Lần đầu dùng, skill tải hướng dẫn, công cụ và prompt phong cách về thư mục `~/lemo-opuscar`, dùng chung cho mọi phim; mỗi phim làm trong thư mục bắt đầu. Agent khác thì copy thư mục skill trong repo vào thư mục skill của agent đó. Cách còn lại là clone repo, phim làm trong `films/<tên>/` bên trong repo.

Cập nhật bằng lệnh update của plugin rồi khởi động lại Claude Code, hoặc bật tự động cập nhật trong mục Marketplaces. Gỡ cài đặt bằng lệnh uninstall rồi xóa thư mục `~/lemo-opuscar`.

### Trước khi bắt đầu

Một phim tốn agent khoảng 30 đến 60 phút và khá nhiều token. Cần Node 20 trở lên, ffmpeg 7 trở lên và Python 3.11 trở lên hoặc uv; agent cài phần còn lại. Ubuntu 24.04 kèm ffmpeg 6.1 là quá cũ, cần dùng bản static build. Ba phong cách vẽ nhân vật bằng image generator do người dùng tự mang (Manga Panels, Text Flash Cuts, Comic History Cartoon, đánh dấu ✦ trong danh sách): cần Codex CLI đăng nhập tài khoản sinh ảnh hoặc một công cụ ảnh khác. Không có công cụ đó thì ba phong cách này không bắt đầu được; các phong cách còn lại không cần. Đầu ra mặc định 1920×1080 ở 24 khung hình mỗi giây, một số phong cách dùng 30 khung hình mỗi giây, kích thước khác thì yêu cầu riêng.

### Hỏi trước khi làm

Khi gọi skill mà chưa nói gì, skill hỏi dùng ngôn ngữ nào, rồi hỏi muốn làm gì: phim theo phong cách thư viện, làm phong cách của riêng mình, hay phim theo phong cách đã lưu. Skill hỏi trước một lần: điều gì về chủ đề mà nó không tự quyết được; người dùng có giọng, nhạc hoặc tài liệu riêng không; và có muốn xem storyboard trước không. Nên trả lời có với storyboard, vì skill sẽ dừng một lần để cho xem các shot chính theo đúng phong cách thật; nếu không, skill đi thẳng tới phim hoàn chỉnh.

### Làm phong cách của riêng mình

Người dùng có thể đổi một phong cách thư viện thành phiên bản của riêng mình theo màu thương hiệu, logo, nhân vật và tông giọng kênh, hoặc làm phong cách mới từ trang trắng mà thư viện chưa có. Quy trình gồm 5 bước: lên kế hoạch hỏi từng câu một; xem tóm tắt thay đổi trước và sau cùng chi phí; xem một khung phong cách thật vẽ bằng code, kèm bản gốc bên cạnh để so sánh khi đổi từ phong cách thư viện; xem phim demo 15 đến 30 giây với đầy đủ thay đổi, nhạc và hiệu ứng âm thanh, skill kiểm tra và sửa một lần trước khi giao; và giữ lại khi hài lòng. Phong cách đã giữ lưu ở `~/lemo-my-styles/<tên>/`, gồm prompt phong cách, phần đã đổi, phim demo và mã nguồn, để phim sau dùng lại. Khi chọn phong cách, phong cách riêng được liệt kê trước. Cập nhật thư viện và cài lại không động vào phong cách riêng. Khi phong cách gốc cập nhật sau đó, Claude nhắc một lần và hỏi có đưa bản sửa hữu ích vào bản sao không.

### 99 phong cách, 15 nhóm

Ngày 12/11/2026 repo thêm 33 phong cách mới, nâng tổng số lên 99, chia 15 nhóm theo hình ảnh: Edit & Documentary (8), Painting & Illustration (5), Sketch & Board (7), Traditional Crafts (7), Print & Printmaking (8), Graphic & Type (8), Line Diagrams (8), Cartoons (6), Games, Film & Tape, Screens & Interfaces, Light & Lines, 3D & Miniature, Instruments & Evidence, Data & Maps. Một số phong cách ví dụ: 1920s Newsreel, Watercolor Brush, Impasto Oil Painting, Whiteboard Explainer, Chalkboard, Ukiyo-e, Swiss Motion Graphics, Bauhaus Shapes, Blueprint, Isometric Infographic.

### Giấy phép

File LICENSE của repo dùng chuẩn REUSE: tài liệu bên thứ ba như font, nhạc, bản ghi âm, thư viện sample, model, texture, dữ liệu, bản đồ, footage và ảnh giữ giấy phép riêng của chúng. Văn bản giấy phép đầy đủ nằm trong thư mục LICENSES/, và file REUSE.toml ghi quy tắc cho từng file. Bản quyền 2026 thuộc Lemomo (LemoLab).

## Điểm đáng chú ý

- Về số phong cách, README ghi 99. Mình đếm trong thư mục styles/ được 100 file STYLE.md, gồm 1 file mẫu trong _template, còn lại 99 phong cách thật, khớp với README. File dữ liệu trong repo tên opuscar98_styles.json. Post của TechDaily nói 59 phong cách là số cũ: trước ngày 12/11 repo có 66 phong cách, cộng 33 phong cách mới thành 99.
- Note guide TechDaily đã lưu trước đó trong vault cũng nói về skill này, nhưng nguồn của note đó là file Google Doc hướng dẫn, còn note này lấy repo làm nguồn chính. Hai note bổ sung cho nhau: note guide nói cách cài và quy trình tổng thể, note này nói chi tiết repo, danh sách phong cách và tính năng phong cách riêng.
- Tính năng phong cách riêng là điểm khác biệt lớn nhất của repo này so với ba repo còn lại trong bộ 4. Không repo nào khác có quy trình biến phong cách thư viện thành phong cách thương hiệu của kênh.

## Phân tích và ứng dụng

*Phần này là nhận định riêng của AI, không phải nội dung trong repo.*

- Thư viện này rộng nhất trong 4 repo, phù hợp khi kênh cần nhiều phong cách khác nhau cho từng loại video. Nên thử 1 đến 2 phong cách trước, ví dụ Whiteboard Explainer cho video giải thích và Swiss Motion Graphics cho intro, rồi mới quyết dùng lâu dài.
- Chi phí là điểm cần tính trước: mỗi phim tốn 30 đến 60 phút làm việc của agent và khá nhiều token, cao hơn hẳn hai skill trong opus-video-skills vốn chỉ làm video ngắn. Với video ngắn cho Reels và Shorts, nên làm phim ngắn và dùng storyboard để tránh render lại.
- Tính năng phong cách riêng đáng thử cho kênh của Tuan: giữ màu, logo và nhân vật riêng để video nào cũng nhận ra kênh, thay vì dùng phong cách thư viện nguyên bản. Quy trình 5 bước có cổng xem khung mẫu trước khi làm phim demo, nên rủi ro thấp.
- Hạn chế thực tế: repo làm cho Claude, model khác có thể không tái hiện phong cách tốt; ba phong cách cần image generator riêng; và mỗi phong cách chỉ là một file STYLE.md hướng dẫn agent, nên chất lượng phim cuối phụ thuộc nhiều vào model và vào việc bật xem storyboard trước.
- So sánh nhanh trong bộ 4: Lemo Opuscar rộng và linh hoạt nhất; opus-video-skills sâu hơn ở hai phong cách chuyên biệt; ClaudeAnimationBase là bộ kit gốc để hiểu phương pháp; Awesome Opus 5.5 Videos là nguồn prompt và ý tưởng, không phải công cụ.

## Chú thích của mình

Tuan gửi 4 repo của TechDaily lúc 14:42, rồi nói rõ lúc 14:53 là muốn nghiên cứu bộ 4 skill này. Đây là note thứ ba trong 4 note.

## Những điều cần kiểm chứng

- Mức độ tiếp cận là `partial`: đã đọc toàn bộ phần hướng dẫn trong README (cách hoạt động, cài đặt, trước khi bắt đầu, làm phong cách riêng) và 8 nhóm phong cách đầu trong danh sách 15 nhóm; phần còn lại của README chủ yếu là thẻ hình của từng phong cách, chưa đọc hết từng thẻ. Chưa đọc DIRECTOR.md và TECHNIQUE.md, chưa xem gallery và chưa chạy thử skill.
- Chưa kiểm chứng thời gian 30 đến 60 phút và lượng token cho một phim trên thực tế.
- Chưa kiểm chứng ba phong cách cần image generator có chạy được với công cụ ảnh khác ngoài Codex CLI không.

## Nguồn

- URL gốc: https://github.com/lemomo-ai/lemo-opuscar
- Tác giả: Lemomo (lemomo-ai), bản quyền 2026 thuộc Lemomo (LemoLab), giấy phép theo chuẩn REUSE
- Gallery: https://lemomo-ai.github.io/lemo-opuscar/
- Note liên quan trong vault: "Tạo video hoạt hình bằng Claude Code và skill Lemo-Opuscar" (note về file Google Doc hướng dẫn dùng skill này)
- Repo liên quan trong bộ 4: opus-video-skills, ClaudeAnimationBase, Awesome Opus 5.5 Videos
