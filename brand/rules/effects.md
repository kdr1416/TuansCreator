# Hiệu ứng video (footage-edit)

Đọc khi thêm hoặc sửa chuyển cảnh, cách B-roll vào, vòng khoanh/mũi tên và hiệu ứng trên footage. Chuyển động của chữ: [text-emphasis-motion](../../core/skills/video-build/references/text-emphasis-motion.md). Độ dài, số lần, nhóm không được trùng nhau: [edit-fields](../../docs/edit-fields.md), lint tự chặn. Mức to của SFX: [sfx](sfx.md).

## Chọn hiệu ứng

- Hiệu ứng mạnh phải gắn với nghĩa của câu đang nói, không gắn cho có. Hướng Owner thích: kiểu ống kính, ánh sáng, cảm xúc trung bình tới hơi mạnh.
- Mỗi điểm cắt tối đa 1 hiệu ứng. Ease-out, không bounce hay overshoot kéo dài.
- Chống nháy tính chung flash, `invert`, `glitch` và chớp đỏ. B-roll mờ ra rồi flash ngay tạo nhịp sáng–tối–sáng: cắt thẳng vào flash.
- `fx` chỉ chạy trên footage, cách B-roll ≥ 1,5 s (Owner 03/12/2026).
- `invert` bật theo từng tập (Owner 04/12/2026): `overrides` trong `episode.json` với `rule: "brand:styles/footage-edit-punchy:invert"`, lý do, người duyệt.
- Hiệu ứng mới: demo ảnh tĩnh, Owner duyệt, rồi mới thêm vào bảng dưới.

## Mọi tập footage-edit

| Khoá | Hình | SFX |
| --- | --- | --- |
| `transIn: "punch"` | Phóng nhanh ở điểm cắt | `sfx-kick` |
| `transIn: "whip"` | Dịch ±10%, phóng ≤ 1,25×, mờ ngang | `sfx-whoosh` |
| `transIn: "flash"` | Chớp trắng, 1 lần mỗi điểm cắt | `sfx-shimmer` |
| `enter: "iris"` / `"push"` | B-roll mở tròn / đẩy vào | `sfx-swoosh` |
| `enter: "pop"`, `fadeIn` 7 khung | B-roll nảy vào / hoà hình | `sfx-pop` |
| `enter: "split"` | B-roll là dải trên 42% khung, viền amber, vẫn thấy người nói. Chỉ cho footage thật cần xem cùng lúc; không cho hình vẽ dọc toàn màn | `sfx-pop` |
| `annotation`: `circle` / `arrow` | Vòng tự vẽ quanh `box` / mũi tên cong theo `path`, nét đỏ #D7261E. Chỉ khi có vật cụ thể để chỉ (`EX-FOC`, [explainer](../styles/explainer.md)) | `sfx-blip` |

## Thêm ở style punchy

| Khoá | Hình | Nghĩa lúc dùng | SFX |
| --- | --- | --- | --- |
| `mono` | Trắng đen theo câu | Nguy cơ, biến chứng | — |
| `invert` | Âm bản nháy 2 lần | Khoảnh khắc gây sốc | — |
| `alert` | Viền đỏ + ⚠ | Cảnh báo, "phải cẩn thận" | `sfx-alert` |
| `glitch` | Nhiễu RGB 5 khung | Sốc, cảnh báo (kèm `stamp` + `alert`) | `sfx-alert-bass` |
| `chroma` | Tách RGB trên footage, giật rồi dịu, ~1 s | Sốc, cảnh báo (kèm `alert`, `shake`) | — |
| `shake` | Rung tắt dần, ~0,5 s | Sốc, sợ, bất ngờ | `sfx-rumble` (tự tổng hợp, chờ vào thư viện brand) |
| `speedlines` | Tia tốc độ từ mép khung | Phủ định, phản bác; chạy cùng chữ nhấn | `sfx-wrong` |
| `punchzoom` | Zoom nhẹ 1,08× vào người nói, giữ tới hết đoạn | Kết quả, câu chốt; `say` vào chữ then chốt (Owner 12/12/2026) | `sfx-zoom` |
| `shockwave` | Sóng xung kích lan ra | Khẳng định dứt khoát (kèm `drop`) | `sfx-kick` |
| `heartbeat` | Vignette nhịp tim, khung co nhẹ | Lo lắng, sợ đau | `sfx-kick` |
| `dolly` | Lao máy vào, nhoè toả tâm, ~1 s | Căng, dồn nén | theo chữ nhấn đi kèm |
| `ghost` | Nhìn đôi, vệt mờ, lệch màu, 1–2 s | Méo, lệch, hoang mang | theo chữ nhấn đi kèm |
| `focuspull` | Mất nét rồi bắt nét, ~1 s | Nghi vấn tới lúc rõ; nét đúng từ khoá | theo chữ nhấn đi kèm |
| `spotlight` | Mờ, tối quanh vùng `box` giữ nét, ~1,5 s | Chỉ ra nguyên nhân, dồn vào người nói | `sfx-swoosh-short` |
| `cinebars` | Viền điện ảnh, giảm màu, tối góc, 2–4 s | Câu trầm, nghiêm túc; cả đoạn | — |
| `warmglow` | Ánh sáng ấm + bụi bay | Đồng cảm, trấn an (kèm `reveal`) | `sfx-reveal` / `sfx-reveal-bass` |
| `lightleak` | Rò sáng phim màu ấm, 2–3 s | Câu kết, nhẹ nhõm | `sfx-glimmer` |
| `sunrays` | Tia nắng quay + lấp lánh | Hy vọng, kết quả tốt, số liệu hài lòng | `sfx-glimmer` |
| `shine` | Tia sáng quét qua chữ | Kết quả đẹp | `sfx-shimmer` |
| `softring` | Vòng sáng mềm | Khen cụ thể (kèm `mark: "check"`) | `sfx-chime` |
| `stars` | 5 sao bật lần lượt dưới chữ nhấn (`top` 450; chữ 2 dòng ~550) | Khen chung, mức hài lòng | `sfx-chime` |
| `hearts` | Tim bay lên | Cảm ơn bác sĩ | `sfx-shimmer` |
| `enter: "float"` | Ảnh sản phẩm tách nền (PNG) nổi trên footage | Khi nêu sản phẩm; ảnh thật đã cleared | `sfx-pop` |
| `fill: "blur"` | B-roll ngang trên nền mờ | Footage 16:9 trong khung dọc | — |

Tên không ghi khoá phía trước là giá trị của `fx`.

## Không dùng

- Owner đã loại: chuyển cảnh `zoomcut`, `blur`, `wipe`; B-roll `card`, `kenburns`, rút bằng `iris`; `fx` `bloom`, `splitcut`.
- Engine còn `transIn` `glide`, `sway` và `cine` cho tập cũ; chưa vào bộ duyệt chung, chỉ dùng khi Owner chọn cho tập đó.
