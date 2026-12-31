# Style · explainer

| | |
| --- | --- |
| Phiên bản | **2.0 approved** (Owner duyệt 29/11/2026), rút từ một tập hai bản VI, EN |
| Áp dụng | Tập explainer mới. Tập đã giao giữ bản đã duyệt lúc giao (`tai-kham` theo v1) |
| Phạm vi | Hình, chữ, motion, âm thanh. Quy trình và lệnh: [PROFILE](../../core/profiles/explainer/PROFILE.md) |
| Thứ bậc | Dữ kiện và quyền > token + frame đã duyệt > file này > [STYLE.md](../STYLE.md) |

## 1. Cách đọc

- Mỗi luật có mã `EX-<NHÓM>-<số>`. **Phải** là luật cứng: vi phạm thì sửa hoặc ghi override. **Nên** là mặc định: được lệch khi cảnh cần, ghi lý do trong `decisions.md`.
- Giá trị nằm ở §2 hoặc trong token. Luật chỉ gọi tên tham số (`hold`, `gap`…), không chép số.
- Ngoại lệ của tập đặt trong `episode.json` → `overrides`, kèm `rule: "brand:styles/explainer:<mã>"`, lý do và người duyệt.

## 2. Tham số

| Tên | Giá trị | Token hoặc nguồn |
| --- | --- | --- |
| `frame` | 1080×1920, 30 fps | STYLE.md |
| `scene` | {explainer.scene_sec} s mỗi cảnh | |
| `lead` | {explainer.lead_sec} s trước câu đầu của cảnh | |
| `hold` | {explainer.hold_sec} s (cho phép 0.8–1.2 s) | |
| `media-h` | 40–70% chiều cao khung | |
| `gap` | khoảng giữa các khối và với phụ đề | `--block-gap` |
| `safe` | vùng an toàn | `--safe-*` |
| `caption` | font, cỡ, rộng, đáy | `--caption-font` `--caption-size` `--caption-max-w` `--caption-bottom` |
| `focus` | màu đỏ nhấn duy nhất | `--focus` |
| `stroke` | nét vòng khoanh và mũi tên; vẽ trong 14 khung | `--focus-stroke` |
| `stage` | nền sáng và lưới vuông (`--primary` 10%) | `--stage-light` `--grid-step` `--grid-line` |
| `reveal` | 12–18 khung; fade-up ≤ 24px; camera ≤ 12px | |
| `red-rate` | khoảng 1 cụm đỏ trên phụ đề mỗi {explainer.red_every_sec} s | |
| `ring-rate` | ≤ 1 lần mỗi 20 s và ≤ {explainer.ring_max} lần mỗi tập (70–120 s) | |
| `flash-max` | ≤ 3 lần chớp mỗi giây | |
| `sfx-gap` | ≥ {lint.sfx_min_gap_sec} s giữa hai tiếng | |
| `sfx-level` | kick: giọng {explainer.kick_db} dB; mọi tiếng khác: giọng {explainer.sfx_db} dB | |
| `pop-rate` | khoảng {explainer.pop_rate} số thành phần mới | |
| `master` | {master.lufs} LUFS, ≤ {master.peak_db} dBTP, LRA ≤ 4 LU | |

## 3. Nguyên tắc

1. **Một cảnh, một ý, một điểm nhìn.** Mọi thứ trên khung phục vụ đúng câu đang đọc.
2. **Hình đúng trước, đẹp sau.** Hình minh hoạ phải đúng giải phẫu, vật lý và địa lý. Bằng chứng thật giữ nguyên gốc.
3. **Một ngôn ngữ hình cho cả tập.**
4. **Chữ đỏ hiếm nên có giá trị.** Điểm nhấn là ngân sách, không phải trang trí.
5. **Khung cuối đứng yên.** Mọi chuyển động dừng trước đoạn giữ, để cắt và scrub không lỗi.

## 4. Nhịp và thời gian · `EX-TIM`

- **EX-TIM-1 (Phải).** Cảnh cắt theo lời đọc, dài `scene`. Âm của cảnh bắt đầu `lead` trước câu đầu và kết thúc `hold` sau câu cuối. Không lấn âm của cảnh bên cạnh.
- **EX-TIM-2 (Phải).** Mỗi phần tử hiện đúng lúc lời nhắc tới nó. Trước mốc đó phần tử ẩn hẳn.
- **EX-TIM-3 (Phải).** Đoạn giữ đứng yên hoàn toàn: khung đầu đoạn giữ trùng khung cuối của cảnh.
- **EX-TIM-4 (Nên).** Cảnh thuần chữ, chuyển ý hoặc nhấn số được dùng làm nhịp nghỉ giữa các cảnh nhiều hình.

## 5. Bố cục · `EX-LAY`

- **EX-LAY-1 (Phải).** Chữ và đồ hoạ nằm trong `safe`. Các khối cách nhau `gap` và cách phụ đề `gap`. Nhóm khối dồn về phía phụ đề; khoảng thừa để ở phía trên.
- **EX-LAY-2 (Nên).** Cảnh có ảnh, clip hoặc minh hoạ: vùng hình chiếm `media-h`, hoặc tràn khung kèm gradient nhẹ đỡ chữ. Chữ trên màn hình không quá 2 dòng.
- **EX-LAY-3 (Phải).** Canvas giữ đúng tỉ lệ vẽ. Nhãn không chen vào hình.
- **EX-LAY-4 (Nên).** Không lặp một kiểu bố cục ở quá hai cảnh liền nhau.

## 6. Ngôn ngữ hình · `EX-VIS`

- **EX-VIS-1 (Phải).** Mỗi tập chọn một ngôn ngữ hình, phẳng hoặc 2.5D, và duyệt qua frame xem trước trước khi làm chuyển động. Không trộn khối 2.5D cạnh sơ đồ phẳng trong cùng tập.
  - Mã cũ `hai-hoa-no-2.5d` trỏ về luật này. Ghi trong `episode.json` cũ vẫn đúng: tập đó chọn 2.5D.
- **EX-VIS-2 (Phải).** Mọi cảnh, kể cả cảnh ảnh thật, đặt trên nền `stage`. Lớp nổi dùng bóng mềm theo màu da hoặc màu brand, không dùng bóng đen.
- **EX-VIS-3 (Phải).** Hình người và cơ thể phải hợp lý:
  - lớp trước và sau đúng chiều sâu;
  - người ngồi phải có chỗ ngồi;
  - giải phẫu theo nguồn, và bác sĩ duyệt hình học trước khi dựng.
- **EX-VIS-4 (Phải).** Bản đồ chỉ phóng tới vùng liên quan, không vẽ cả địa cầu khi không cần. Bản đồ có Việt Nam phải thể hiện Hoàng Sa và Trường Sa, và được duyệt pháp lý.
- **EX-VIS-5 (Nên).** Màu theo STYLE.md: brand chiếm phần lớn, trung tính ấm là phần nền, tông phụ ít. Hình cơ thể dùng `--skin-*`; ảnh y khoa dùng `--us-*`.

## 7. Tư liệu thật và chứng cứ · `EX-EVD`

- **EX-EVD-1 (Phải).** Bằng chứng thật như đánh giá, phiếu khám hay bài báo dùng ảnh chụp gốc: không cắt mất ngữ cảnh, giữ giao diện gốc và tên tài khoản. Không dựng lại bằng HTML.
- **EX-EVD-2 (Nên).** Ảnh thật là khối lớn nhất của cảnh; được tràn mép ngang. Phóng tối đa 1.5×; ảnh không đủ nét thì đổi sang minh hoạ.
- **EX-EVD-3 (Phải).** Hình mô phỏng dễ bị hiểu là hồ sơ người bệnh phải gắn nhãn "Hình minh hoạ" (bản EN: "Illustration").

## 8. Phụ đề và chữ · `EX-TXT`

- **EX-TXT-1 (Phải).** Phụ đề dùng `caption`: chữ `--primary` viền trắng, không nền, tối đa 2 dòng, cân dòng.
  - Thời lượng và vị trí theo STYLE.md.
  - Đo mọi thẻ trước khi giao. Thẻ ra 3 dòng thì tách tại mốc từ của lời đọc.
- **EX-TXT-2 (Phải).** Phụ đề là câu trọn nghĩa, khớp từng chữ với lời đọc. Chỉ bỏ từ đệm và từ lặp do nói vấp. Không có thẻ chỉ một chữ.
- **EX-TXT-3 (Phải).** Chỉ cụm then chốt, đánh dấu `*sao*`, được tô `focus`, theo `red-rate`. Cụm đỏ không bị ngắt sang dòng khác. Không tô đỏ cả thẻ.
- **EX-TXT-4 (Nên).** Không lặp nguyên văn chữ nhấn lớn trong phụ đề. Tiêu đề dùng `--headline-size`.
- **EX-TXT-5 (Phải).** Lower-third ghi học vị và chức danh đúng như bác sĩ duyệt.

## 9. Điểm nhấn · `EX-FOC`

Điểm nhấn gồm: cụm đỏ trên phụ đề, vòng khoanh, mũi tên, mũi tên đồ hoạ màu đỏ, chữ nhấn, zoom nhấn.

- **EX-FOC-1 (Phải).** Mỗi cảnh có tối đa một điểm nhấn, và tối đa một chỗ màu `focus` hiện cùng lúc.
- **EX-FOC-2 (Phải).** Chỉ khoanh hoặc chỉ mũi tên khi:
  - lời đang gọi tên đúng một chỗ nhìn thấy được trên hình;
  - người xem không tự thấy chỗ đó trong 1 s;
  - vị trí đúng điều nguồn hoặc bác sĩ nói, và bác sĩ duyệt vị trí trên ảnh y khoa.

  Không dùng để trang trí hay lấp cảnh trống.
- **EX-FOC-3 (Nên).** Chọn kiểu:
  - `circle` cho một vùng. Vòng nằm ngoài mép vùng và không đè lên chi tiết.
  - `arrow` cho chi tiết nhỏ hoặc dài. Đuôi đặt ở chỗ trống, đầu dừng sát chi tiết.
  - Cả hai dùng nét `stroke`, màu `focus`.
- **EX-FOC-4 (Phải).** Không dùng ở hai cảnh liền nhau, và tuân theo `ring-rate`. Vòng khoanh thẻ chứng cứ cũng tính vào giới hạn này.
- **EX-FOC-5 (Phải).** Bắt đầu vẽ đúng từ khoá trong lời và vẽ xong trước `hold`. Nếu ảnh đang phóng, chờ phóng dừng rồi mới vẽ. Không đè mặt người, chữ, logo hay phụ đề.

## 10. Motion · `EX-MOT`

Chỉ dùng hiệu ứng trong catalog; tên là khái niệm chung, engine tự cài.

| Chỗ dùng | Hiệu ứng |
| --- | --- |
| Ranh giới cảnh | {fx.cut} |
| Ảnh, clip, minh hoạ vào | {fx.enter} |
| Chữ nhấn | {fx.accent} |
| Chỉ điểm | {fx.point} (theo §9) |
| Hình phức tạp | tách lớp, hiện theo bước của lời đọc |

- **EX-MOT-1 (Phải).** Dùng ease-out trong khoảng `reveal`. Không bounce kéo dài, không vòng lặp, không nhấp nháy, không hạt trôi, không count-up.
- **EX-MOT-2 (Phải).** Hiệu ứng ranh giới chạy ở đầu cảnh sau, không phá đoạn giữ của cảnh trước. Mỗi ranh giới tối đa một hiệu ứng.
- **EX-MOT-3 (Phải).** Chống nháy theo `flash-max`; không chớp đỏ; không có nhịp sáng–tối–sáng.
- **EX-MOT-4 (Nên).** Hình nhiều bước, như cơ chế hay thủ thuật, tách thành lớp và hiện theo đúng câu đọc. Không hiện cả hình rồi mới khoanh.
- **EX-MOT-5 (Phải).** Chuyển động tất định: cùng một khung luôn ra cùng một ảnh. Không dùng ngẫu nhiên lúc chạy.

## 11. Âm thanh · `EX-AUD`

- **EX-AUD-1 (Phải).** SFX lấy từ thư viện brand và đăng ký lại trong `assets.csv` của tập.
- **EX-AUD-2 (Phải).** Hai tiếng cách nhau ít nhất `sfx-gap`. Khi phải lọc, giữ theo thứ tự: chữ nhấn chính > hình vào > thành phần mới.
- **EX-AUD-3 (Phải).** Căn đỉnh âm vào khung chạm của hiệu ứng.
  - Có tiếng khi thành phần mới hiện; không có tiếng lúc rút ra.
  - `pop` theo `pop-rate`. Bỏ pop trước ở tiêu đề, dòng dẫn và chữ ngay trước một kick.
- **EX-AUD-4 (Phải).** Mức SFX theo `sfx-level`; bản xuất theo `master`.

## 12. Mở đầu và kết · `EX-OPN`

- **EX-OPN-1 (Nên).** Hook 3–5 s đầu dùng hình thật nếu có, và đặt hiệu ứng nhấn đúng câu hook. Cảnh mở đầu được chia hai khung: bối cảnh cùng tiêu đề, rồi sự kiện chính.
- **EX-OPN-2 (Phải).** Kết bằng thông điệp chính và logo thương hiệu đã duyệt. Không CTA, trừ khi Owner yêu cầu cho từng tập.

## 13. Bản địa hoá · `EX-LOC`

- **EX-LOC-1 (Phải).** Bản ngôn ngữ khác là một tập riêng, nhân bản từ tập gốc.
  - Giữ nguyên bố cục, ngôn ngữ hình và motion đã duyệt.
  - Chỉ đổi chữ, phụ đề, giọng đọc, và nhãn trên ảnh nếu có quyền đổi.
- **EX-LOC-2 (Phải).** Mọi mốc thời gian tính lại theo giọng đọc mới, kể cả cue, phụ đề và SFX. Không kéo giãn mốc cũ.
- **EX-LOC-3 (Nên).** Tổng thời lượng được vượt mục tiêu nếu lời đọc cần tự nhiên. Ghi override kèm người duyệt.

## 14. Thêm hoặc đổi luật

1. Luật mới chỉ được thêm khi Owner đã duyệt trên một tập thật. Hiệu ứng mới cần demo ảnh tĩnh.
2. Đặt luật vào đúng nhóm, lấy số kế tiếp. Không đánh lại số cũ. Luật bỏ thì giữ dòng `~~EX-…~~ (bỏ, lý do)`.
3. Giá trị mới vào §2 hoặc token. Không viết số vào câu luật.
4. Nhóm mới phải có mã riêng, ví dụ `EX-DAT` cho biểu đồ.
5. Tăng phiên bản: thêm luật là bậc nhỏ (2.1); đổi hoặc bỏ luật là bậc lớn (3.0). Ghi `brand/CHANGELOG.md`.
