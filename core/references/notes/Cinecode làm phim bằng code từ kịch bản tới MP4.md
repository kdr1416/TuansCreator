---
categories:
  - "[[Clippings]]"
  - "[[AI Content Production]]"
tags:
  - clippings
  - cinecode
  - lam-phim-bang-code
  - film-mode
  - quick-mode
author:
  - Sarp Yıldız
url: "https://github.com/sarpstar/cinecode"
created: 2026-11-17
published:
topics:
  - AI Content Production
  - làm phim bằng code
  - kịch bản
  - storyboard
  - Film mode
  - Quick mode
tools:
  - Claude Code
  - Cursor
  - Codex
  - three.js
  - Node.js
  - Python
  - FFmpeg
  - Chrome
  - Gemini TTS
stage:
  - Scriptwriting
  - Storyboarding
  - Asset Creation
  - Editing
applicability: "Cao — Bộ kit đầy đủ nhất trong các repo đã nghiên cứu: dùng Quick mode cho clip dưới 1 phút, Film mode cho video dài có nghiên cứu; bắt đầu bằng một phim ngắn để học quy trình và các cổng duyệt, lưu format lại để dùng cho tập sau."
type: clipping
origin: muse
content_access: partial
status: processed
---

# Cinecode làm phim bằng code từ kịch bản tới MP4

## Tổng quan nhanh

Cinecode của Sarp Yıldız là một skill làm phim bằng code: phim ngắn, video YouTube dài, quảng cáo, video giải thích và video nhạc. Người dùng đưa ý tưởng và gu thẩm mỹ; agent AI viết kịch bản, dựng từng khung hình bằng code, thiết kế âm thanh và giao lại một file MP4. Repo có 2.626 sao và 451 fork lúc kiểm chứng ngày 17/11/2026. README chính viết bằng tiếng Thổ Nhĩ Kỳ, có bản dịch tiếng Anh, tiếng Trung và tiếng Nhật. Repo chạy tốt nhất trong Claude Code, cũng chạy trong Cursor, và người dùng đã chạy trong Codex và Antigravity. Không cần dịch vụ trả phí; giọng đọc ngoài chỉ dùng khi người dùng muốn, bằng key Gemini của mình (có hạn mức miễn phí), ElevenLabs hoặc giọng tiếng Thổ miễn phí.

## Nội dung chính

### Làm được những loại phim nào

Phim ngắn từ một câu ý tưởng: agent ghép ý tưởng với một thứ thật lấy từ thế giới như hiện vật bảo tàng, con vật, ảnh vũ trụ, phát minh cũ, địa điểm lịch sử hoặc nghề thủ công, để ra cách hiểu mà người dùng chưa nghĩ tới. Mỗi gợi ý đều đối chiếu với phim người dùng đã làm để không lặp lại. Người dùng chọn chất liệu phim: 3D có ánh sáng thật, hoạt hình 2D, sơn, mực, giấy, đất sét, motion graphics hoặc pixel. Hình ảnh chọn từ bảng gồm khung hình thật của phim, và hai cảnh đầu được xem và duyệt trước khi dựng phần còn lại.

Video YouTube dài trên 10 phút như phim tài liệu, video giải thích và video essay, làm ở Film mode theo từng màn và chương: văn bản đã nghiên cứu, mỗi khẳng định về người hoặc sự kiện thật đều có nguồn; câu hỏi mở trong phút đầu và bản đồ tò mò giữ người xem tới cuối; người dẫn chuyện bằng ngôn ngữ của người dùng, giọng đã qua xử lý theo phim chứ không phải giọng thô của engine; ảnh, bản đồ, tài liệu và hình ảnh từ kho lưu trữ mở; chỗ không chính thức thì dùng code như bản đồ tự vẽ, đồng hồ đếm, sơ đồ và không gian dựng lại; thẻ chương, nhạc chọn bằng tai cho từng màn, mastering -14 LUFS và file ghi công cho phần mô tả video.

Phim quảng cáo và sản phẩm: sản phẩm, màu sắc, font, logo và câu kêu gọi hành động; chi tiết sản phẩm dựng và chiếu sáng như quay studio; plan anh hùng giao diện cho phần mềm; bài kiểm tra tính đặc thù ngăn phim hợp với thương hiệu khác; có bản 9:16, 1:1 và 16:9 kèm vùng an toàn. Video giải thích cho mạng xã hội dài 30 đến 60 giây, dọc: câu hỏi ngay giây đầu, chữ động với font có giấy phép sạch, sơ đồ dựng từng nét, chữ đọc được trên điện thoại. Video nhạc: đưa bài hát vào, lưới nhịp đo từ bài, cắt theo ô nhịp, nhấn theo nhịp, mỗi dòng lời một hình ảnh.

Ngoài ra còn ba khả năng: làm phim giống một video yêu thích nhưng khác đi, bằng cách đo hình thức của video đó rồi dựng lại, không lấy khung hình hay nhạc của nó; dựng từ cảnh quay của chính người dùng, cắt từ bản ghi có thời gian từng từ, tỉa khoảng lặng, đồ họa khớp với lời; và lưu format của một phim để làm tập sau cùng format đó.

### Quy trình làm việc

Năm bước: nói ý tưởng bằng một câu; trả lời vài câu hỏi của agent về cách đọc ý tưởng, chất liệu phim, độ dài và format, hình ảnh, âm thanh và nhạc, đáp án gợi ý đánh dấu sao; xem kế hoạch gồm bảng nhịp từng giây và thẻ đạo diễn có thể sửa từng dòng, rồi xem hai cảnh dưới dạng khung hình trước khi dựng phần còn lại; xem bản nháp đã render và kiểm tra, có cả một người xem độc lập xem với con mắt mới, ghi chú chỉ thay đổi đúng chỗ nó chạm tới; cuối cùng nhận phim đủ kích thước, mastering -14 LUFS và file ghi công cho phần mô tả.

### Hai mode và hai mục đích

Quick mode làm phim trong một file duy nhất, vài câu hỏi, bản nháp độ phân giải thấp, 1 đến 2 vòng sửa; hợp với mọi việc dưới một phút, clip mạng xã hội, quảng cáo, việc tới khoảng 3 phút, bản nháp đầu trong vài phút, khoảng 3 lần duyệt. Film mode duyệt lộ trình và toàn bộ kịch bản trước, sản xuất từng bước theo duyệt của người dùng hoặc đi thẳng tới bản nháp; nghiên cứu và âm thanh nhiều lớp; hợp với phim dài nhiều cảnh, có nghiên cứu hoặc tư liệu lưu trữ như phim tài liệu, việc có lời dẫn và phim ngắn cho liên hoan, khoảng 6 đến 8 lần duyệt từng bước hoặc khoảng 3 lần nếu đi thẳng. Bắt đầu ở Quick mode rồi chuyển phim sang Film mode vẫn được.

Hai mục đích hỏi cùng lúc với mode: phim điện ảnh và quảng cáo kèm sản phẩm. Phim điện ảnh hướng tới câu chuyện trông như quay thật chứ không như render: chuyển cảnh điện ảnh, độ sâu trường ảnh nông, tính cách ống kính, hạt phim, quán tính người quay, tùy chọn mờ chuyển động 180 độ, tông màu phim và rung khung hình. Quảng cáo và sản phẩm hướng tới một chủ thể duy nhất, nói rõ là ai và tiếp theo làm gì: kiểm tra tính đặc thù và đối thủ, thẻ tên ở phần dưới màn hình, plan anh hùng giao diện, màu và font thương hiệu, thẻ kết thúc kêu gọi hành động, giao đủ ba tỉ lệ khung hình.

### Hệ thống viết và ngôn ngữ hình ảnh

Hệ thống viết cho kịch bản ngắn và trúng đích: nhân đôi ý tưởng rồi chọn, câu chuyện có bước ngoặt thì nêu rõ, viết kết trước, thể hiện thay vì kể, ngân sách từ, danh sách sáo ngữ cấm bằng tiếng Anh và tiếng Thổ, đọc to và vòng cắt ngắn 30%, kiểm tra bằng con mắt xem lần đầu. Từ điển camera và chuyển cảnh đặt tên sẵn: dolly in, orbit, dolly zoom, FPV, máy quay trên vai, speed ramp, chuyển tiêu điểm, match cut, whip pan, J-cut; mỗi cái ghi cảm xúc gợi ra, thời lượng mặc định, tốc độ và độ mượt; camera của mỗi plan chỉ cần một dòng.

Film mode có phỏng vấn 6 câu hỏi trong 3 vòng ngắn kèm bảng định hướng, và 8 preset hình ảnh: điện ảnh thực, anime/cel, truyện tranh pastel, claymation, cắt giấy/collage, retro/synthwave/VHS, quảng cáo sáng, mực vẽ tay. Có thể tạo hình ảnh riêng từ ảnh tham chiếu của mình. Âm thanh của phim có bản sắc riêng: giọng dẫn không bao giờ là giọng thô của engine, mỗi giọng phim tự chọn nó đi qua đâu như gần, băng ghi âm, radio, hợp xướng, dưới nước hay máy móc, và đứng ở đâu như phòng, sảnh, không gian đá hay ngoài trời; mỗi câu cùng một mức độ nói.

### Công cụ và kiểm soát chất lượng

Các công cụ nhỏ không phụ thuộc ngoài: chụp khung hình thẳng ra MP4 và xuất âm thanh phim ra WAV, animatic, mix, mastering, kiểm tra chất lượng gồm kiểm tra hook đã đo, hành động của chủ thể từng cảnh sau khi trừ chuyển động camera, độ lớn và độ gắt từng cảnh, và tìm tài sản có giấy phép mở kèm ghi lại giấy phép. Quy tắc có sẵn ở cả hai mode: 2 giây đầu chuyển động ngay từ khung đầu tiên và được đo; mỗi khung hình là hàm thuần túy của thời gian nên render lại cho kết quả giống hệt; mọi file ngoài tải về đều nhận một dòng giấy phép ngay lúc tải; render dài chạy nền kèm file trạng thái; agent chỉ xem contact sheet nhỏ thay vì khung hình đủ kích thước để giữ chi phí thấp.

### Yêu cầu

Cần agent AI có thể chạy công cụ trên máy: Claude Code (app desktop, extension VS Code hoặc terminal), Cursor hoặc agent khác chạy được công cụ như Codex và Antigravity. Chat thường trên claude.ai không chạy được công cụ trên máy. Cần Node.js 22 trở lên, Python 3.9 trở lên, ffmpeg và Google Chrome hoặc Chromium hay Edge; agent cài phần thiếu khi có sự đồng ý. Cần GPU mà Chrome dùng được, máy Mac hiện tại hoặc PC có driver tốt đều đủ. Dung lượng đĩa: Quick mode vài trăm MB vì khung hình ghi thẳng ra MP4; Film mode vài GB mỗi phim lúc render. Hook cần Claude Code 2.1.295 trở lên; bản cũ hơn thì guard có thể không bật, phim vẫn chạy. README ghi rõ chưa thử một phim trọn vẹn từ đầu tới cuối trên Windows.

### Giọng đọc miễn phí

Kit không cài sẵn giọng nào. Lời dẫn mặc định dùng key Gemini TTS của người dùng, nếu không có thì tạm dùng giọng hệ thống. Ba giọng tiếng Thổ miễn phí được gợi ý: EMA Lightning của Canberk Aslan (Apache 2.0, một giọng rõ, chạy offline trên CPU, PyTorch khoảng 800 MB, cài bằng lệnh của kit); VoxCPM2 thiết kế giọng tiếng Thổ của alexturkey (Apache 2.0, thiết kế giọng bằng cách mô tả, 7 người dẫn sẵn, cần Apple Silicon hoặc GPU NVIDIA, khoảng 3,7 GB); Ahenk của Özgür Güler (ngữ điệu câu hỏi, cảm xúc và tiếng cười, model lớn cần GPU NVIDIA, bản Ahenk Cep nhỏ chạy CPU, trọng số CC BY 4.0 nên phim dùng nó phải ghi công Ahenk).

### Cài đặt và bắt đầu

Mở Claude Code và nói cài skill cinecode từ địa chỉ GitHub, kit tự kéo về thư mục skill bằng git; hoặc clone thủ công một dòng lệnh. Cập nhật bằng cách nói "cinecode'u güncelle". Bắt đầu bằng cách mở thư mục trống trong agent, viết ý tưởng, chọn mode và mục đích, trả lời 1 đến 2 vòng câu hỏi ngắn, duyệt ở từng điểm kiểm soát; phim hoàn chỉnh nằm ở đầu thư mục phim dưới tên `<tiêu đề>.mp4`.

### Thư mục phim và chi phí token

Mỗi phim là một thư mục riêng với file MP4 hoàn chỉnh, file STATE.md để chat mới tiếp tục từ đó, file film.html ở Quick mode hoặc ROADMAP.md và SCRIPT.md ở Film mode, thư mục refs, research, audio, assets (giấy phép trong LICENSES.csv), review, renders và tools. Thứ dùng chung qua các phim nằm trong `~/.cinecode/`: key API nhập một lần, format đã lưu, nhật ký gu thẩm mỹ và bộ nhớ đệm tải về. Không gì ghi vào thư mục của kit. Về token, phim Quick mode 30 đến 60 giây thường tốn 100 đến 250 bước; mỗi bước đọc lại toàn bộ chat, phần lớn từ bộ nhớ đệm nên rẻ, nhưng chat càng dài mỗi bước càng lớn, nên kit gợi ý tiếp tục trong chat mới khi một giai đoạn xong và chat đã dài; phim sống trong file nên không mất gì. Lệnh usage.py trong thư mục phim cho xem chi tiết token từng chat.

### Giấy phép và ghi công

Kit dùng giấy phép MIT. Thư viện phong cách gồm 58 công thức, trong đó 51 lấy từ lemomo-ai/lemo-opuscar (MIT, kèm file LICENSE-lemo-opuscar) và 7 của riêng kit. Phần ghi công của repo dài và ghi rõ nguồn từng phần: bộ công cụ nhân vật từ ClaudeAnimationBase của John Heibel; kiểm tra sáo ngữ và màu sắc lấy cảm hứng từ việc xem phim trong tuyển tập Awesome Opus 5.5 Videos; phương pháp lưới nhịp, video nhạc, âm thanh chuyển cảnh và bài học kinetic typography lấy từ opus-video-skills rồi viết lại cho kit; kiểm tra từ trong phim theo các họ pattern của humanizer và Wikipedia Signs of AI writing với từ tương đương tiếng Thổ; cùng nhiều repo khác về motion design, camera, cắt dựng và sample CC0. Ngoài công thức của lemo-opuscar được đưa kèm giấy phép MIT, mọi thứ còn lại đều viết bằng lời của tác giả, không copy code hay văn bản. Font tùy chọn từ Fontsource, tải lúc render, phần lớn SIL OFL 1.1. Nhạc cụ ghi sẵn CC0 từ thư viện Versilian, hiệu ứng âm thanh sẵn từ gói âm thanh Kenney (CC0). Về dùng thương mại, kit cho biết mọi font kit phân phối hoặc tìm được đều có giấy phép cho dùng thương mại và không đòi ghi công trên màn hình hay trong mô tả; tài sản mở chỉ lấy loại public domain, CC0, CC BY, ảnh thêm CC BY-SA, nhạc ưu tiên CC0; mọi giấy phép đều ghi lại và file ghi công nằm cạnh mỗi phim hoàn chỉnh để dán vào phần mô tả video; người đăng chịu trách nhiệm về giấy phép của phim mình.

## Điểm đáng chú ý

- Cinecode là repo tổng hợp: phần ghi công của nó nhắc tới cả 4 repo đã nghiên cứu trước đó trong ngày (ClaudeAnimationBase, Awesome Opus 5.5 Videos, opus-video-skills, Lemo Opuscar) và cả skill humanizer (file words_check.py theo các họ pattern của humanizer). Nó lấy ý tưởng từ các repo đó rồi viết lại thành một kit thống nhất, thay vì chỉ dùng một repo.
- Đây là bộ kit đầy đủ nhất trong các repo đã nghiên cứu: có hai mode, hai mục đích, phỏng vấn, bảng định hướng, 8 preset hình ảnh, kiểm tra chất lượng, guard hook, quản lý giấy phép, lưu format, tiếp tục từ STATE.md và thống kê token.
- README chính viết bằng tiếng Thổ Nhĩ Kỳ. Mình đọc bản gốc tiếng Thổ, chưa đối chiếu với bản tiếng Anh README.en.md. Nội dung tóm tắt trong note này dựa trên bản tiếng Thổ.
- Một điểm cần lưu ý: README ghi rõ chưa thử một phim trọn vẹn từ đầu tới cuối trên Windows, và hook guard cần Claude Code 2.1.295 trở lên.

## Phân tích và ứng dụng

*Phần này là nhận định riêng của AI, không phải nội dung trong repo.*

- Với workflow nội dung của Tuan, cinecode đáng thử nhất trong các repo đã nghiên cứu vì nó bao phủ toàn bộ quy trình từ ý tưởng tới MP4 và file ghi công, có cổng duyệt ở từng bước, và có hai mode cho hai loại việc: Quick mode cho clip ngắn dưới 1 phút, Film mode cho video dài có nghiên cứu. Các cổng duyệt của nó khớp với thói quen storyboard trước rồi mới render mà Tuan đã chốt trong guide TechDaily.
- Tính năng lưu format là điểm mạnh cho kênh: làm một phim theo format đã duyệt, tập sau nói "cùng format" là giữ được hình ảnh, font, âm thanh, ngôn ngữ camera và nhịp, chỉ thay ý tưởng và lời thoại.
- Hạn chế thực tế: tài liệu chính bằng tiếng Thổ, dù có bản tiếng Anh; token cho một phim Quick mode 30 đến 60 giây là 100 đến 250 bước, cần tính trước chi phí; render cần GPU mà Chrome dùng được, không GPU thì render CPU chậm; và phim dài ở Film mode tốn vài GB đĩa lúc render.
- Cách thử an toàn nhất là cài skill, làm một phim Quick mode 30 giây về một chủ đề nhỏ, đi qua đủ các cổng duyệt, xem file STATE.md và file ghi công, rồi mới quyết dùng cho video dài.
- Về vị trí của cinecode so với các repo khác: nếu chỉ cần một phong cách, Lemo Opuscar hoặc opus-video-skills gọn hơn; nếu cần Shorts 3D phong cách RicksClips, repo thuann-vn chuyên sâu hơn; cinecode là lựa chọn khi cần một kit duy nhất bao quát nhiều loại phim và có quản lý giấy phép, format và token.

## Chú thích của mình

Tuan gửi link repo lúc 15:06, sau khi nhắn làm xong bài VoiceStudio rồi tiếp tục với repo claude-3d-animated-shorts, rồi gửi thêm link này ngay sau đó.

## Những điều cần kiểm chứng

- Mức độ tiếp cận là `partial`: đã đọc toàn bộ README bản tiếng Thổ (359 dòng) và cấu trúc thư mục, kiểm chứng số sao qua GitHub API. Chưa đọc SKILL.md, các file references và scripts, chưa đối chiếu bản tiếng Anh, chưa cài và chạy thử kit.
- Chưa kiểm chứng số lượng 58 phong cách trong thư mục styles/ bằng cách đếm trực tiếp (lệnh liệt kê cho 61 mục, gồm cả file giấy phép).
- Chưa kiểm chứng chi phí token 100 đến 250 bước cho phim Quick mode và thời gian render thực tế.

## Nguồn

- URL gốc: https://github.com/sarpstar/cinecode
- Tác giả: Sarp Yıldız (@sarpstar), giấy phép MIT
- Bản dịch README: README.en.md (tiếng Anh), README.zh-CN.md, README.ja.md
- Repo liên quan trong vault: Lemo Opuscar (51/58 phong cách của cinecode lấy từ repo này), Claude Animation Base, Awesome Opus 5.5 Videos, Opus Video Skills, Skill Humanizer (file words_check.py theo pattern của humanizer), Skill làm Shorts 3D phong cách RicksClips
