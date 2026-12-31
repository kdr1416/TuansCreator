# Phụ đề

Dùng cho mọi profile; mục "footage-edit" chỉ áp dụng cho profile đó. Luật đo được nằm trong code: bộ xếp `tools/plan_edit.py` (footage-edit) được cả `build_edit` lẫn `lint_edit` gọi, nên điều lint chặn cũng là điều sẽ render.

## Chung

- Thẻ hiện khi người nói tới chữ đầu tiên của nó, không bao giờ sớm hơn. Nếu thẻ hiện sớm, người xem đọc trước lời nói (Owner 09/12/2026).
- Mỗi thẻ hiện ít nhất {caption.min_sec} s, áp dụng cho cả project. Trường hợp nào ngắn hơn phải báo Owner trước. Hiện có hai ngoại lệ đã báo: lượt hỏi đáp (người nói đổi ngay bên cạnh thẻ) và đoạn có lời quá ngắn để thẻ nào cũng đủ {caption.min_sec} s.
- Mỗi thẻ tối đa 2 dòng, các dòng dài gần bằng nhau. Ngắt theo nghĩa: không tách từ ghép, ưu tiên ngắt sau dấu phẩy.
- explainer: thẻ khớp từng chữ với lời; chỉ bỏ từ đệm ({words.fillers}) và từ lặp do nói vấp. Được sửa chính tả thuật ngữ, không được sửa ý.
- Không gộp thẻ qua điểm cắt.
- Chỉ tô đỏ {css.focus} (`*sao*`) cho cụm then chốt; chữ đỏ có giá trị vì hiếm. Không tô đỏ cả thẻ.
- Không chép lại trong phụ đề nội dung chữ nhấn đang hiện (xem [accents](accents.md)).
- explainer: font, cỡ và vị trí theo token `caption` và `EX-TXT` ([style](../styles/explainer.md)). Mỗi thẻ giữ ít nhất max(1,8 s, thời lượng lời + 0,6 s). Đáy thanh phụ đề cách đáy khung 320–360 px, mặc định {css.caption-bottom}. Hộp có chiều cao cố định 2 dòng để chữ không nhảy vị trí.

## footage-edit

Bật trong `edit.json` bằng `"captionStyle": "settings"` (cỡ, vị trí, bóng theo cấu hình chung). Tập cũ giữ số riêng của nó và dùng `yieldTo` thay cho `phrase`.

- Chữ: kiểu `{caption.font}` trong `brand/fonts/fonts.json`, cỡ {caption.size} px, rộng tối đa 960 px. Viết hoa/thường như văn bản gốc. Màu xanh `--primary`, viền trắng, bóng nhẹ, không có nền.
- Ghi thẻ bằng tay trong `captions`: dấu `|` tách thẻ, tiền tố `BN:` đánh dấu lời người bệnh. Thẻ của người bệnh tách riêng nhưng cùng kiểu chữ với bác sĩ.
- Vị trí đặt theo nền phía sau:
  - Trên footage: thẻ ngay trên đầu người nói, mép dưới ở y = {caption.top} và thẻ 2 dòng mọc lên trên. Khi đầu người nói nằm cao trong khung, đặt `captionTop` riêng cho đoạn đó. Mỗi đoạn kiểm một khung có thẻ dài nhất, chữ không được chạm tóc.
  - Trên B-roll canvas (hình 2D/2.5D agent vẽ trên nền lưới): thẻ xuống vùng đáy và không chạm nhãn của hình.
  - Trên B-roll thật (ảnh/clip từ nguồn thật hoặc hình minh hoạ lấy trên mạng): thẻ ở trên như với footage. Engine hiện chưa làm điều này: mọi B-roll đều đẩy thẻ xuống đáy.
- Khi chữ nhấn đang hiện thì phụ đề ẩn, vì chữ nhấn đã nói thay câu đó. Bộ xếp xử lý theo bốn trường hợp:
  - Thẻ có mọi chữ được nói khi chữ nhấn đang hiện thì bỏ.
  - Thẻ bắt đầu dưới chữ nhấn thì hiện khi chữ nhấn rời đi.
  - Thẻ bị chữ nhấn cắt làm đôi là lỗi; tách thẻ tại chỗ chữ nhấn bắt đầu.
  - Thẻ chỉ còn hiện được dưới 0,5 s thì bỏ.
  - Ngoại lệ: chữ nhấn trên B-roll có `"keepCaptions": true` thì phụ đề vẫn hiện ở đáy (Owner G4 12/12/2026, "Phương án 2"). Cần giữ chữ nhấn tới hết B-roll (kể cả qua điểm cắt): `"holdUntil": "<id B-roll>"` hoặc `"<id đoạn>"` (giữ tới hết đoạn đó, phụ đề đoạn đó để trống).
  - Đoạn có `"captions": []` thì không có phụ đề; không tự chia thẻ dưới chữ nhấn.
- Lời trên thẻ theo **Mức 1: lược sạch, giữ cấu trúc lời** (Owner 09/12/2026):
  - Được bỏ hẳn, kể cả câu đệm đứng riêng dài ≥ {caption.min_sec} s (ngoài hai trường hợp chữ nhấn ở trên): từ đệm, nói vấp, lặp, từ nối thừa; câu đưa đẩy, câu hỏi tu từ rỗng, mẩu đuôi không thêm thông tin ("đúng hông", "con có đồng ý với bác hông", "nha con", "rồi đó", "là vậy đó").
  - Được chỉnh nhẹ mặt chữ, không viết lại câu, không đổi ý: khẩu ngữ về chữ phổ thông ("hông" → "không"); thẻ có 2 vế thì bắt buộc có dấu `,` hoặc `?`.
  - Không được bỏ hay đổi nghĩa: lượt trả lời trong hỏi đáp ("Dạ không", "Dễ chịu"), từ phủ định ("không", "chưa", "đừng"), con số, đơn vị, mốc thời gian, thuật ngữ y khoa (khớp `claims.csv`).
  - Bộ xếp vẫn chặn chữ không có trong lời hoặc sai thứ tự nói, và lấy mốc chữ đầu/cuối thẻ để canh giờ. Phủ định bị bỏ giữa thẻ hoặc con số bị bỏ ở bất kỳ đâu → cảnh báo `CAPTION_DROPPED` để soát.
- Thẻ giữ tới thẻ kế, chữ nhấn kế hoặc điểm cắt. Thẻ ngắn hơn {caption.min_sec} s thì gộp với thẻ bên cạnh nếu cùng người nói, không có chữ nhấn xen giữa và sau khi gộp vẫn ≤ 2 dòng. Phần còn ngắn sau khi gộp là lỗi chặn, trừ hai ngoại lệ ở mục Chung.
