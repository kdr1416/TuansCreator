# Hình minh hoạ và animation (footage-edit)

Áp dụng cho B-roll canvas (hình agent tự vẽ) và overlay `anim`. Chọn B-roll và nhịp: [broll](broll.md). Vị trí phụ đề trên hình vẽ: [captions](captions.md). Trường của `anim`: [edit-fields](../../docs/edit-fields.md).

## Chất lượng cần đạt

- Đẹp, trực quan, nhìn là hiểu: mỗi hình chỉ nói một ý, đúng ý bác sĩ đang nói.
- Chuyển động bám lời: phần nào được nhắc tới thì phần đó mới hiện hoặc đổi, không sớm hơn lời.
- Chuyển động mượt: có đà vào và đà ra, không rung lắc, không giật, không nhảy hình.
- Tỉ lệ cơ thể tự nhiên. Không phóng đại tình trạng (sa trễ, lệch, phồng) quá mức lời mô tả.
- Ít chữ: chỉ chú thích điều đang được nói; không đặt tiêu đề trên hình, chỗ đó dành cho chữ nhấn.
- Một ý kéo dài thì đổi góc nhìn hoặc sang bước mới, không để hình đứng yên (lint `BROLL_STATIC`).

## Cách vẽ

- Mỗi tập chọn một phong cách (Owner 11/12/2026; mặc định: {drawing.style}):
  - **A · bán thực**: ô da bo tròn, đổ bóng mềm, có thể cắt lớp mô.
  - **B · phẳng, dáng người** (mẫu: [1](../refs/broll-style-b-1.png), [2](../refs/broll-style-b-2.png)): đổ bóng mềm, dáng người mẫu, mặt rõ nét, mặc đồ tập ôm, ít nhãn.
- Hình cận (ô da, lớp mô, đường mổ) do agent tự vẽ bằng [`tools.frame_kit`](../../tools/frame_kit/__init__.py). Không vẽ tay dáng người bằng SVG.
- Gemini hoặc Google Flow: {drawing.ai_images}; dùng thì ghi nguồn (prompt, sha256, ngày) vào assets (Owner 12/12/2026).
- Nền: lưới vuông 108 px, nét 2 px màu xanh brand mờ 10% trên nền #F1F8F4, viền tối nhẹ. Không dùng sọc hay nền trắng trơn.
- Lớp nổi: đổ bóng màu da, bóng mềm. Không dùng khối 2.5D nghiêng.
- Nhãn "Hình minh hoạ" theo [STYLE](../STYLE.md). Hình giải phẫu nhìn là biết hình vẽ thì không cần; overlay `anim` hiện nhãn sẵn, tắt bằng `"label": false`.

## Duyệt trước khi làm chuyển động

Ảnh tĩnh hoàn chỉnh vào G2 (không gửi phác thảo thô) → bác sĩ duyệt hình học và chữ → làm chuyển động, giữ nguyên hình đã duyệt. Cảnh hoặc kiểu chuyển động mới: gửi một đoạn mẫu ngắn trước khi làm hết.

## Hai cách làm chuyển động

**1. Hiện từng bước từ hình tĩnh** (`tools.illustration_steps`), khi chỉ cần các phần lần lượt hiện ra:

- Phần chưa tới lượt thì ẩn, không vẽ lại; bước cuối trùng bản đã duyệt.
- Mỗi bước là một B-roll nối liền; bước sau cách lúc vào cảnh ≥ {drawing.step_sec} s (build chặn).
- Tiếng blip cho bước mới: [sfx](sfx.md).

**2. Cảnh động `anim`**, khi hình phải biến đổi (co lại, tụt xuống, nứt, khâu). Dùng lại cảnh có sẵn trước khi viết cảnh mới:

| `scene` | Góc nhìn | Kể được |
| --- | --- | --- |
| `breast` | Ngực cắt ngang nhìn bên | Bao xơ và co rút, túi quá to, tụt chân ngực, sung huyết, túi vỡ và gel thoát ra, bóc bao xơ, thử mô học, đi lại chân ngực, thay túi, đổi cỡ S/M/L |
| `torso` | Ngực nhìn thẳng | Thông khe, tụt thấp, to nhỏ không đều, khâu khoang dưới, tách khoang trên |
| `pectus` | Lồng ngực cắt ngang nhìn từ trên | Ngực lõm, một bên lõm sâu hơn, đặt hai túi như nhau thì bên nhô bên xẹp |
| `implant` | Túi nhìn bên | So sánh hai cỡ túi. Nhãn số viết cứng trong code: tập có số khác phải sửa code trước |
| `eyes` | Hai mắt | Độ mở, nếp mí, da chùng, đuôi mắt, cung mày, hốc mắt, chớp mắt, đo |

- Ý nghĩa từng tham số: chú thích ở type `…Params` đầu mỗi file trong `engines/remotion/src/anim/`. Chỉ mở file của cảnh đang dùng.
- `keys` là các mốc `t` (giây trên đoạn). Mỗi tham số chạy xong đúng lúc `t` rồi giữ; chuyển động dài `dur` giây (bỏ trống: chạy suốt từ mốc trước). Lấy `t` theo mốc từ trong transcript: chuyển động bắt đầu (`t − dur`) khi từ khoá được nói.
- `ease`: để trống là vào ra đều (mặc định); `out` cho vật tới nơi, `back` khi phồng ra, `snap` cho đổi trạng thái tức thời. `cam` {`x` `y` `z`} để dời khung nhìn vào chỗ đang nói.
- Viết cảnh mới: hàm trả SVG theo tham số, không `Math.random`; khung thẻ 940 × 930, nằm ở dải giữa khung hình (chữ nhấn ở trên, phụ đề ở dưới).
