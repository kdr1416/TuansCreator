# Style · footage-edit-punchy

Style này kế thừa [footage-edit](footage-edit.md): mọi luật ở đó và trong `brand/rules/` vẫn áp dụng, trừ những điểm ghi dưới đây. Style không nới luật dữ kiện, quyền dùng hay chống nháy.

Trạng thái: **approved** (Owner 09/12/2026; các điểm nới được cho phép 03/12/2026, demo r2 duyệt 03/12/2026).

Chọn style cho tập trong `episode.json`: `"profile": "footage-edit", "style": "footage-edit-punchy"`. Ngưỡng lint được nới và danh sách hiệu ứng nằm ở [`footage-edit-punchy.json`](../../core/profiles/footage-edit/styles/footage-edit-punchy.json).

Nhận diện: chữ nhấn dày, nhịp nhanh, có thêm hiệu ứng ở [effects](../rules/effects.md) và motion chữ ở [text-emphasis-motion](../../core/skills/video-build/references/text-emphasis-motion.md).

## Điểm nới so với footage-edit

| Luật footage-edit | Ở style này |
| --- | --- |
| Không filter lên footage | Được dùng filter trong khung thời gian của một hiệu ứng. Không chỉnh màu cố định cho cả tập. |
| Không chớp đỏ | Được chớp đỏ nhẹ: lớp phủ đỏ có độ đục ≤ 0,35, không đổi toàn khung sang đỏ. |
| Không bounce/overshoot kéo dài | Pop được vượt ≤ 8% rồi về đúng cỡ trong ≤ 8 khung. |
| Mật độ chữ nhấn (`TEXT_OVERLAY_DENSITY`) | Ưu tiên chữ nhấn dày; ngưỡng lint được nới trong json. Các chữ nhấn không chồng lên nhau. |
| Không CTA cuối video | Owner tự chèn CTA bên ngoài pipeline. Build không tự sinh CTA. |

## Chữ nhấn

Font Montserrat Black (900), chữ hoa (`brand/fonts/montserrat/`, OFL). Mờ ra trong khoảng 3 khung. Mỗi thẻ tối đa 1 cụm đỏ. Còn lại theo [accents](../rules/accents.md).
