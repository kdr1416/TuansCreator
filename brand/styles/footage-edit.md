# Style · footage-edit

Video edit từ footage quay sẵn: cắt ghép theo lời nói, B-roll, icon động, text nhấn, phụ đề, hiệu ứng vừa phải.
Bổ sung cho [STYLE.md](../STYLE.md); không nới luật dữ kiện, quyền, phụ đề. Quy trình: [`core/profiles/footage-edit/PROFILE.md`](../../core/profiles/footage-edit/PROFILE.md).
Trạng thái: **approved** (Owner duyệt 27/11/2026, rút từ tập `cat-mi-han-quoc` r1–r10). Phụ đề, motion, nền minh hoạ và SFX dùng chung với [explainer](explainer.md).

Nhận diện: dùng chung token, bảng màu và vùng an toàn của Kit (`components/edopi-tokens.css`). Màu brand chỉ nằm trên lớp phủ. Không dùng CapCut, không thêm filter lên footage; chỉ chỉnh ngược khi đo được lệch màu.

Nhịp và cắt:
- Cắt ở ranh giới từ hoặc hơi thở; bỏ từ đệm; J/L cut khi đổi cảnh có lời.
- Mỗi đoạn tối thiểu ~1s. Footage không có đoạn giữ đứng yên; chỉ B-roll và thẻ kết có đoạn giữ.
- Cắt nối không làm đổi nghĩa lời người nói (bác sĩ duyệt câu sau khi cắt). Được đổi thứ tự đoạn nếu bác sĩ duyệt.
- Nhận xét của bác sĩ về chỉ định của cơ sở khác được giữ nếu không nêu tên, logo cơ sở.

Khung hình:
- Footage tràn khung. Lớp phủ tránh mặt và miệng người nói.
- Che jump cut bằng B-roll hoặc phóng nhẹ ≤ ~1.2×. Tổng độ phóng so với nguồn ≤ 1.5×.

## Phụ đề

- Font **Bebas Neue Pro Bold** (`brand/fonts/bebas_neue/`), 72px, rộng tối đa 960px, chữ hoa/thường đúng như viết.
- Chữ xanh `--primary`, viền trắng (vòng text-shadow), không nền. Tối đa 2 dòng, cân dòng (`text-wrap: balance`). Đo mọi thẻ trước khi duyệt; thẻ ra 3 dòng thì tách hoặc giảm cỡ.
- Viết tay theo câu trọn nghĩa, khớp từng chữ với lời; chỉ bỏ từ đệm (á, à, ạ, ờ, ừ, dạ) và từ lặp do nói vấp. Không thẻ một chữ, không để chữ rớt sang thẻ sau. Sửa chính tả thuật ngữ, không sửa ý.
- Chỉ cụm then chốt gắn `*sao*` tô đỏ #D7261E, khoảng 1 cụm mỗi 10–12s. Không tô đỏ cả thẻ.
- Trên nền B-roll giữ nguyên kiểu phụ đề.

## Chữ nhấn

- Chữ in hoa đậm (Barlow 800, trắng, bóng đổ) đặt thẳng trên footage, phía trên đầu người nói, không hộp nền, không thẻ trắng. Có lớp tối mờ ở mép trên khi nền sáng.
- Hai tầng: dòng dẫn `lead` 50px, dòng nhấn 104px; cụm `*…*` màu amber. `variant: number` cho số rất to.
- Từng từ hiện dần (mờ → rõ, trồi 18px, cách 3 khung). Không glow, không count-up.
- ~1 lần mỗi 5–8s, là từ khoá người nói vừa nói. Cặp trước/sau (ví dụ "Trước mổ" / "Sau mổ") được cách nhau < 5s: khai báo `pairWith` ở chữ thứ hai.
- Không thêm dòng nhỏ "theo lời người bệnh" dưới chữ nhấn khi lời người bệnh nghe rõ ngay đoạn đó. Nguồn vẫn ghi trong `claims.csv`.

## Lower-third

Lần đầu bác sĩ nói, ~3s: học vị + tên / chuyên khoa (không ghi thành phố). Thẻ xanh đậm viền amber, trượt vào từ trái, nằm trên vùng phụ đề.

## Motion và chuyển cảnh

Bộ đã duyệt (r7 + bổ sung 27/11/2026, engine Remotion; khoá `transIn` / `enter` / `motion` / `annotation` trong `edit.json`):

| Chỗ dùng | Hiệu ứng |
| --- | --- |
| Điểm cắt footage | `punch` (phóng nhanh), `whip` (dịch ±10%, phóng ≤ 1.25×, mờ ngang), `flash` (trắng, 1 lần/cắt) |
| B-roll vào | `iris`, `push`, `pop`, `split`; hoặc hoà hình 7 khung (`fadeIn`) |
| Chữ nhấn | `slam`, `pop`, `mask`, `marker`, `underline`, `stack` |
| Đồ hoạ chỉ điểm | lớp `annotation`: `circle` (vòng tự vẽ quanh `box`), `arrow` (mũi tên cong theo `path`); nét đỏ #D7261E |

- Ease-out, không bounce/overshoot kéo dài. Mỗi điểm cắt tối đa 1 hiệu ứng.
- Chống nháy: tối đa 3 lần chớp mỗi giây, không chớp đỏ. Không hoà B-roll ra rồi flash ngay sau (nhịp sáng–tối–sáng); cắt thẳng vào flash.
- Motion bổ sung 27/11 chỉ dùng khi cảnh hợp, không gắn cho có:
  - `split`: dải B-roll trên (42% khung, viền amber), người nói vẫn thấy bên dưới. Dùng khi B-roll là footage thật cần xem cùng lúc với người nói; không cắt hình minh hoạ vẽ cho khung dọc toàn màn.
  - `marker` (dải amber quét sau cụm nhấn), `underline` (gạch chân tự vẽ): cho cụm nhấn ngắn là đặc điểm/tình trạng ("Chỉ sụp mí", "Mắt bụp").
  - `stack`: mỗi từ một dòng 150px, cụm ngắn ≤ 3 từ, gây ấn tượng ("Mắt bụp"). Không dùng cho số hay mốc thời gian ("Khoảng 6 tháng"); build chặn.
  - `annotation`: chỉ khi có vật cụ thể để chỉ (vùng trên hình minh hoạ, mốc trên timeline, vùng bác sĩ chỉ trên mặt người bệnh có đồng ý). Không đặt lên mặt/miệng người nói. Khi nào dùng, chọn kiểu và giới hạn số lần: theo §9 Điểm nhấn (`EX-FOC`) của [explainer.md](explainer.md).
- Không dùng (Owner loại 27/11): chuyển cảnh `zoomcut`, `blur`, `wipe`; B-roll `card`, `kenburns`, rút `iris`.
- Hiệu ứng mới vào catalog qua demo ảnh tĩnh và Owner duyệt.

## B-roll và hình minh hoạ

- B-roll đúng điều đang nói và có quyền dùng. Ưu tiên tư liệu thật; thiếu thì tự dựng minh hoạ.
- **Nền minh hoạ:** lưới vuông 108px, nét 2px xanh brand mờ 10% trên #F1F8F4, viền tối nhẹ. Không sọc, không nền trắng trơn.
- **Lớp nổi:** đổ bóng màu da, bóng mềm. Không khối 2.5D nghiêng.
- Nhãn "Hình minh hoạ" hiện từ khung đầu. Bác sĩ duyệt hình học và chữ của bản vẽ trước khi làm chuyển động; chuyển động giữ nguyên hình đã duyệt.
- Mỗi thành phần chính hiện khớp từ khoá trong lời nói.
- Giữ độ sáng gốc (`tone` 1.0). Chói/glow trên trình phát là lỗi xuất màu, sửa ở khâu xuất.
- **Nhịp:** giữ khung cuối ≥ 1s trước khi về footage (clip giữ khung có `parent_asset_id`, hoặc `holdSec`). Hai B-roll cách nhau < 2.5s footage thì nối liền. Lint: `BROLL_HOLD`, `BROLL_GAP`.

## SFX

- Nhiều SFX cho sinh động, nhưng hai tiếng cách nhau ≥ 0.8s, tính cả lớp chồng (lint chặn `SFX_GAP`).
- Khi phải lọc: chuyển cảnh > chữ nhấn chính > B-roll vào > thành phần hiện trên B-roll > lower-third.
- Có SFX khi thành phần mới hiện trên B-roll. Không SFX lúc B-roll rút về footage, hoặc ở chỗ nối B-roll mà không có gì mới hiện ra.
- Kick (Owner tự làm) là mốc; các tiếng khác đặt to hơn kick khoảng +5 dB, mỗi tiếng trong khoảng −9 đến +5 dB so với lời. Căn đỉnh âm vào khung hiệu ứng chạm.

## Âm thanh xuất

Master **−12 LUFS / ≤ −1 dBTP**, LRA ≤ ~4 LU (khớp video TikTok tham khảo). Lệnh ở PROFILE.

## Không dùng

CTA cuối video; dòng ghi nguồn nhỏ dưới chữ nhấn; filter màu CapCut; count-up; AI upscale.
