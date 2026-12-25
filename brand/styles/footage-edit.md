# Style · footage-edit

Video edit từ footage quay sẵn: cắt ghép theo lời nói, có B-roll, icon động, chữ nhấn, phụ đề và hiệu ứng vừa phải. File này bổ sung cho [STYLE.md](../STYLE.md) và không nới luật dữ kiện, quyền dùng hay phụ đề. Quy trình ở [PROFILE](../../core/profiles/footage-edit/PROFILE.md).

Trạng thái: **approved** (Owner duyệt 27/11/2026, rút từ tập thử đầu tiên). Biến thể: [footage-edit-punchy](footage-edit-punchy.md).

## Luật theo miền

Mỗi luật chỉ ghi ở một nơi:

| Miền | File |
| --- | --- |
| Điểm cắt, nhịp, mốc từ | [cut-audio](../rules/cut-audio.md) |
| Phụ đề | [captions](../rules/captions.md) |
| Chữ nhấn, icon, lower-third | [accents](../rules/accents.md) |
| B-roll, hình minh hoạ | [broll](../rules/broll.md) |
| SFX, master âm | [sfx](../rules/sfx.md) |
| Quyền dùng, che riêng tư | [privacy](../rules/privacy.md) |

## Nhận diện

- Dùng chung token, bảng màu và vùng an toàn của Kit (`components/edopi-tokens.css`). Màu brand chỉ nằm trên lớp phủ.
- Không thêm filter lên footage. Chỉ chỉnh ngược màu khi đo được lệch màu.
- Lớp phủ không đè lên mặt hay miệng người nói.

## Motion và chuyển cảnh

Đây là bộ đã duyệt (engine Remotion). Các khoá dùng trong `edit.json` là `transIn`, `enter`, `motion`, `annotation`.

| Chỗ dùng | Hiệu ứng |
| --- | --- |
| Điểm cắt footage | `punch` (phóng nhanh), `whip` (dịch ±10%, phóng ≤ 1.25×, mờ ngang), `flash` (trắng, 1 lần mỗi điểm cắt) |
| B-roll vào | `iris`, `push`, `pop`, `split`, hoặc hoà hình 7 khung (`fadeIn`) |
| Chữ nhấn | `slam`, `pop`, `mask`, `marker`, `underline`, `stack`; style punchy thêm motion riêng ([text-emphasis-motion](../../core/skills/video-build/references/text-emphasis-motion.md)) |
| Đồ hoạ chỉ điểm | `annotation`: `circle` (vòng tự vẽ quanh `box`), `arrow` (mũi tên cong theo `path`); nét đỏ #D7261E |

- Dùng ease-out, không bounce hay overshoot kéo dài. Mỗi điểm cắt có tối đa 1 hiệu ứng.
- Chống nháy: tối đa 3 lần chớp mỗi giây, không chớp đỏ. Không cho B-roll mờ ra rồi flash ngay sau đó (tạo nhịp sáng–tối–sáng); thay vào đó cắt thẳng vào flash.
- Chỉ dùng motion khi cảnh hợp:
  - `split`: B-roll là dải phía trên (42% khung, viền amber), người nói vẫn thấy bên dưới. Dùng khi B-roll là footage thật cần xem cùng lúc với người nói. Không dùng cho hình minh hoạ vẽ cho khung dọc toàn màn.
  - `marker` (dải amber quét sau cụm nhấn) và `underline` (gạch chân tự vẽ): dùng cho cụm nhấn ngắn mô tả đặc điểm hay tình trạng.
  - `stack`: mỗi từ một dòng, cho cụm ≤ 3 từ. Không dùng cho số hay mốc thời gian (build chặn).
  - `annotation`: chỉ dùng khi có vật cụ thể để chỉ, theo `EX-FOC` của [explainer](explainer.md).
- Không dùng (Owner loại 27/11): chuyển cảnh `zoomcut`, `blur`, `wipe`; B-roll `card`, `kenburns`; rút B-roll bằng `iris`.
- Hiệu ứng mới chỉ vào catalog sau khi có demo ảnh tĩnh và Owner duyệt.

## Không dùng

CTA cuối video, dòng ghi nguồn nhỏ dưới chữ nhấn, filter màu, count-up ([ngoại lệ](../../core/rules/medical-release.md)), AI upscale.
