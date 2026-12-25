# Style · footage-edit-punchy

Style này kế thừa [footage-edit](footage-edit.md): mọi luật ở đó và trong `brand/rules/` vẫn áp dụng, trừ những điểm ghi dưới đây. Style không nới luật dữ kiện, quyền dùng hay chống nháy.

Trạng thái: **approved** (Owner 09/12/2026; các điểm nới được cho phép 03/12/2026, demo r2 duyệt 03/12/2026).

Chọn style cho tập trong `episode.json`: `"profile": "footage-edit", "style": "footage-edit-punchy"`. Ngưỡng lint được nới và danh sách hiệu ứng nằm ở [`footage-edit-punchy.json`](../../core/profiles/footage-edit/styles/footage-edit-punchy.json).

Nhận diện: chữ nhấn dày, nhịp nhanh. Mỗi hiệu ứng mạnh phải gắn với một nghĩa cụ thể, không gắn cho có.

## Điểm nới so với footage-edit

| Luật footage-edit | Ở style này |
| --- | --- |
| Không filter lên footage | Được dùng filter trong khung thời gian của một hiệu ứng (catalog dưới). Không chỉnh màu cố định cho cả tập. |
| Không chớp đỏ | Được chớp đỏ nhẹ: lớp phủ đỏ có độ đục ≤ 0,35, không đổi toàn khung sang đỏ. |
| Không bounce/overshoot kéo dài | Pop được vượt ≤ 8% rồi về đúng cỡ trong ≤ 8 khung. |
| Mật độ chữ nhấn (`TEXT_OVERLAY_DENSITY`) | Ưu tiên chữ nhấn dày; ngưỡng lint được nới trong json. Các chữ nhấn không chồng lên nhau. |
| Không CTA cuối video | Owner tự chèn CTA bên ngoài pipeline. Build không tự sinh CTA. |

B-roll `card` vẫn không dùng. Ảnh sản phẩm phải là ảnh thật đã cleared, đặt nổi trên footage (`enter: "float"`) hoặc làm B-roll toàn khung.

## Chữ nhấn

Các luật chung ở [accents](../rules/accents.md). Riêng style này:

- Font Montserrat Black (900), chữ hoa (`brand/fonts/montserrat/`, OFL).
- Chọn motion vào theo ngữ khí: `pop` (mặc định), `drop`, `reveal`, `stamp`, `snap`. Từ đỏ tự có hình ảnh (cứng, méo, xẹp, căng) thì dùng chữ diễn nghĩa, khoảng 70% chữ nhấn, chỗ nào hợp (Owner 24/12/2026). Bảng chọn ở [text-emphasis-motion](../../core/skills/video-build/references/text-emphasis-motion.md).
- Chữ nhấn mờ ra trong khoảng 3 khung. Mỗi thẻ có tối đa 1 cụm đỏ.

## Catalog hiệu ứng

| Hiệu ứng | Khoá | Nghĩa (lúc được dùng) |
| --- | --- | --- |
| Trắng đen theo câu | `fx: "mono"` | Nguy cơ, biến chứng; tối đa 1 câu (~3 s), 1 lần mỗi video |
| Âm bản nháy 2 lần | `fx: "invert"` | Chỉ cho khoảnh khắc gây sốc trên footage; 1 lần mỗi video; Owner duyệt riêng từng tập |
| Viền đỏ + biểu tượng ⚠ | `fx: "alert"` | Cảnh báo, "phải cẩn thận" |
| Tia tốc độ từ mép khung | `fx: "speedlines"` | Câu phủ định, phản bác; chạy cùng chữ nhấn 2–5 s |
| Zoom nhẹ 1,08× vào người nói, giữ tới hết đoạn | `fx: "punchzoom"` | Kết quả, câu chốt; đặt `say` vào chữ then chốt; planner kéo tới cuối đoạn, sang đoạn mới về 1× (Owner 12/12/2026) |
| Rung khung tắt dần (~10 khung) | `fx: "shake"` | Sốc, sợ, bất ngờ; ~0,5 s |
| Huy hiệu ❌ / ✔ cạnh chữ (❌ gạch ngang chữ) | `mark: "x" \| "check"` | Sai / đúng, nên / không nên |
| Lấp lánh quanh tên | `motion: "sparkle"` | Lần đầu nêu tên sản phẩm |
| Số lớn + tia nổ, đơn vị trong nhãn đỏ | `motion: "burst"` | Một con số hay thông số then chốt |
| Chữ diễn nghĩa: rơi như đá / cong vẹo / bị ép dẹt / phồng lên | `motion: "stone"` / `"warp"` / `"press"` / `"swell"` | Từ đỏ nghĩa là cứng, nặng / méo, lệch / xẹp, mất lực / căng, đầy |
| Lặp chữ phủ khung | `motion: "spam"` | Cụm từ khoá rất ngắn; ≤ 1,5 s, 1 lần mỗi tập |
| Nhiễu RGB 5 khung | `fx: "glitch"` | Sốc, cảnh báo (kèm `stamp` + `alert`) |
| Sóng xung kích lan ra | `fx: "shockwave"` | Khẳng định dứt khoát (kèm `drop`) |
| Ánh sáng ấm + bụi bay | `fx: "warmglow"` | Đồng cảm, trấn an (kèm `reveal`) |
| Tia nắng quay + lấp lánh | `fx: "sunrays"` | Hy vọng, kết quả tốt, số liệu hài lòng |
| Vignette nhịp tim + khung co nhẹ | `fx: "heartbeat"` | Lo lắng, sợ đau |
| Tách RGB thật trên footage, giật rồi dịu | `fx: "chroma"` | Sốc, cảnh báo (kèm `alert`, `shake`); ~1 s |
| Viền điện ảnh + giảm màu + tối góc | `fx: "cinebars"` | Câu trầm, nghiêm túc; cả đoạn ~2–4 s |
| Lao máy vào, nhoè chuyển động toả tâm | `fx: "dolly"` | Căng, dồn nén; ~1 s |
| Nhìn đôi, vệt mờ và lệch màu | `fx: "ghost"` | Méo, lệch, hoang mang; 1–2 s |
| Mất nét rồi bắt nét (bokeh ống kính) | `fx: "focuspull"` | Nghi vấn tới lúc rõ; ~1 s, nét đúng từ khoá |
| Làm mờ, tối quanh một vùng (`box` [x, y, rộng, cao] % giữ nét) | `fx: "spotlight"` | Chỉ ra nguyên nhân, dồn vào người nói; ~1,5 s |
| Rò sáng phim màu ấm | `fx: "lightleak"` | Câu kết, nhẹ nhõm; 2–3 s |
| Tia sáng quét qua chữ | `fx: "shine"` | Kết quả đẹp |
| Vòng sáng mềm | `fx: "softring"` | Khen cụ thể, kèm `mark: "check"` |
| Tim bay lên | `fx: "hearts"` | Lời cảm ơn bác sĩ |
| 5 sao bật lần lượt, ngay dưới chữ nhấn (`top` = y của sao, mặc định 450; chữ 2 dòng ~550) | `fx: "stars"` | Khen chung, mức hài lòng |
| Marker vàng quét dưới một cụm `*…*` | `motion: "highlight"` | Từ khoá trong câu |
| Số đếm 0→N + vòng tiến độ (`text: "98%"`, `lead` = nhãn) | `motion: "countup"` | Chỉ tỉ lệ hài lòng; số y khoa hiện thẳng giá trị cuối |
| Thẻ trích lời khách (ngoặc kép, sao, tên) | `type: "review"` (`text` = lời, `name`) | Lời khen đã có quyền dùng; không chạy trên B-roll |
| Ảnh sản phẩm tách nền nổi | `enter: "float"` | Khi nêu sản phẩm; cần PNG tách nền |
| B-roll ngang trên nền mờ | `fill: "blur"` | Footage 16:9 đặt trong khung dọc |

- `dolly`, `ghost`, `focuspull`, `spotlight`, `lightleak`: Owner duyệt 25/12/2026.
- Chống nháy: tổng flash, invert và chớp đỏ tối đa 3 lần mỗi giây.
- `invert` chỉ bật cho từng tập (Owner 04/12/2026): thêm mục `overrides` trong `episode.json` với `rule: "brand:styles/footage-edit-punchy:invert"`, lý do và người duyệt.
- `mono`, `invert` và `alert` không trùng nhau và không trùng flash ở cùng một khung.
- `punchzoom`, `shake`, `heartbeat`, `dolly`, `ghost`, `focuspull`, `spotlight` (đổi khung) không trùng nhau; `warmglow`, `sunrays`, `heartbeat`, `hearts`, `lightleak` (ánh sáng nền) mỗi lúc chỉ một. `glitch` tính vào giới hạn nháy.
- Hiệu ứng khung (`fx`), chữ `burst`, `stamp`, `spam`, `countup` và thẻ `review` chỉ chạy trên footage, không chạy trong B-roll, và cách B-roll ≥ 1,5 s (Owner 03/12/2026).

## SFX mặc định

Luật chung ở [sfx](../rules/sfx.md).

| Hiệu ứng | SFX | Nhóm |
| --- | --- | --- |
| `transIn: "flash"` | `sfx-shimmer` | chuyển cảnh |
| `transIn: "punch"` | `sfx-kick` | impact (mốc độ to) |
| `transIn: "whip"` | `sfx-whoosh` | chuyển cảnh |
| `enter: "iris"` / `"push"` | `sfx-swoosh` | chuyển cảnh |
| `motion: "pop"`, B-roll vào | `sfx-pop` | UI |
| `fx: "alert"` | `sfx-alert` | chuyển cảnh |
| `mark: "check"` | `sfx-chime` | UI |
| `motion: "burst"` / `"sparkle"` | `sfx-reveal` | chuyển cảnh |
| `mark: "x"`, `fx: "speedlines"` | `sfx-wrong` | impact |
| `fx: "punchzoom"` | `sfx-zoom` (SFX17, tự tổng hợp) | chuyển cảnh |
| `fx: "shake"` | `sfx-rumble` (tự tổng hợp, chờ vào thư viện brand) | impact |
| `fx: "sunrays"`, số liệu hài lòng | `sfx-glimmer` (SFX16, tự tổng hợp) | chuyển cảnh (−8…−5 dB) |
| `fx: "glitch"` + `stamp` | `sfx-alert-bass` | impact |
| `fx: "shockwave"`, `fx: "heartbeat"` | `sfx-kick` | impact |
| `fx: "warmglow"`, `motion: "countup"` | `sfx-reveal` / `sfx-reveal-bass` | chuyển cảnh |
| `fx: "hearts"`, `fx: "shine"` | `sfx-shimmer` | chuyển cảnh |
| `fx: "stars"`, `fx: "softring"` | `sfx-chime` | UI |
| `fx: "spotlight"` | `sfx-swoosh-short` | chuyển cảnh |
| `fx: "lightleak"` | `sfx-glimmer` | chuyển cảnh |
| `fx: "dolly"` / `"ghost"` / `"focuspull"` | dùng chung SFX của chữ nhấn đi kèm | |
| `motion: "highlight"`, `type: "review"` | `sfx-pop` | UI |
| `motion: "stone"` (kèm `shake`: chỉ 1 SFX này) | `sfx-kick` | impact |
| `motion: "warp"` | `sfx-reveal-bass` | chuyển cảnh |
| `motion: "press"` / `"swell"` | `sfx-pop` | UI |
| `annotation`, thành phần nhỏ trên B-roll | `sfx-blip` (âm lượng ≤ 0,5) | UI |

## Lint của style

Chặn: `FX_IN_BROLL`, `FX_ONCE` (`mono`, `invert`, `spam`), `FX_OVERLAP` (chồng nhau hoặc chồng flash ở điểm cắt), `FLICKER_RATE`, `FX_OPT_IN` (`invert` thiếu override), `STYLE_EFFECT`. Cảnh báo: `FX_LENGTH` (`mono` > 3,5 s, `spam` > 1,5 s), `FX_BROLL_GAP`.
