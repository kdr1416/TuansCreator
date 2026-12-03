---
categories:
  - "[[Clippings]]"
  - "[[AI Content Production]]"
tags:
  - clippings
  - awesome-opus-videos
  - prompt
  - opus-5-5
  - tuyen-tap-video
author:
  - yihui-dev
url: "https://github.com/yihui-dev/awesome-opus5-5-videos"
created: 2026-11-17
published:
topics:
  - AI Content Production
  - tuyển tập prompt video
  - video làm bằng code
  - Opus 5.5
  - tham khảo phong cách
tools:
  - Claude Code
  - Opus 5.5
stage:
  - Research
  - Ideation
applicability: "Trung bình — Dùng làm thư viện prompt và ý tưởng để học cách ra lệnh cho Opus 5.5 viết animation bằng code: bắt đầu từ nhóm Explainers và Motion graphics, thử từng prompt trên một ý tưởng nhỏ, không copy nguyên văn prompt tham chiếu file riêng của tác giả."
type: clipping
origin: muse
content_access: full
status: processed
---

# Awesome Opus 5.5 Videos tuyển tập prompt làm video bằng code

## Tổng quan nhanh

Repo `awesome-opus5-5-videos` của yihui-dev là tuyển tập video viral làm bằng Claude Opus 5.5, mỗi video kèm prompt tác giả chia sẻ hoặc bài đăng gốc nếu tác giả không công bố prompt. Mọi video trong tuyển tập đều làm bằng cách nhờ Opus 5.5 viết animation dưới dạng code như HTML, Canvas, SVG và Three.js. Repo có 703 prompt trong thư mục prompts/ và file data/videos.json, 418 video trong số đó có bản làm lại trực tiếp trên trang Skillry, và README giới thiệu 100 video nổi bật, mỗi prompt khác nhau một video.

## Nội dung chính

### Quy mô và nhóm nội dung

README chia video nổi bật thành 5 nhóm: Motion graphics (58), Explainers (16), 3D scenes (14), Games & interactive (12) và Latest prompts (30). Cập nhật gần nhất ngày 12/10/2026 thêm 10 video, chủ yếu là explainers và 3D scenes; cùng ngày repo thêm 285 prompt mới.

### Cách dùng một prompt

README hướng dẫn ba bước: mở file prompt và copy khối Prompt; dán vào Opus 5.5 trong Claude Code, app Claude hoặc agent chạy Opus 5.5; nhờ render kết quả thành một file HTML duy nhất, rồi ghi lại màn hình nếu muốn thành video. Một số tác giả chỉ chia sẻ một phần prompt hoặc chỉ mô tả kết quả trong bài đăng; các file đó ghi rõ như vậy.

### Cấu trúc một file prompt

Mỗi file gồm tiêu đề, link xem bản gốc và bản làm lại trên Skillry, link bài đăng gốc của tác giả, Category, công nghệ bản làm lại dùng (ví dụ Canvas, SVG, GSAP, AI image), tên tác giả, và khối Prompt. Mỗi video và prompt thuộc về tác giả của nó, có link bài gốc kèm theo. Bản xem trước trong repo là clip ngắn.

### Ví dụ đã đọc

Mình đọc một file mẫu của tác giả @anabology, làm lại MV "Claude Pop". Prompt này dài và tham chiếu nhiều thứ riêng của tác giả: file MP4 gốc, thư mục /asic với tài liệu API ElevenLabs và API foul, nhân vật, seedance 2.5, K-pop làm mốc thẩm mỹ, yêu cầu hook mạnh ngay đầu, text on screen để giữ chú ý, và dùng video gen làm nền rồi vẽ lại bằng JavaScript phủ lên trên. Prompt cũng dặn tránh làm theo phong cách Pixar và tránh kiểu thẩm mỹ mà tác giả gọi là slop, thay vào đó tự chọn phong cách gắn với thời điểm hiện tại và khán giả tech Twitter ở San Francisco.

## Điểm đáng chú ý

- Repo này không phải công cụ mà là tuyển tập tham khảo. Giá trị của nó nằm ở prompt thật kèm video thật, để học cách ra lệnh cho Opus 5.5 viết animation bằng code.
- Prompt trong repo không đồng đều. Có prompt đầy đủ và chạy được, có prompt chỉ là một phần, và có prompt tham chiếu file, API key hoặc thư mục riêng của tác giả nên không chạy nguyên văn được. File mẫu của @anabology nhắc tới API key và thư mục /asic riêng là ví dụ rõ nhất.
- Video xem trên Skillry là bản làm lại, không phải bản gốc của tác giả. Bản gốc nằm ở link bài đăng trong từng file prompt.
- Giấy phép MIT, bản quyền 2026 thuộc yihui-dev. Mỗi video và prompt thuộc về tác giả, repo ghi rõ ai muốn đổi hoặc gỡ mục nào thì mở issue.

## Phân tích và ứng dụng

*Phần này là nhận định riêng của AI, không phải nội dung trong repo.*

- Với workflow nội dung của Tuan, repo này dùng tốt nhất ở hai khâu Research và Ideation: tìm phong cách và cấu trúc prompt cho video sắp làm, nhất là nhóm Explainers và Motion graphics. Cách dùng hiệu quả là chọn một video gần với ý tưởng của mình, đọc prompt của nó, rồi viết lại prompt cho chủ đề của mình thay vì copy nguyên văn.
- Nên bắt đầu từ nhóm Explainers vì gần nhất với video giải thích của Tuan, rồi sang Motion graphics để học cách làm chuyển động chữ và đồ họa. Nhóm Games & interactive ít liên quan hơn, trừ khi Tuan làm video tương tác.
- Hạn chế thực tế: prompt tham chiếu tài nguyên riêng của tác giả sẽ không chạy được nếu copy nguyên văn; cần thay bằng tài nguyên của mình hoặc bỏ phần đó đi. Prompt dài và chi tiết như của @anabology cho thấy video tốt thường đi kèm prompt rất cụ thể về thẩm mỹ, khán giả và hook, chứ không phải một câu ngắn.
- So với ba repo còn lại trong bộ 4, repo này không làm video mà giúp học cách ra lệnh để làm video. Nó bổ sung cho opus-video-skills, ClaudeAnimationBase và Lemo Opuscar: ba repo kia cho công cụ và phong cách, repo này cho mẫu prompt thật đã có video chứng minh.

## Chú thích của mình

Tuan gửi 4 repo của TechDaily lúc 14:42, rồi nói rõ lúc 14:53 là muốn nghiên cứu bộ 4 skill này. Đây là note thứ tư trong 4 note.

## Những điều cần kiểm chứng

- Mức độ tiếp cận là `full` cho phân tích ở cấp tuyển tập: đã đọc toàn bộ README (113 dòng), cấu trúc thư mục, và đọc một file prompt mẫu đầy đủ. Chưa đọc hết 703 file prompt, chỉ đọc mẫu của @anabology, nên nhận xét về chất lượng prompt chung dựa trên README và một mẫu.
- Chưa kiểm chứng con số 703 prompt và 418 bản làm lại bằng cách đếm trực tiếp, vì các con số này lấy từ README. Riêng số file trong thư mục prompts/ đếm được là 703, khớp với README.
- Chưa thử chạy bất kỳ prompt nào trong tuyển tập, nên chưa biết prompt mẫu chạy ra kết quả ra sao trên máy của Tuan.

## Nguồn

- URL gốc: https://github.com/yihui-dev/awesome-opus5-5-videos
- Tác giả: yihui-dev, giấy phép MIT
- Trang xem bản gốc và bản làm lại cạnh nhau: https://skillry.dev/ai-videos/opus-5-5
- Repo liên quan trong bộ 4: opus-video-skills, ClaudeAnimationBase, Lemo Opuscar (ba repo công cụ và phong cách mà prompt trong tuyển tập này có thể áp dụng)
