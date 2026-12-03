---
categories:
  - "[[Clippings]]"
  - "[[AI Content Production]]"
tags:
  - clippings
  - claude-animation-base
  - p5js
  - phim-hoat-hinh-ve-tay
  - opus-5-5
author:
  - JohnHeibel
url: "https://github.com/JohnHeibel/ClaudeAnimationBase"
created: 2026-11-17
published:
topics:
  - AI Content Production
  - bộ công cụ làm phim hoạt hình bằng code
  - p5.js
  - storyboard
  - nhân vật Clawd
tools:
  - Claude Code
  - Opus 5.5
  - p5.js
  - p5.brush
  - Node.js
  - Chrome
  - FFmpeg
stage:
  - Storyboarding
  - Asset Creation
applicability: "Cao — Dùng làm bộ kit gốc khi muốn tự làm nhân vật hoặc hiểu sâu phương pháp trước khi dùng skill đóng gói: đọc ANIMATION_GUIDE.md trước, thử video demo 11 giây, rồi mới làm video của mình."
type: clipping
origin: muse
content_access: partial
status: processed
---

# Claude Animation Base làm phim hoạt hình vẽ tay bằng code

## Tổng quan nhanh

ClaudeAnimationBase là bộ kit nhỏ của John Heibel gồm code, hướng dẫn và tài sản để làm phim hoạt hình nhân vật bằng p5.js và p5.brush với Opus 5.5. Bộ kit dựa trên code từ MV "I'm Upping My P(doom)" trong repo PDoomVideo, cộng phân tích model làm tốt và chưa tốt ở đâu. Mọi video thử nghiệm đều làm bằng Opus 5.5 ở mức reasoning xhigh trong Claude Code.

## Nội dung chính

### Nhân vật và tài sản

Nhân vật chính là Clawd, có 31 cảm xúc và 5 góc nhìn, kèm mắt, miệng, mũ, emote và điệu nhảy. Repo có model sheet cảm xúc và model sheet góc nhìn, chuyển động và mũ để model tham chiếu. Tác giả khuyên thử nhiều cách ra lệnh: bắt model đưa storyboard trước khi viết code, ra lệnh chung chung hoặc rất cụ thể, nhờ subagent, đổi nhân vật, thêm cảm xúc hoặc trang phục mới, đưa ảnh tham chiếu của mình. Theo tác giả, mức reasoning càng cao thì model càng làm cảnh chi tiết và cầu kỳ hơn.

### Ba mục tiêu và bảy quy tắc

File ANIMATION_GUIDE.md đặt ba mục tiêu cho mọi quy tắc: vẽ tay, sống động, và là một tác phẩm liền mạch. Bảy quy tắc cụ thể như sau.

Thứ nhất, chất liệu phải chắc: vẽ mọi thứ bằng p5.brush qua hàm paint và inkLine, nhân vật dùng màu wash phẳng cộng viền mực, nền dùng mảng màu nước mềm. Đường nét sôi lên 12 lần mỗi giây nên hình vẽ rung nhẹ như vẽ tay. Mọi thứ là 2D phẳng, không chiếu 3D, không xoay phối cảnh. Ánh sáng là ngoại lệ duy nhất, dùng hàm glow. Bảng màu dịu, không dùng đen và trắng thuần.

Thứ hai, không có chữ. Model hay lạm dụng chữ, nên quy tắc cấm caption, tiêu đề, nhãn trên đồ vật, biển hiệu, bong bóng thoại có chữ và chữ trên màn hình. Phản ứng của Clawd vẽ bằng ký hiệu như dấu chấm than, dấu hỏi, zzz, giọt mồ hôi, trái tim, bóng đèn và đám mây mưa. Nếu thật sự cần một từ thì vẽ chữ vào cảnh, tối đa một hoặc hai từ và chỉ dùng một lần.

Thứ ba, cảnh nào cũng phải có chuyện xảy ra. Mỗi shot cần một sự kiện: Clawd muốn thứ gì đó, tìm thấy, thử, thất bại, phản ứng hoặc đạt được. Một hành động chính mỗi lúc, dàn dựng sao cho đọc được ngay. Nguyên nhân đi trước, phản ứng theo sau, và thứ gì đã đặt ra thì phải có kết quả trên màn hình.

Thứ tư, căn thời gian theo người xem. Đây là quy tắc model sai nhiều nhất. Với mỗi khoảnh khắc, cần hỏi người xem phải hiểu gì và mất bao lâu để hiểu, rồi căn thời gian theo đó. Mỗi shot liệt kê các read theo thứ tự, mỗi read cần thời gian để mắt tìm thấy, hiểu rồi ghi nhận trước khi read tiếp theo bắt đầu. Hành động có thể nhanh nếu đã báo trước, nhưng ý nghĩa cần thời gian giữ lại. Dẫn mắt người xem tới chỗ quan trọng trước khi read đó diễn ra, và để độ dài shot theo số read cần có.

Thứ năm, mọi thứ đều sống động. Không gì đứng yên: mỗi cảm xúc có chuyển động nghỉ riêng, camera trôi hoặc đẩy vào, cỏ đung đưa, sao nhấp nháy và đường nét sôi lên. Khuôn mặt diễn qua chuyển đổi cảm xúc, không đổi mắt và miệng trực tiếp giữa hai khung hình. Mọi chuyển động theo nhịp bpm chung của project. Clawd phải đủ lớn trong khung hình.

Thứ sáu, chỗ nối nào cũng có chuyển cảnh: vào shot đầu, giữa các shot, và ra khỏi shot cuối. Không bắt đầu bằng khung hình cứng và không dừng đột ngột. Có nhiều lựa chọn như brush wipe, iris, whip pan kèm smear, match cut, cut on action, camera move kéo dài sang shot sau, fade hoặc push từ giấy hoặc đen. Cắt thẳng chỉ dùng khi cắt đúng lúc hành động hoặc smash cut có chủ ý.

Thứ bảy, làm một tác phẩm liền mạch: storyboard bằng văn bản trước khi viết code cảnh nào, một thế giới với bảng màu và bối cảnh xuyên suốt, một mạch truyện với đầu, giữa và cuối, cảm xúc của Clawd lên kế hoạch cho toàn video, kết vần với mở đầu, và liên kết các cảnh với nhau.

### Nguyên tắc hoạt hình cổ điển

Guide nhắc lại các nguyên tắc hoạt hình cổ điển áp dụng cho code: báo trước, squash and stretch, slow in slow out, trọng lượng, chuyển động theo cung, hành động chồng nhau và follow-through, tránh twinning, phóng đại, key pose rõ, thể hiện suy nghĩ, và hành động phụ. Vấn đề các nguyên tắc này sửa là chuyển động viết bằng code thường máy móc, vì code di chuyển mọi bộ phận cùng lúc, trên cùng một đường cong và cùng một lượng.

### Quy trình làm việc

Quy trình gồm storyboard trước, viết file STORYBOARD.md với logline, thế giới, motif, cung cảm xúc của Clawd và từng shot kèm reads, rồi mới viết code cảnh, render contact sheet để rà, và mã hóa thành video. README dặn đọc ANIMATION_GUIDE.md trước rồi mới nhờ model làm video 15 giây, ví dụ Clawd đuổi bắt bướm.

### Chạy thử

Cần Node.js, Google Chrome và ffmpeg. Cài bằng npm install rồi chạy lệnh render cho video demo 11 giây. Mở studio.html trong Chrome để xem thử, có thể xem model sheet cảm xúc và góc nhìn qua tham số loop. Nếu Chrome không ở vị trí chuẩn thì truyền đường dẫn hoặc đặt biến CHROME_PATH. Trên Linux, render.mjs chạy Chrome với cờ no-sandbox và tìm Chromium đã cài qua Playwright. Không có GPU thì thêm cờ soft-gl để render WebGL bằng phần mềm. Trên máy headless có GPU NVIDIA thì thêm cờ gpu-angle. Có script gpu_probe.mjs để xem mỗi bộ cờ dùng renderer nào.

### Lưu ý hiệu năng

Không có GPU chuyên dụng, phần fill màu nước của p5.brush render khá chậm, tính bằng giây cho mỗi khung hình. Máy đồ họa tích hợp thì tác giả khuyên nhờ model tránh dùng fill màu nước và thay bằng cách khác phù hợp. Tác giả vẫn thích vẻ ngoài của màu nước, nên đây là đánh đổi giữa vẻ đẹp và tốc độ.

## Điểm đáng chú ý

- Giá trị lớn nhất của repo này không phải code mẫu mà là ANIMATION_GUIDE.md: quy tắc, nguyên tắc và workflow rà lỗi viết cho model làm theo. Dùng được cả khi không dùng nhân vật Clawd.
- Quy tắc về timing và reads là phần model sai nhiều nhất theo tác giả, và cũng là phần hữu ích nhất cho workflow của Tuan, vì nó biến cảm giác "xem không hiểu" thành danh sách cụ thể cần căn thời gian cho từng ý.
- Repo nói rõ không thiết kế nào là cuối cùng: Clawd, cảm xúc, đạo cụ và helper chỉ là điểm bắt đầu. Đổi nhân vật hay thêm cảm xúc mới đều được, miễn vẽ bằng cùng công cụ và quy tắc để giữ sự thống nhất.

## Phân tích và ứng dụng

*Phần này là nhận định riêng của AI, không phải nội dung trong repo.*

- Repo này là bộ kit gốc mà skill painted-animation trong opus-video-skills dựa vào. Nếu Tuan chỉ muốn làm video nhanh thì dùng skill đóng gói trong opus-video-skills tiện hơn. Nếu Tuan muốn tự làm nhân vật riêng, hiểu sâu phương pháp, hoặc dạy lại cho người khác thì đọc bộ kit này trước.
- Bảy quy tắc trong guide dùng được ngay cả ngoài repo này: storyboard trước khi viết code, mỗi shot một sự kiện, căn thời gian theo reads của người xem, và rà bằng contact sheet. Bốn quy tắc đó áp dụng được cho cả video làm bằng Lemo Opuscar hay Blender.
- Hạn chế thực tế: cần tự setup và tự viết prompt, không có skill tự động chọn như opus-video-skills; render màu nước chậm trên máy không có GPU, nên video dài cần tính trước thời gian render hoặc nhờ model tránh fill màu nước.
- Cách thử an toàn nhất là clone repo, chạy video demo 11 giây có sẵn để kiểm tra máy mình render được không, rồi mới nhờ model làm video 15 giây theo ví dụ trong README.

## Chú thích của mình

Tuan gửi 4 repo của TechDaily lúc 14:42, rồi nói rõ lúc 14:53 là muốn nghiên cứu bộ 4 skill này. Đây là note thứ hai trong 4 note.

## Những điều cần kiểm chứng

- Mức độ tiếp cận là `partial`: đã đọc toàn bộ README (41 dòng) và 130 dòng đầu của ANIMATION_GUIDE.md (ba mục tiêu, bảy quy tắc, nguyên tắc hoạt hình và phần đầu workflow), chưa đọc hết 461 dòng của guide và chưa chạy thử repo.
- Chưa kiểm chứng tốc độ render thực tế trên máy không có GPU.
- Chưa kiểm chứng guide có cập nhật sau bản hiện tại không.

## Nguồn

- URL gốc: https://github.com/JohnHeibel/ClaudeAnimationBase
- Tác giả: JohnHeibel, giấy phép MIT
- Repo gốc của phương pháp: PDoomVideo (MV "I'm Upping My P(doom)")
- Repo liên quan trong bộ 4: opus-video-skills (skill painted-animation dựa trên bộ kit này)
