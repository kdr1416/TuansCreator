# Đợt 1 bản cho nhân viên: việc tôi đã tự quyết và lỗi nhỏ còn để lại

Kế hoạch: [2026-12-31-ban-cho-nhan-vien-dot-1.md](2026-12-31-ban-cho-nhan-vien-dot-1.md). Mỗi dòng: đã quyết gì, vì sao → mất gì nếu quyết sai.

## Khoá, kiểm tra và xuất video

- Mọi lỗi mức "chặn" đều không cho xuất, không riêng lỗi thiếu nguồn; người dùng đổi được mức → có lúc vướng thêm một câu.
- Video không có lời nào thì không cho xuất, vì danh sách trống trông như "không có gì phải kiểm" → video thật sự không lời phải ghi một dòng mới xuất được.
- Cảnh không ghi nguồn được xếp vào "không cần nguồn", không bị chặn → câu y khoa thiếu nguồn chỉ được phát hiện khi người dùng đọc danh sách.
- Nháy sáng được đo ngay khi mở bản nháp → lần mở đầu chậm khoảng 4 giây.
- Kiểm tra cảnh vẽ lúc xuất không chạy phần trình duyệt, vì mất vài phút và lúc dựng đã chạy → cảnh chỉ hỏng trong trình duyệt phải nhìn mới thấy.
- Phải có tên người dùng trước lần xuất đầu → điền một ô, một lần.
- Lệnh của trợ lý được dò theo mẫu để chặn sửa nhầm chỗ → chặn được nhầm lẫn, không chặn được người cố ý.
- Trợ lý không sửa được `.claude/settings*` trong bản nhân viên → muốn đổi phải tự sửa file.
- Sửa video trong lúc đang dựng thì bản nháp bị coi là cũ → dựng thừa một lần.
- Sao lưu chép cả tư liệu, giọng, cảnh, hình vẽ, ghi chép và bản cuối, để dựng lại được → thêm 50–250 MB mỗi video ở thư mục chung.
- Gói nhân viên tắt lỗi "chờ duyệt y khoa", vì nhân viên tự kiểm → bật lại bằng một dòng.
- File mốc hình hỏng báo `CUES_INVALID` thay cho `HOLD_DURATION_CHECK` → chỉ đổi tên mã lỗi.
- Quy tắc nâng lên "chặn" không làm dừng các bước kiểm sau → không ảnh hưởng ở mức mặc định.
- Chữ nhấn đè lên phụ đề tự động thì bị chặn (`CAPTION_MISSING`) → muốn giữ phụ đề tự động ở đó phải ghi `[]`.
- Cảnh không mở được video thì dừng và báo tên file, áp dụng cả tập của bạn; trước đây chờ mãi → chưa thấy tác hại.

## Cài đặt

- Các số cắt đầu/cuối, khoảng cách hiệu ứng và ngưỡng lệch âm lượng giọng chuyển vào `rules.json`, giữ nguyên giá trị → không đổi kết quả.
- Tên cài đặt gõ sai trong quy tắc chỉ bị cảnh báo → có thể bỏ sót cảnh báo.
- Kiểm tra tự động dùng bộ cài đặt mẫu riêng → không ảnh hưởng.
- Mô tả skill không ghi cỡ lô nữa; `docs/edit-fields.md` ghi tên cài đặt → tra thêm một lần.
- Tập mới dùng `"captionStyle": "settings"`; 16 tập cũ giữ số riêng → không đổi tập cũ.
- `fonts.json` có thêm độ rộng và độ đậm; nhãn trong khung cố định tự thu nhỏ → nhãn có thể hơi nhỏ hoặc chật.
- Biến `--caption-font` giữ giá trị cũ cho tới khi đổi font ở trang → hiện chưa chỗ nào đọc nó.
- Tên "Bebas" trong mã cảnh được giữ dù chọn font khác, vì tập cũ gọi tên này → tên dễ gây hiểu nhầm.
- Mỗi dòng cài đặt có thêm trường cho trang vẽ → không ảnh hưởng.
- Tên hiệu ứng tiếng Việt nằm ở `desk/common/effects.json` → dời một file nếu cần.
- Giá trị trùng bản mẫu thì xoá khỏi file riêng để "Về bản mẫu" đúng nghĩa → chưa thấy tác hại.
- Trang chỉ ghi được vào danh sách thư mục cho phép → chỗ mới cần thêm một dòng.
- Lịch sử không tự xoá → thư mục lớn dần.
- Đổi font phụ đề thì cả hai loại video đổi theo → muốn khác nhau phải chỉnh tay.
- "Tiếng đi với hiệu ứng" là nhóm riêng → không ảnh hưởng.
- `tools/README.md` không nhắc một công cụ chỉ bạn dùng → thiếu một dòng.

## Quy tắc và skill

- Phần chữ trước mục đầu tiên của file cũng là một quy tắc, tên "Chung" → không ảnh hưởng.
- Quy tắc tự thêm nằm ở `brand/rules/rieng.md` và thắng quy tắc brand → luật core và ba khoá vẫn thắng.
- "Về bản mẫu" với quy tắc tự thêm là xoá nó, hoàn tác được → không mất gì.
- Phải bật quy tắc lên mới sửa được → thêm một lần bấm.
- File đi kèm skill cũng sửa được → thêm một dòng trong danh sách.
- Trợ lý lưu cả file, không so bản cũ → bản sửa trên trang trong vài giây đó bị ghi đè, còn trong lịch sử.
- Skill có tên dễ hiểu, xếp theo thứ tự làm việc → skill mới hiện tên gốc tới khi được đặt tên.

## Thư viện

- Tiếng đang được hiệu ứng dùng thì chưa ẩn được, có báo tên hiệu ứng → thêm một bước.
- Thêm tiếng thì khai loại đấm, trống, trầm vào tên file để tính giới hạn → thêm một ô.
- Không nhận file im lặng hoặc dài quá 60 giây → nhạc nền phải thêm cách khác.
- Ẩn hiệu ứng "invert" vẫn nhớ là cần lý do khi dùng → một khoá thừa.
- Hai quy tắc chỉ cho trợ lý chỗ có danh sách ảnh và tiếng → thêm hai dòng.
- Trang chỉ cho thêm tiếng và ảnh; hiệu ứng là mã, font cần giấy phép → thêm font vẫn là việc của bạn.
- Sửa lỗi đường dẫn font bị lặp thư mục → không ảnh hưởng.

## Trang web

- Mã truy cập nằm cả trong cookie, vì video và ảnh không gửi kèm mã được → chương trình khác trên cùng máy đọc được cookie thì gọi được trang.
- Thêm file dùng chung `desk/web/parts.js` và máy chủ nhỏ riêng → nhiều hơn khoảng 60 dòng.
- Mỗi loại video chỉ hiện cài đặt của nó; số dùng chung có ghi rõ → đổi ở loại này thì loại kia đổi theo.
- Thanh kéo lưu sau 0,4 giây → đóng trang ngay thì mất lần kéo cuối.
- Trang dùng cổng 8770–8779, bấm hai lần vẫn một trang → chưa thấy tác hại.
- Biểu tượng mở kèm cửa sổ đen, đóng cửa sổ là tắt trang → đổi bằng một dòng.

## Chữ viết cho nhân viên

- Hoàn tác lấy bản lưu ra khỏi lịch sử, bấm tiếp thì lùi tiếp → thêm một tên file.
- Bản nhân viên có danh sách các chỗ trợ lý phải dừng → không ảnh hưởng bản của bạn.
- Video vẽ cảnh không có lịch sử tự động, trợ lý phải chép trước khi sửa → quên chép thì không quay lại được.
- Không gửi hình bệnh nhân ra dịch vụ ngoài nếu người dùng chưa đồng ý từng lần; bỏ dịch vụ đổi mặt → che mặt trên máy.
- Bước G3 do trợ lý tự ghi → thiếu dòng này thì phiên sau làm lại bước dựng.
- Bước thử nói chuyện với phiên mới dời xuống việc 12, và **chưa làm được** → lỗi câu chữ sẽ lộ khi người đầu tiên dùng thử.

## Đoạn xem trước

- Dùng đúng bộ dựng thật, người vẽ và tiếng tự tạo → tiếng nghe đơn giản hơn thư viện.
- Đoạn cho câu hỏi dài tới 9 giây → lần đầu vào trang lâu hơn.
- Câu trả lời lưu cho kiểu video đang chọn, câu bỏ qua không đổi gì → không ảnh hưởng.

## Đóng gói, cài và cập nhật

- Làm trên nhánh `ban-nhan-vien` ở thư mục chính → không ảnh hưởng.
- Gói không kèm bộ kiểm tra; chạy trong bản giải nén đạt 401/405, 4 cái còn lại kiểm giá trị riêng của bạn → máy nhân viên chỉ có kiểm tra của bộ cài.
- Đoạn mẫu của bạn dời sang `src/demo`, không vào gói → thêm một file.
- Gói chỉ có 3 tiếng tự làm tới khi rõ quyền chép Pixabay/Mixkit → video nhân viên ít tiếng hơn.
- Phụ đề dùng Barlow cỡ 62 thay Bebas cỡ 86 → chỉnh cỡ ở trang; đóng gói với `--bebas` để dùng lại Bebas.
- Hai file README nội bộ ở lại; cột ghi chú tiếng để trống vì có nhắc tập bệnh nhân → không ảnh hưởng.
- Máy chưa có video nào thì trợ lý thấy cài đặt thay vì lỗi → không ảnh hưởng.
- Một sửa nhỏ của việc 12 nằm trong lần lưu của việc 13 → không ảnh hưởng.
- Cập nhật giữ mức kiểm tra nhân viên đã có → bạn đổi mức sau này thì họ không tự nhận.
- Quy tắc, skill, màu mới chỉ vào `template-moi/` → họ dùng bản cũ tới khi có trang so sánh ở đợt 3.
- `template-moi/` chỉ chứa phần khác → đổi bằng một điều kiện.
- Bộ cài đưa Python 3.12 lên đầu PATH của người dùng nếu cần → chương trình khác cần Python cũ có thể bị ảnh hưởng.
- Không cho cài trong OneDrive vì hình bệnh nhân sẽ tự tải lên → phải chọn chỗ khác.
- Máy không có card NVIDIA vẫn cài phần nghe → chưa đo tốc độ.
- Ghim đủ 48 thành phần của phần nghe, vì bản mới không chép lời được → lần nâng cấp sau phải làm lại danh sách.
- Bộ kiểm tra chạy 5 luồng, vì 8 luồng hay lỗi vặt → lâu hơn khoảng 20 giây.

## Lỗi nhỏ còn để lại

- Kiểu nhấn "burst" viết đơn vị xanh trên nền đỏ, khó đọc (có từ trước).
- Font Montserrat ở video vẽ cảnh theo độ đậm của từng cảnh, không cố định 800.
- Một kiểm tra trong `test_check_seek` từng lỗi một lần khi máy nặng, chạy riêng thì đạt.
- Video dẫn chứng thiếu trong `assets.csv` bị báo thành "Có nội dung y khoa chưa có nguồn".
- Thiếu file video thì bước kiểm vẫn cho qua, bước dựng mới dừng, lời báo nằm giữa thông báo lỗi kỹ thuật.
- Bản nháp footage chỉ bị coi là cũ khi `edit.json` đổi, không tính các file khác.
- Hai tập cũ còn dùng hiệu ứng `splitcut` đã bỏ; cài đặt của bạn còn tên `sfx-rumble` không có file.
- `check_render` cảnh báo sai khung với hình vẽ phẳng.
- `brand/rules/captions.md` chưa nói `captions` tính theo từng đoạn.
- Dựng video vẽ cảnh chậm, khoảng 4 phút cho 22 giây.
- Lịch sử cài đặt lớn dần; `update._undo` có một nhánh không bao giờ chạy; yêu cầu có độ dài không phải số gây lỗi vô hại ở máy chủ trang.
