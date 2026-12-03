---
categories:
  - "[[Clippings]]"
  - "[[AI Content Production]]"
tags:
  - clippings
  - claude-3d-animated-shorts
  - ricksclips
  - shorts-3d
  - threejs
author:
  - thuann-vn
url: "https://github.com/thuann-vn/claude-3d-animated-shorts"
created: 2026-11-17
published:
topics:
  - AI Content Production
  - Shorts 3D
  - phong cách RicksClips
  - three.js
  - công thức kịch bản
tools:
  - Claude Code
  - three.js
  - Node.js
  - Python
  - FFmpeg
  - Chrome
  - ElevenLabs
stage:
  - Scriptwriting
  - Storyboarding
  - Asset Creation
applicability: "Cao — Thử ngay cho Shorts kể chuyện 3D: chạy skit mẫu 10 giây để kiểm tra máy, rồi làm một short 35-45 giây theo công thức 8 bước; giọng đọc ElevenLabs trong tools có thể thay bằng VoiceStudio chạy local."
type: clipping
origin: muse
content_access: full
status: processed
---

# Skill làm Shorts 3D phong cách RicksClips bằng three.js

## Tổng quan nhanh

Repo `claude-3d-animated-shorts` của thuann-vn là một skill Claude làm Shorts dọc kể chuyện bằng nhân vật 3D thật, dựng bằng three.js và render từng khung hình trên máy của mình. Không dùng model sinh video. Repo bắt đầu từ bản sao của skill `mromidev/claude-animated-shorts` (MIT), vốn dùng nhân vật 2D billboard trong thế giới 3D. Skill này giữ nguyên workflow và chuyển mọi thứ sang 3D: mỗi nhân vật là model 3D có rig, có thể xoay quanh, tạo dáng và làm chuyển động.

## Nội dung chính

### Phong cách và công thức kịch bản

Hình ảnh và công thức kịch bản theo kênh YouTube RicksClips (@RicksClips3000): người hoạt hình đầu trắng mặt vô cảm, thế giới 3D có ánh sáng với tông tối và ấm hơn, điện ảnh hơn, caption từng từ, và kịch bản theo công thức "hành động lạ, bị chế giễu, thảm họa, khoa học kèm ví dụ đời thường, rồi lặp lại". Repo ghi rõ không liên quan tới RicksClips, chỉ nghiên cứu phong cách, không lấy khung hình hay nội dung nào của kênh.

Công thức kịch bản 8 bước trong file SKILL.md như sau. Câu đầu nêu một hành động lạ như sự thật, và hậu quả xuất hiện trong 3 giây đầu. Tiếp theo cho bối cảnh vì sao họ ở đó. Một người hoài nghi chế giễu bằng một câu trích dẫn hài hước. Nhân vật chính trả lời ngắn và cứng đầu. Bằng chứng ban đầu ủng hộ phe hoài nghi, thời gian trôi. Thảm họa hoặc bước ngoặt giáng xuống người hoài nghi. Khoa học gói trong một câu có số liệu thật, rồi một ví dụ đời thường. Câu cuối cắt ngang giữa chừng để lặp lại về câu đầu. Mục tiêu 35 đến 45 giây, khoảng 4 từ mỗi giây. Skit ngắn 10 giây gồm mở đầu, sai lầm, phản ứng. Skill ghi rằng video giải thích đặt câu chuyện lên trước đạt 9 đến 33 triệu lượt xem trên kênh, trong khi video chỉ đặt câu hỏi mở đầu đạt 0,1 đến 0,3 triệu.

### Nhân vật

Nhân vật dựng bằng file engine/stickrig.js trên rig Mixamo. Các giá trị hình ảnh đã được duyệt từng dòng theo khung hình tham chiếu: đầu trắng phẳng, hình tròn hơi rộng, mọi nhân vật cùng kích thước đầu, khác nhau ở mũ và quần áo; viền mực đo bằng pixel màn hình nên nhìn giống nhau ở mọi mức zoom, màu nâu đậm, không dùng đen thuần; mắt là hai hình oval đen nhỏ dưới mí mắt phẳng nặng, đặt gần nhau và cao, ngay dưới mũ, miệng là nét cau mày nhỏ, không mũi, không má, mọi cảm xúc vẽ bằng decal; thân hình quả lê rộng ở dưới; quần áo màu phẳng với họa tiết kẻ sọc, chấm bi, caro, zigzag; trang phục gồm hoodie, vest kèm cà vạt, polo, cùng nút, thắt lưng, cổ áo, nơ; tay chân dạng ống cong mượt, tay mỏng màu tối, chân tối hơn, tay đeo găng trắng có ngón cái; mũ gồm cap, nón lá, boonie, beret, mũ phớt. Trước khi render, xem dàn nhân vật trên viewer.html để xoay, zoom, đổi cảm xúc và tư thế, rồi ghi OK hoặc cần sửa.

### Bối cảnh và ánh sáng

Có hai bối cảnh văn phòng và nhà ở với tường, sàn, cửa sổ có tia nắng và mảng sáng trên sàn, trần và đèn. Nội thất lấy từ Kenney Furniture Kit và KayKit Furniture Bits, cả hai đều CC0. Đạo cụ dùng vật liệu PBR thật không có mực, nên thế giới đọc như 3D có ánh sáng thật và chỉ con người là phẳng. Thông số ánh sáng đo theo 12 Shorts tham chiếu, độ sáng trung bình khoảng 112 trên 255: exposure 0.42, saturation 1.2, contrast 1.22, warm 0.07, vignette 0.55, nắng ấm qua cửa sổ, ánh sáng xanh lạnh lấp đầy, RoomEnvironment 0.55 và n8ao ambient occlusion. Ngoài ra có thế giới đường ray ngoài trời với đường ray, cột điện báo, bầu trời ngày hoặc hoàng hôn, và đoàn tàu; chế độ chase thêm sa mạc, núi mesa, cây xương rồng, tàu hơi nước và ngựa phi, chỉ để thử. Skill dặn tránh hành động thể chất nhanh như cưỡi ngựa, đánh nhau, cầm nắm chính xác, hoặc động vật làm nhân vật chính; giữ 2 đến 4 người ở một chỗ, quanh một vật hoặc một hiện tượng.

### Shot và quay phim

Mỗi shot viết dưới dạng hàm theo thời gian, tạo dáng nhân vật rồi đặt camera. Shot nào cũng chuyển động một chút: đẩy vào, lia hoặc nâng lên. Shot dài 2 đến 3,5 giây. Shot qua vai mang nội dung màn hình. Đồng nghiệp phản ứng bằng mặt mở to, quay đầu và bong bóng dấu chấm than. Người đứng ở bàn đứng, ghế giấu đi trong skit. Kế hoạch shot của đạo diễn gồm mở đầu bằng crane hạ xuống từ góc cao, ống kính 24 đến 28 mm; nhân vật chính góc thấp, ống kính 38 mm, đẩy vào chậm, độ sâu trường ảnh nông; shot qua vai với vai ở tiền cảnh và màn hình nét; cận cảnh cực gần kèm snap-zoom vào hành động; whip pan 0,28 giây kèm nghiêng nhẹ giữa các phản ứng; dolly-zoom kèm nghiêng máy ở khoảnh khắc "oh no". Độ sâu trường ảnh đặt riêng cho từng shot. Kiểm tra ảnh tĩnh ở đầu, giữa và cuối mỗi chuyển động.

### Giọng đọc, caption và render

Công cụ trong thư mục tools/ dùng ElevenLabs để lấy giọng đọc kèm thời gian từng từ, cần ELEVENLABS_API_KEY. Script fit.py căn tempo tối đa 1,3 lần và chừa khoảng lặng trước câu cuối. Script captions.py tạo caption từng từ thành file overlay. Lệnh render tạo MP4 1080×1920 ở 30 khung hình mỗi giây, rồi ffmpeg ghép overlay, trộn âm thanh và chuẩn hóa độ lớn về -14 LUFS. Lệnh render với tham số thời gian chỉ xuất ảnh tĩnh; skill dặn xem ảnh tĩnh trước mỗi lần render đầy đủ.

### Checklist QA

Checklist trong skill gồm đầu cùng kích thước và viền nhìn thấy ở shot xa nhất; không có gì lơ lửng như nút, cà vạt, túi và mũ khi nhìn ngang; mũ không xuyên qua đầu, găng tay nằm trên cổ tay; độ sáng khung hình khoảng 100 đến 130, đầu là thứ sáng nhất trong khung; caption không che giao diện màn hình hay mặt; mỗi câu thoại có hành động tương ứng trên màn hình.

### Cài đặt và thử

Cài bằng cách clone repo vào thư mục skill của Claude Code, chạy script fetch-assets.sh để tải rig Xbot, ngựa và font (không phân phối kèm trong repo), rồi vào thư mục engine chạy npm install. Cần Node 18 trở lên, Python 3 với Pillow, ffmpeg và Chrome hoặc Chromium; nếu render không tìm thấy trình duyệt thì đặt biến môi trường CHROME. Thử bằng cách chạy máy chủ http và mở viewer.html để xoay và zoom dàn nhân vật trong văn phòng, hoặc render skit văn phòng 10 giây. Sau đó nói với Claude Code dùng skill làm short 40 giây về chủ đề mình chọn.

### Giấy phép và ghi công

Giấy phép MIT cho code và tài liệu, tài sản bên thứ ba giữ giấy phép riêng. Workflow và công cụ âm thanh từ mromidev/claude-animated-shorts (MIT). Phong cách tham chiếu kênh RicksClips, chỉ lấy phong cách, không liên quan. Nội thất từ Poly Haven scans (CC0), Kenney và KayKit (CC0). Rig Xbot từ ví dụ của three.js (Mixamo), ngựa cũng từ ví dụ của three.js, cả hai do script tải về, không có sẵn trong repo.

## Điểm đáng chú ý

- Repo này nhỏ, chỉ 25 sao và 12 fork lúc kiểm chứng ngày 17/11, nhưng tài liệu rất chi tiết: công thức kịch bản, giá trị hình ảnh đo theo khung tham chiếu, thông số ánh sáng, kế hoạch shot và checklist QA đều ghi cụ thể.
- Công cụ giọng đọc trong repo dùng ElevenLabs trả phí. VoiceStudio, repo đã nghiên cứu ngay trước repo này, là lựa chọn thay thế miễn phí chạy local cho đúng bước đó, miễn là xuất được giọng đọc kèm thời gian từng từ.
- Repo này và cinecode, repo nghiên cứu ngay sau, có điểm chung là đều lấy cảm hứng từ ClaudeAnimationBase và opus-video-skills, nhưng repo này đi sâu vào một phong cách duy nhất là RicksClips, còn cinecode đi rộng với 58 phong cách.

## Phân tích và ứng dụng

*Phần này là nhận định riêng của AI, không phải nội dung trong repo.*

- Repo này phù hợp nhất với Shorts kể chuyện có nhân vật, đúng định dạng Tuan hay làm cho Reels và Shorts. Công thức 8 bước dùng được ngay cả khi không dùng engine 3D: câu đầu nêu hành động lạ, kẻ hoài nghi bị thảm họa, khoa học một câu có số liệu thật kèm ví dụ đời thường, câu cuối cắt ngang để lặp lại.
- Thông số hình ảnh và ánh sáng đã đo sẵn là điểm mạnh: exposure, saturation, vignette, độ sáng khung hình và checklist QA cho Tuan một bộ tiêu chuẩn khách quan để rà video, thay vì chỉ cảm tính.
- Hạn chế thực tế: chỉ có hai bối cảnh văn phòng và nhà ở, cộng thế giới đường ray để thử; tránh hành động nhanh và động vật làm nhân vật chính; cần tải rig và font riêng qua script; và giọng đọc mặc định dùng ElevenLabs trả phí.
- Cách thử an toàn nhất là clone repo, chạy skit mẫu 10 giây để kiểm tra máy render được không, xem dàn nhân vật trên viewer, rồi mới làm một short 35 đến 45 giây theo công thức.

## Chú thích của mình

Tuan gửi link repo lúc 15:06, nhắn làm xong bài VoiceStudio rồi tiếp tục với repo này.

## Những điều cần kiểm chứng

- Mức độ tiếp cận là `full` cho README và SKILL.md: đã đọc toàn bộ README (56 dòng) và toàn bộ SKILL.md (80 dòng), kiểm chứng số sao qua GitHub API. Chưa đọc kỹ file SKILL-2d.md của bản 2D gốc, chưa đọc code engine, chưa chạy thử repo.
- Chưa kiểm chứng con số lượt xem 9 đến 33 triệu và 0,1 đến 0,3 triệu mà skill ghi về kênh RicksClips.
- Chưa kiểm chứng script fetch-assets.sh tải được đầy đủ rig, ngựa và font không.

## Nguồn

- URL gốc: https://github.com/thuann-vn/claude-3d-animated-shorts
- Tác giả: thuann-vn, giấy phép MIT
- Repo gốc của workflow: https://github.com/mromidev/claude-animated-shorts (MIT)
- Kênh tham chiếu phong cách: RicksClips trên YouTube (@RicksClips3000), không liên quan tới repo
- Repo liên quan trong vault: VoiceStudio (thay thế ElevenLabs cho bước giọng đọc), Claude Animation Base, Opus Video Skills, Cinecode
