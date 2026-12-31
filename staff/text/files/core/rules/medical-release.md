---
level: hard
---

# Dữ kiện, tư liệu và bản cuối

- Dữ kiện y khoa phải có nguồn: `claims.csv` ghi nguồn (`source_url`) và chỗ trong nguồn (`source_locator`). Điều bác sĩ nói trong footage thì nguồn là footage đó, kèm mốc giây.
- Chỉ sử dụng asset có `rights_status=cleared` (và `privacy_status` `cleared` hoặc `not_applicable`).
- Không AI upscale hoặc sharpen ảnh y khoa.
- Số y khoa hiện thẳng giá trị cuối, không count-up. Ngoại lệ duy nhất: tỉ lệ hài lòng, `motion: "countup"` của style `footage-edit-punchy`.
- Không lộ tên, số hồ sơ, giấy tờ hay mặt người chưa đồng ý, trên hình, trong lời và trong tên file giao đi.
- Không gửi footage, ảnh hay giọng của người bệnh ra dịch vụ ngoài. Người dùng yêu cầu thì nói rõ rủi ro và hỏi lại từng lần trong chat trước khi gửi; ghi `decisions.md` (file, nơi gửi, mục đích).
- Không nháy sáng quá 3 lần mỗi giây.
- Người dùng tự xem nội dung và tự xuất bản cuối trên trang "Video của tôi". Không cần thêm người duyệt.

Nguồn: [workflow](../WORKFLOW.md). Cách áp dụng cho kênh: [brand/rules/privacy.md](../../brand/rules/privacy.md).
