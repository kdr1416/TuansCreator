---
categories:
  - "[[Clippings]]"
  - "[[AI Content Production]]"
tags:
  - clippings
  - skill
  - web-slides
  - interactive-slides
  - html
author:
  - Nguyễn Tùng Giang
url: "https://www.facebook.com/reel/1015846344119932"
created: 2026-11-17
published: 2026-11-15
topics:
  - AI Content Production
  - skill tạo slide web tương tác
  - thuyết trình HTML
  - dark mode
tools:
  - Gemini
  - Grok
  - Claude
  - GPT
stage:
  - Asset Creation
applicability: "Cao — Dùng ngay để biến file .md nghiên cứu/kịch bản thành deck HTML tương tác cho đào tạo và blog: thử trên một file .md có sẵn trước, kiểm tra deck xuất ra rồi mới đưa vào workflow chính. Lưu ý skill chỉ tạo deck HTML, không tự tạo video."
type: clipping
origin: muse
content_access: partial
status: processed
---

# Skill biến tài liệu thành slide web tương tác HTML

## Tổng quan nhanh

Skill `interactive-web-slides` do Nguyễn Tùng Giang chia sẻ qua một reel Facebook (15/11/2026) biến file Markdown, tài liệu (PDF, DOCX, Google Docs, TXT) hoặc ghi chú thô thành một file HTML duy nhất: bộ slide web tương tác, giao diện tối (dark mode) có lưới nền, điều hướng bằng hash URL (`#s1`, `#s2`), sidebar dàn ý thu gọn được, thanh điều khiển nổi, chuyển ngôn ngữ Việt/Anh và hiệu ứng xuất hiện từng bước. Skill dùng được với Gemini, Grok, Claude và GPT.

Mình đã tải file ZIP về (theo yêu cầu của Tuan lúc 14:02), đọc toàn bộ `SKILL.md` (61 dòng) và kiểm tra cấu trúc file mẫu `deck-template.html` (713 dòng). Chỉ đọc để phân tích, không cài đặt hay chạy skill.

## Nội dung chính

### Skill làm gì

- Đầu vào: file `.md`, PDF, DOCX, Google Docs, TXT hoặc ghi chú thô.
- Đầu ra: một file `.html` tự chứa (self-contained), không cần bước build, không dùng framework CDN bên ngoài — chỉ CSS thuần, Flexbox/Grid và JavaScript thuần.
- Phong cách: lấy cảm hứng từ deck của `vibecoder.fyi` và thẩm mỹ dark mode của Apple — nền tối `#0B0B0E`, lưới mờ 1px, thanh tiến độ màu cam trên đầu, số slide mờ ở góc dưới phải, thanh pill nổi mờ ở dưới.
- Tính năng: điều hướng bằng hash (`#s1`…`#sN`), sidebar "DÀN Ý" nhóm slide theo mục, nút chuyển ngôn ngữ VI/EN, hiệu ứng xuất hiện từng phần theo thời gian.

### Quy trình 5 bước của skill

1. **Đọc và lập bản đồ nội dung:** đọc toàn bộ tài liệu gốc trước, trích các mục chính, ví dụ, so sánh, quy trình và số liệu. Không bịa số liệu chưa kiểm chứng — số chưa đo thì ghi rõ là ước tính. Nếu tài liệu đã có cấu trúc rõ thì làm thẳng; nếu còn thô, mơ hồ hoặc thiếu logic thì đưa bản đồ slide (mục + tiêu đề từng slide) cho người dùng duyệt trước.
2. **Một ý một slide:** tách đoạn dài thành các slide toàn màn hình, nhóm theo module đánh số (ví dụ `01 . BỐI CẢNH`, `02 . HỆ THỐNG`, `03 . TRIỂN KHAI`). Các kiểu bố cục: slide bìa (tiêu đề lớn, phụ đề ngắn, huy hiệu số module); slide so sánh 3 cột kèm phán quyết (thẻ kính, hộp code mô phỏng, con dấu nghiêng đỏ cho cách làm sai như "Mất sạch", xanh ngọc cho cách đúng như "Dùng cái này"); slide quy trình theo lượt (`Lượt 1 -> Lượt 2 -> Lượt 3`); slide checklist và chỉ số (3–4 ý chính, dấu check xanh ngọc, thẻ số liệu đậm).
3. **Nạp template có sẵn:** dùng `assets/deck-template.html` làm khung HTML/CSS/JS để điều hướng hash, nhóm dàn ý, điều hướng bàn phím/nút và bộ đếm hiệu ứng chạy đúng ngay từ lần đầu.
4. **Điền slide, hiệu ứng và song ngữ:** giữ thẩm mỹ tối và lưới nền; gắn hiệu ứng từng bước bằng thuộc tính độ trễ (ví dụ 400, 1000, 1600 mili-giây) cho thẻ, trạng thái lỗi mô phỏng, dấu check và con dấu; điền thuộc tính tiêu đề/mục tiếng Việt và tiếng Anh cho từng slide để sidebar tự nhóm và highlight slide đang xem; gắn thuộc tính song ngữ cho tiêu đề, nhãn và nội dung thẻ để nút VI/EN đổi ngôn ngữ ngay. Nếu người dùng yêu cầu chỉ tiếng Việt cho deck rất lớn (20+ slide) thì ẩn nút chuyển ngữ thay vì để chữ chưa dịch.
5. **Kiểm tra, đặt tên và bàn giao:** lưu file theo mẫu `[TenFile]_v1_[MMYYYY].html` (ví dụ `QuyTrinh_AI_Deck_v1_112026.html`). Trước khi giao, kiểm tra bằng code rằng mọi slide có `id` tuần tự (`s1` đến `sN`) và metadata tiêu đề/mục tiếng Việt, mọi thẻ HTML, dấu ngoặc và khối script đều parse được, không còn chỗ giữ tạm (`TODO`, `Lorem ipsum`, `[XX]`).

### Các lỗi thường gặp skill dặn tránh

- Nhồi quá nhiều vào một slide làm vỡ bố cục trên laptop: tối đa 3 cột hoặc 5 gạch đầu dòng ngắn mỗi slide, giữ vùng cuộn trong khung slide để laptop 13 inch không bị cắt thẻ dưới.
- Bấm chuyển slide nhanh làm hiệu ứng chồng nhau: luôn xóa bộ đếm thời gian đang chạy trước khi kích hoạt hiệu ứng của slide mới.
- Bẫy nút Back của trình duyệt: dùng `replaceState` thay vì đẩy lịch sử mới khi chuyển slide, để người dùng vẫn copy được link sâu kiểu `#s8` mà không làm đầy lịch sử.
- Phụ thuộc CDN nặng: tránh framework ngoài làm chậm lần tải đầu hoặc hỏng khi offline.

### File mẫu đi kèm

- `SKILL.md` (5.719 byte, 61 dòng, ngày 15/11/2026) — toàn bộ hướng dẫn trên.
- `assets/deck-template.html` (24.297 byte, 713 dòng) — khung slide mẫu. Mình kiểm tra bằng lệnh tìm trong file: có đủ điều hướng hash, `replaceState`, sidebar "DÀN Ý", hiệu ứng từng bước, thẻ kính và con dấu; không có đường dẫn ngoài hay CDN nào — đúng như skill khẳng định là file tự chứa.

## Điểm đáng chú ý

- Điểm khác biệt lớn nhất so với PowerPoint/Google Slides là đầu ra là một file HTML duy nhất, mở bằng trình duyệt là chạy, có link sâu tới từng slide (`#s8`) để chia sẻ đúng slide cần xem.
- Skill bắt buộc đọc toàn bộ tài liệu gốc trước và cấm bịa số liệu — đây là kỷ luật đúng với cách làm việc của Tuan: số chưa đo thì ghi rõ là ước tính.
- Bước 1 có một cổng duyệt: nếu tài liệu đầu vào còn thô hoặc mơ hồ, phải đưa bản đồ slide cho người dùng duyệt trước rồi mới tạo toàn bộ deck. Điều này khớp với nguyên tắc "storyboard trước, render sau" trong workflow của Tuan.
- Caption của reel nói skill dùng được để "làm video đào tạo", nhưng skill chỉ tạo deck HTML, không tạo video. Muốn thành video đào tạo thì cần quay màn hình deck hoặc dùng deck làm tài liệu hỗ trợ — xem thêm phần phân tích.

## Phân tích và ứng dụng

*Phần này là nhận định riêng của AI, không phải nội dung trong skill.*

- Skill này dùng được ngay cho workflow AI Content Production của Tuan ở khâu Asset Creation: biến file `.md` nghiên cứu hoặc kịch bản đã viết thành deck HTML tương tác để làm tài liệu đào tạo, trang blog hoặc tài liệu thuyết trình. Cách thử an toàn nhất là lấy một file `.md` có sẵn, chạy skill qua Claude hoặc Gemini, rồi mở file HTML kiểm tra đúng 5 điểm kiểm tra ở bước 5 trước khi đưa vào workflow chính.
- So với hai note trước trong cùng thư mục: guide TechDaily (Claude Code + Lemo-Opuscar) và reel Blender 2.5D đều tạo video; skill này tạo deck web, không tạo video. Ba thứ bổ sung cho nhau — deck HTML có thể làm tài liệu học, trang giới thiệu nội dung, hoặc khung tham khảo hình ảnh trước khi dựng video.
- Hạn chế thực tế: chất lượng deck phụ thuộc hoàn toàn vào chất lượng file `.md` đầu vào và model dùng để chạy skill; nút chuyển VI/EN khiến khối lượng soạn tăng gần gấp đôi vì mỗi đoạn chữ cần cả hai bản; deck rất lớn (20+ slide) thì skill khuyên bỏ nút chuyển ngữ.
- Chưa nên cài skill này thành skill dùng lâu dài khi chưa thử trên một deck thật: `SKILL.md` không ghi tác giả, phiên bản hay giấy phép, chỉ có ngày file 15/11/2026. Thử một deck rồi mới quyết có đưa vào bộ skill chính thức hay không.

## Chú thích của mình

Tuan chỉ gửi link reel, không kèm chú thích. Sau khi bản ghi Inbox được tạo lúc 14:00, Tuan chọn "Tải ZIP về, đọc SKILL.md rồi phân tích giúp mình" lúc 14:02.

## Những điều cần kiểm chứng

- Mức độ tiếp cận là `partial`: đã đọc toàn bộ `SKILL.md` và kiểm tra cấu trúc `deck-template.html` bằng lệnh tìm trong file, nhưng chưa mở file HTML trong trình duyệt để xem deck mẫu hiển thị thực tế, và chưa xem khung hình video trong reel. Phân tích này là về file skill, không phải về video trong reel.
- Caption nói skill "làm video đào tạo" nhưng skill chỉ tạo deck HTML — chưa xác minh video trong reel có demo cách biến deck thành video hay không, vì reel không có transcript và chưa xem khung hình.
- Chưa thử chạy skill trên một file `.md` thật nên chưa biết deck xuất ra có chạy đúng 5 điểm kiểm tra ở bước 5 hay không.
- `SKILL.md` không ghi tác giả, phiên bản hay giấy phép; ngày 15/11/2026 chỉ là ngày ghi trong file ZIP, chưa xác minh là ngày phát hành chính thức.

## Nguồn

- URL gốc (reel Tuan gửi): https://www.facebook.com/reel/1015846344119932
- Tác giả: Nguyễn Tùng Giang, đăng 15/11/2026 lúc 14:45 (giờ Việt Nam)
- File skill tác giả đính kèm: https://drive.google.com/file/d/1uDXwsp_TsU0f-ymbogV4JWnvWLtHc3ZF/view?usp=drivesdk (file `interactive-web-slides.zip`, 9.648 byte, chứa `SKILL.md` và `assets/deck-template.html`; đã tải về đọc lúc 14:02 theo yêu cầu của Tuan, chỉ đọc để phân tích, không cài đặt hay chạy)
- Bản ghi Inbox cho cùng URL vẫn giữ nguyên ở `Inbox/Muse/` (file "Skill biến kiến thức khó hiểu thành web trực quan.md"), chờ Tuan quyết có xóa không.
