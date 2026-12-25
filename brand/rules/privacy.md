# Quyền dùng và riêng tư

Luật cứng nằm ở [medical-release](../../core/rules/medical-release.md). File này chỉ ghi cách áp dụng cho kênh.

- Footage do bác sĩ gửi được tính là đã có đồng ý của bác sĩ và của mọi người xuất hiện, vì bác sĩ hỏi người bệnh trước khi khám (Owner 27/11/2026). Đặt `privacy_status=cleared` và ghi `rights_evidence` = "Owner xác nhận: bác sĩ gửi source, người xuất hiện đã đồng ý với bác sĩ". Không cần xin thêm bằng chứng.
- Footage từ nguồn khác thì theo hồ sơ Owner lưu riêng. Không có đồng ý thì làm mờ hoặc loại bỏ.
- Không dùng cảnh vết mổ hở, mô hay máu. Không quay cận người bệnh, trừ khi đúng ý cảnh và đã có đồng ý. Vùng da nhạy cảm chỉ dùng khi Owner duyệt.
- Không ghi tên người bệnh lên hình. Tên file nguồn chứa họ tên thì không được hiện ra.
- Ảnh hoặc clip ngực người bệnh trên TikTok/Reels (Owner 07/12/2026), che theo phương án A:
  - Làm mờ rất mạnh cả bề ngang khung, từ mép trên bầu ngực xuống sát trên nếp dưới vú.
  - Chỉ chừa sẹo ở nếp dưới vú.
  - Đặt emoji 🌸 lên núm vú.
  - Với video, bám theo núm vú qua từng khung và kiểm khoảng mỗi 0,3 s để không khung nào lộ.
  - Nếu không che được, thay bằng hình minh hoạ.
- Xoá metadata trước khi dùng. Tên gốc của file ghi vào `source/media/restricted-origin-manifest.json`.
