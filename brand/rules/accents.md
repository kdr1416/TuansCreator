# Chữ nhấn, icon, lower-third (footage-edit)

Chữ nhấn gồm cả icon (Owner 09/12/2026); lower-third không tính là chữ nhấn. Danh sách motion và hiệu ứng nằm ở [text-emphasis-motion](../../core/skills/video-build/references/text-emphasis-motion.md). Phụ đề nhường chỗ theo [captions](captions.md), tiếng theo [sfx](sfx.md).

## Chữ nhấn

- Chữ màu xanh {css.primary}, cụm then chốt màu đỏ {css.focus}, cả hai có viền trắng. Đây là quy tắc brand (Owner 09/12/2026). Engine style punchy đã dùng màu này. Engine style footage-edit gốc vẫn vẽ chữ trắng, cụm nhấn amber, nên tập mới nên dùng punchy.
- Đặt chữ thẳng trên footage, ở 1/3 trên của khung, phía trên đầu người nói. Không dùng hộp nền và không đè lên mặt hay miệng. Đầu cao trong khung hoặc có nhãn cần đọc: dời chữ bằng `top` (px, mặc định {accent.top}).
- Mỗi chữ nhấn tối đa 2 dòng, tính cả dòng dẫn `lead`. Khi có `lead`, cụm nhấn co lại vừa 1 dòng. `lead` phải ngắn. Phần thường và phần đỏ ở chung một dòng khi đủ chỗ.
- Mỗi chữ nhấn là từ khoá người nói vừa nói. Chữ đỏ có giá trị vì hiếm, nên chỉ đặt chữ nhấn ở ý chính. Cặp trước/sau (ví dụ "Trước mổ" / "Sau mổ") được đặt gần nhau; khai báo `pairWith` ở chữ thứ hai.
- Mỗi phần hiện đúng lúc được nói, không hiện sớm. Khai báo `say` (những chữ được nói cho chữ nhấn đó, cụm đỏ đặt trong `*…*`); bộ xếp tự tính `start`, `leadAt` và `beats`. Phần dẫn vào trước, mỗi cụm thường hoặc cụm đỏ vào ở chữ đầu tiên của nó trong lời.
- Cả cụm vào một lần. `split: "word"` chỉ dùng khi câu cần đếm nhịp. Hai chữ nhấn kề nhau dùng motion khác nhau, trừ cặp `pairWith`.
- Dòng chữ lớn (không tính `lead`) hiện ít nhất {accent.min_sec} s; không đủ thì nối đoạn hoặc dời mốc (lint `ACCENT_SHORT`, Owner G4 12/12/2026). Phần hiện trên B-roll cũng ≥ {accent.min_sec} s (planner kéo dài, chỉ ngắt khi chữ nhấn kế tiếp tới).
- Chữ nhấn giữ tới khung ngay trước thẻ phụ đề kế, không để khoảng trống và không chồng lên nhau. Chữ nhấn được kéo qua điểm cắt; thẻ phụ đề sau điểm cắt chờ nó rời đi.
- Không thêm dòng nhỏ kiểu "theo lời người bệnh" dưới chữ nhấn. Nguồn vẫn ghi trong `claims.csv`.

## Icon

- Icon gắn ngay trên thẻ phụ đề (`anchor: "caption"`), rộng {accent.icon_px} px. Icon hiện và rời cùng khung với thẻ đó, chỉ có hiệu ứng vào, không có hiệu ứng ra (Owner 09/12/2026).

## Lower-third

- Lower-third hiện khoảng {accent.lower_third_sec} s ở lần đầu bác sĩ nói: học vị + tên, rồi chuyên khoa; không ghi thành phố. Thẻ nền xanh đậm viền amber, trượt vào từ trái, nằm trên vùng phụ đề.
