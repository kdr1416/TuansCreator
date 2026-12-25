# B-roll (footage-edit)

Có hai loại B-roll, và vị trí phụ đề khác nhau theo loại ([captions](captions.md)):

- **B-roll canvas**: hình do agent vẽ trên nền lưới. Cách vẽ và làm chuyển động: [illustration](illustration.md).
- **B-roll thật**: ảnh hoặc clip từ nguồn thật, kể cả hình minh hoạ lấy trên mạng.

Đơn vị làm việc là đoạn cắt của `edit.json`; explainer gọi là cảnh.

## Chọn hình

- B-roll phải đúng điều đang nói và có quyền dùng ([privacy](privacy.md)).
- Thứ tự ưu tiên tư liệu và khi nào mới vẽ: [STYLE](../STYLE.md), mục "Tư liệu".
- Giữ độ sáng gốc (`tone` 1.0). Nếu chói hoặc có glow trên trình phát, đó là lỗi xuất màu và sửa ở khâu xuất.
- Footage tràn khung. Che jump cut bằng B-roll hoặc phóng nhẹ ≤ ~1,2×. Tổng độ phóng so với nguồn ≤ 1,5×.

## Nhịp

- Giữ khung cuối ≥ 1 s trước khi về footage, bằng clip giữ khung có `parent_asset_id` hoặc bằng `holdSec`.
- Hai B-roll cách nhau < 2,5 s footage thì nối liền.
- B-roll kết thúc < 2,5 s trước điểm cắt thì kéo dài tới điểm cắt (Owner 03/12/2026).
- B-roll chạm điểm cắt thì không mờ ra. Các B-roll nối nhau thì mờ chồng lên nhau; build tự xử lý.
- Lint kiểm các điểm trên bằng `BROLL_HOLD`, `BROLL_GAP` và `BROLL_CUT_GAP`.
