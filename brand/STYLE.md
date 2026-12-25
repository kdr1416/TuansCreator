# STYLE.md — quy tắc chung, video y khoa dọc 9:16, 1080×1920, 30fps

Áp dụng cho mọi thể loại. Quy tắc riêng theo profile (`episodes/<id>/episode.json` → `profile`):
[`styles/explainer.md`](styles/explainer.md) (mặc định) · [`styles/footage-edit.md`](styles/footage-edit.md).
Biến thể kế thừa chọn bằng `episode.json` → `style`: [`styles/footage-edit-punchy.md`](styles/footage-edit-punchy.md).
Luật theo miền (điểm cắt, phụ đề, chữ nhấn, B-roll, SFX, riêng tư): [`rules/`](rules/).

Thứ bậc khi mâu thuẫn:
1) dữ kiện và quyền sử dụng  >  2) design tokens + frame đã duyệt  >  3) style của profile
>  4) file này  >  5) skill ngoài (chỉ mượn ngữ pháp, không chép code hay màu).
Style của profile chỉ chỉnh bố cục, nhịp và motion; không nới luật dữ kiện, quyền, phụ đề.

Giọng điệu: điềm tĩnh, thông tin, không gây hoảng. Không nền đen đặc,
không sting, không rung, không nhạc kịch tính.

Motion chung: ease-out, 0.3–0.6s, không bounce/overshoot. Chữ vào bằng clip-reveal
hoặc fade-up. Component nhấn mạnh được phép vào dứt khoát có lực hơn (scale chắc tay
hoặc quét sáng toàn thẻ). Số đo hiện thẳng giá trị cuối bằng clip/mask reveal. KHÔNG count-up ([ngoại lệ](../core/rules/medical-release.md)).

Phụ đề: cứng, tối đa 2 dòng, hiện đúng lúc nói, mỗi thẻ ≥ 1,2s (mọi profile) — chi tiết
[`rules/captions.md`](rules/captions.md). Chữ nhấn xanh #1B8556 / cụm đỏ #D7261E viền trắng
— [`rules/accents.md`](rules/accents.md).

Dữ kiện: mọi số và câu thoại lấy từ `claims.csv`. Không viết mạnh hơn nguồn
("sạch", "100%", "giai đoạn sớm"). Điều chỉ có trong bài báo thì gán "Theo bài viết…".

Hình ảnh: chỉ dùng asset đã cleared trong `assets.csv` (nguồn, giấy phép, quyền riêng tư).
Không logo công ty khác, không cận cảnh người bệnh, không cảnh mổ kéo dài. Không AI upscale.
Ưu tiên ảnh/video thật đã được phép dùng; chỉ vẽ mô phỏng/sơ đồ khi thiếu tư liệu, ảnh
không đủ nét (phóng > 1.5×) hoặc cảnh nhạy cảm; ghi lý do trong `assets.csv`.

QA trước khi báo xong: 3–5s đầu rõ ý; chữ đọc được ở cỡ điện thoại thật;
xem ảnh tĩnh đầu/giữa/cuối mỗi đoạn; số hiển thị khớp `claims.csv`.

## Quy tắc đã duyệt (21–23/11/2026, Owner)

Giá trị cụ thể lấy từ token trong `components/edopi-tokens.css`; số dưới đây là mặc định, chỉnh trong khoảng nếu cần.

- **Chữ:** tiêu đề một cỡ chung (token `--headline-size`), chữ ≥ 28px, nhãn trên canvas ≥ 32px. Ngắt dòng có chủ đích, không để rớt một chữ.
- **Màu:** 60% xanh brand + trắng, 30% trung tính ấm (`--paper`, `--sand-*`, `--ink`), ≤ 10% một tông phụ (sky / aqua / lilac) + màu nhấn amber. Sắc đậm (`-700`, `--ink`) cho chữ, sắc vừa (`-500`) cho nét/icon. Hình cơ thể theo màu giải phẫu tự nhiên (`--skin-*`, `--gland-200`, `--fat-100`, `--implant-*`, `--lesion-600`), ảnh chẩn đoán hình ảnh theo thang xám (`--us-*`); đỏ tươi dùng khi có lý do.
- **Vùng an toàn:** nội dung chữ/đồ hoạ trong vùng an toàn (trên ~200px, hai bên 96–120px, mặc định 108px).
- **Hình thật:** ảnh/video thật là khối lớn nhất, có thể tràn mép ngang, ưu tiên đặt giữa; component khác giữ lề.
- **Chứng cứ:** phiếu/tài liệu thật chỉ dùng ở vài chỗ then chốt, khoanh đúng chỗ dữ kiện; phóng to ≤ 1.5× ảnh gốc, khung khoanh không đè chữ.
- **Nhãn:** không nhãn nguồn hay "ILLUSTRATION" trên hình; hình mô phỏng dễ bị hiểu là hồ sơ người bệnh giữ nhãn "Hình minh hoạ".
- **Tư liệu:** ưu tiên website của Owner → kho có giấy phép → hình tự dựng. File mới vào `source/media/inbox/` kèm ghi chú (cảnh, nguồn, giấy phép, mức nhạy cảm), xoá metadata trước khi dùng; dùng lại một video thì lấy đoạn/khung khác.
- **Điểm cắt tiếng (mọi profile):** [`rules/cut-audio.md`](rules/cut-audio.md).
