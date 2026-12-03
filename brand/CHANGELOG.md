# Changelog · EDOPI Health

## Chưa phát hành (29/11/2026) — style explainer 2.0

- Owner duyệt bản 2.0 (29/11/2026).
- Viết lại `styles/explainer.md`:
  - bảng tham số §2;
  - nguyên tắc;
  - luật có mã `EX-<NHÓM>-<số>`, mức Phải/Nên;
  - mục thêm/đổi luật.
- File style tự đủ, không còn "dùng chung footage-edit trừ…". Quy trình chuyển sang `core/profiles/explainer/PROFILE.md`.
- Luật mới, Owner duyệt qua tập `dj-suy-gian-tinh-mach` VI/EN:
  - mỗi tập chọn một ngôn ngữ hình phẳng hoặc 2.5D (`EX-VIS-1`; mã cũ `hai-hoa-no-2.5d` trỏ về đây);
  - mọi cảnh trên nền lưới sáng;
  - hình người và cơ thể hợp lý;
  - bản đồ phóng vùng liên quan, có Hoàng Sa và Trường Sa;
  - bằng chứng dùng ảnh chụp gốc;
  - mỗi cảnh một chỗ đỏ;
  - cụm đỏ không bị ngắt dòng;
  - lower-third theo bác sĩ duyệt;
  - kết không CTA;
  - âm đoạn không lấn cảnh bên;
  - bản địa hoá (`EX-LOC`).
- Token mới, chỉ thêm biến; giá trị lấy từ luật đã duyệt: `--focus`, `--focus-stroke`, `--caption-font`, `--caption-size`, `--caption-max-w`, `--stage-light`, `--grid-step`, `--grid-line`.

## Chưa phát hành (27/11/2026) — quy tắc style footage-edit

- `styles/explainer.md` SFX (Owner 28/11/2026, tập `dj-suy-gian-tinh-mach`): pop thưa, khoảng một nửa số thành phần mới; kick ở giọng −4 dB, mọi tiếng khác ở giọng −7 dB.
- Owner duyệt bộ quy tắc rút từ tập `cat-mi-han-quoc` (r1–r10). `styles/footage-edit.md` lên **approved**: phụ đề Bebas Neue Pro Bold 72px xanh viền trắng, chữ nhấn 2 tầng không hộp, lower-third, catalog motion r7 + chống nháy, nền minh hoạ lưới 108px + bóng màu da, B-roll giữ khung cuối ≥ 1s và nối liền khi khe footage < 2.5s, luật SFX, master −12 LUFS / ≤ −1 dBTP.
- `styles/explainer.md` thêm mục "Dùng chung với footage-edit": phụ đề, motion, nền, SFX cho tập explainer mới; `tai-kham` giữ nguyên. Engine explainer chưa hỗ trợ.
- Catalog motion footage-edit thêm (Owner duyệt sau demo canvas): B-roll `split`; chữ nhấn `marker`, `underline`, `stack` (≤ 3 từ, không số); lớp `annotation` vòng/mũi tên nét đỏ #D7261E. Chỉ dùng khi cảnh hợp. Loại: `zoomcut`, `blur`, `wipe`, `card`, `kenburns`, rút `iris`.
- `styles/explainer.md` thêm mục "Vòng khoanh và mũi tên" (Owner yêu cầu 27/11/2026, tập `dj-suy-gian-tinh-mach`): dùng khi lời gọi tên đúng một chỗ trên hình, bác sĩ duyệt vị trí; `circle` cho vùng, `arrow` cho chi tiết nhỏ/dài; tính là điểm nhấn của cảnh, không hai cảnh liền nhau, ~1 lần/20s và ≤ 4 lần mỗi tập. Catalog motion explainer cập nhật theo footage-edit.
- Thêm thư viện `assets/sfx/` (6 SFX chuẩn hoá + bản gốc, `sfx.csv` ghi tác giả, giấy phép, sha256). Mỗi tập vẫn đăng ký lại SFX trong `assets.csv`.
- `assets/sfx/sfx-tick.wav` thay bằng bản sạch (28/11/2026, Owner duyệt): bản chuẩn hoá cũ bị limiter ép đuôi thành tiếng rè ~70 ms; bản mới một tick 0,2 s, đỉnh −1 dBFS, sha256 mới trong `sfx.csv`. Tập `cat-mi-han-quoc` dùng bản sao riêng nên không đổi.

## Chưa phát hành (24/11/2026)

- `STYLE.md` chỉ giữ quy tắc chung; thêm `styles/explainer.md` (nhịp, đoạn giữ 0.8s, bố cục khối, cảnh mở đầu, hài hoà) và `styles/footage-edit.md` (candidate). Nội dung đã duyệt giữ nguyên, chỉ chuyển chỗ.
- Sửa tham chiếu cũ: `FACTS.md` → `claims.csv`, `manifest.json` → `assets.csv`.
- Thêm `components/footage-edit-tokens.css` (candidate; Owner duyệt hướng tách file 24/11/2026): token `--fe-*` cho lớp phủ footage-edit, nạp sau `edopi-tokens.css`, không ghi đè token gốc. Font nhấn Be Vietnam Pro 700/800 tự host ở `fonts/be-vietnam-pro/` (OFL 1.1, đủ bộ ký tự tiếng Việt, kiểm 26/11/2026); engine Remotion chưa nạp file này.

## 0.0.1

- Tạo bố cục hồ sơ brand. Chép nguyên byte style hiện có và bộ font Barlow cùng giấy phép đi kèm.
- `STYLE.md` và `tokens.json` ở trạng thái `candidate`. Hồ sơ tokens dẫn đến bảng màu S03 hiện có. Bộ tokens/components v0.1 vẫn chưa được thiết lập.
