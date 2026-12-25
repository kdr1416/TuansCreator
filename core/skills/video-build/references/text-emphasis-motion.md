# Chữ nhấn punchy — chọn motion theo cảm xúc

Đọc file này chỉ khi dựng hoặc sửa chữ nhấn (`type: "text"`) với style `footage-edit-punchy`. Luật vị trí, thời lượng, `say`: [accents](../../../../brand/rules/accents.md). Nghĩa từng `fx`, SFX và lint: [style](../../../../brand/styles/footage-edit-punchy.md). Trường và giới hạn: [edit-fields](../../../../docs/edit-fields.md).

## Cảm xúc → motion + `fx`

`fx` là lớp bổ trợ cùng cửa sổ thời gian với chữ. Mỗi chữ nhấn tối đa 1 `fx`, 1 SFX. Hai chữ nhấn kề nhau khác motion (trừ cặp `pairWith`).

| Ngữ khí câu nhấn | Motion | `fx` kèm |
|---|---|---|
| Mặc định, trung tính | `pop` | — |
| Từ đỏ tự có hình ảnh | `stone` / `warp` / `press` / `swell` | xem "Chữ diễn nghĩa" |
| Khẳng định dứt khoát, kết luận | `drop` | `shockwave` |
| Nhẹ nhàng, đồng cảm, giải thích | `reveal` | `warmglow` |
| Lật ý, phản bác ("nhưng…", "không phải…") | `snap` | — |
| Từ ngắn gây sốc, cảnh báo | `stamp` | `glitch` (+ `alert`) |
| Lo lắng | `drop` | `heartbeat` |
| Hy vọng | `pop` | `sunrays` |
| Con số then chốt ("12 năm") | `burst` | — |
| Tỉ lệ hài lòng ("98%") | `countup` (`lead` = nhãn) | `sunrays` |
| Từ khoá trong câu | `highlight` (một cụm `*…*`) | — |
| Từ khoá lặp phủ khung | `spam` | — |
| Lần đầu nêu tên sản phẩm | `sparkle` | — |
| Khen chung | `pop` | `stars` (`top` nếu chữ 2 dòng) |
| Khen cụ thể | `pop` + `mark: "check"` | `softring` |
| Cảm ơn | `reveal` | `warmglow` + `hearts` |
| Kết quả đẹp | `highlight` | `shine` |
| Đối chiếu sai/đúng | bất kỳ + `mark: "x"` / `"check"` | — |
| Trích lời khách | `type: "review"` | — |
| Không có chữ nhấn, cần nhịp | — | `punchzoom` (kết quả, câu chốt) hoặc `shake` (sốc, sợ), `say` vào chữ đó |

Số y khoa hiện thẳng giá trị cuối: không dùng `countup`. Lời khách ngoài footage bác sĩ gửi: Owner xác nhận quyền dùng trước khi dựng.

## Năm kiểu vào cả cụm

Phải nhìn khác nhau (Owner 06/12/2026). Đều nhận `lead` (vào trước 4 khung), `mark`, `split`.

- `pop`: nhô từ dưới (Y +60→0), blur 12→0 px, vượt ≤ 8%.
- `drop`: rơi nặng từ trên (Y −300→0, nhanh dần), nén dẹt khi chạm rồi bật lại.
- `reveal`: quét trái→phải kèm trượt ngang ngắn, không vượt, ~12 khung.
- `snap`: trượt từ phải (X +520→0), nghiêng −16°→0, vượt nhẹ rồi khựng, ~7 khung.
- `stamp`: đập từ 2,2× xuống, nghiêng −6°→0, rung 4 khung. Kèm ⚠ dễ rớt dòng giữa từ ghép: soát khung.

`split: "word"` cho từng từ vào cách nhau 3 khung, chỉ khi câu cần đếm nhịp. `oneLine: true` thu nhỏ chữ để cả cụm nằm 1 dòng khi ngắt 2 dòng làm rớt chữ.

## Chữ diễn nghĩa (Owner 24/12/2026, mẫu A)

Từng từ hiện đúng lúc nói, rồi cụm đỏ diễn nghĩa của nó:

| Motion | Nghĩa của từ đỏ | Chuyển động |
|---|---|---|
| `stone` | cứng, nặng ("cứng như *đá*") | Từ đỏ rất to rơi như tảng đá, chữ xanh bên trái nảy lên; kèm `fx: "shake"` có `say` là từ đỏ |
| `warp` | méo, lệch, không đều ("*biến dạng*") | Từng chữ cái cong vẹo, tiếp tục xê dịch nhẹ |
| `press` | xẹp, mất lực ("không có *phản lực*") | Cụm đỏ bị ép dẹt, không bật lại |
| `swell` | căng, đầy ("*căng cứng*") | Nét mảnh phồng dần thành đậm, rồi "thở" nhẹ |

- Dùng khi motion khớp nghĩa, khoảng 70% chữ nhấn trên footage; không ép cho đủ. Câu hỏi, từ không có hình ảnh và chữ trên B-roll dùng motion khác.
- Dạng `phần xanh *cụm đỏ*`. `stone`: 1–2 từ xanh + một từ đỏ ≤ 4 chữ cái. `size` mặc định 150; chỉnh `top` theo đầu người nói.

```json
{ "id": "O5", "type": "text", "segment": "E01", "text": "Cứng như *đá*", "motion": "stone",
  "say": "cứng như *đá*", "top": 160 }
```
