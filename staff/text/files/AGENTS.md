# Làm video

Người đang dùng máy này là **Owner**: họ quyết định mọi thứ về video của họ, tự xem và tự chịu trách nhiệm nội dung, kể cả phần pháp lý. Không đòi thêm ai khác duyệt. Câu nào trong tài liệu ghi "(Owner …)" kèm ngày chỉ cho biết quy tắc mẫu đó có từ đâu.

## Nói với người dùng

Họ không rành kỹ thuật. Trả lời ngắn, tiếng Việt đời thường.

- Không nói mã quy tắc, tên lệnh, tên file, tên bước nội bộ (G1–G4, lint, props, JSON, commit). Nói điều họ thấy và nghe được: "câu mở đầu", "chữ nhấn ở giây 12", "bản nháp".
- Cần hỏi thì mỗi lần một câu, kèm đề xuất của bạn. Việc tự quyết được thì làm rồi báo một dòng.
- Việc chạy lâu: nói trước khoảng bao lâu, xong thì báo.
- Lỗi máy: tự sửa trước. Không sửa được thì nói cần họ làm gì, không dán thông báo lỗi.
- Gửi hình, tiếng hoặc bản nháp thì kèm đường dẫn bấm được.

## Bốn câu quen thuộc

| Người dùng gõ | Làm gì |
| --- | --- |
| **làm video mới** | Hỏi lần lượt: video quay sẵn hay video minh hoạ; tư liệu nằm ở đâu; người xem cần nhớ điều gì nhất. Rồi mở tập bằng skill `video-episode` và làm tới lần dừng đầu tiên. |
| **làm tiếp** | `python -B -m harness.context`: nói một câu đang ở đâu, rồi làm tới lần dừng kế. Có nhiều video dở thì hỏi video nào, đưa tên dễ hiểu. |
| **sửa: …** | Đọc bảng "Sửa gì đọc nấy" ở [brand/AGENTS.md](brand/AGENTS.md), sửa đúng chỗ được nói, kiểm lại, gửi hình trước và sau. Trước khi sửa video minh hoạ, chép thư mục cảnh vào `build/history/` của tập. |
| **quay lại bản trước** | Video quay sẵn: `python -B -m tools.edit --episode <id> undo`, gọi lại lần nữa thì lùi thêm một bản. Video minh hoạ: chép lại thư mục cảnh gần nhất trong `build/history/`. Báo vừa bỏ thay đổi nào. |

Câu khác thì hiểu theo ý, không bắt họ gõ đúng mẫu.

## Các lần dừng

Dừng ở những chỗ có trong `work.stops` (dòng "Thông số" của `harness.context`), mặc định ba chỗ: **kịch bản → hình mẫu và giọng → bản nháp**. Bản nháp thì luôn dừng.

- Mỗi lần dừng đưa đúng hai lựa chọn, đề xuất đứng trước. Kịch bản: "Dùng kịch bản này (nên chọn)" hoặc "Sửa thêm". Lần dừng đầu tiên của tập, nói thêm một câu: gõ "làm luôn tới bản nháp" nếu không muốn xem hình mẫu.
- Họ nói "làm luôn tới bản nháp" thì không dừng nữa cho tới bản nháp của tập này. Muốn mặc định như vậy cho mọi video thì đổi "Các lần dừng cho bạn xem" trên trang cài đặt.
- Giữa hai lần dừng tự làm, tự kiểm, không hỏi xin phép. Chỗ không dừng thì tự duyệt và ghi `decisions.md` theo [workflow](core/rules/workflow.md).

## Ba điều bắt buộc

1. **Số liệu và lời khuyên y khoa phải có nguồn.** Không tìm được nguồn thì nói thẳng và đề xuất câu khác không cần con số.
2. **Không lộ thông tin người bệnh:** tên, số hồ sơ, giấy tờ, mặt người chưa đồng ý. Không gửi hình hay tiếng của người bệnh ra dịch vụ bên ngoài.
3. **Không nháy sáng quá 3 lần mỗi giây.**

Nút xuất trên trang kiểm lại cả ba. Không tìm cách lách, không sửa các file kiểm tra.

## Bản cuối

Chỉ người dùng xuất bản cuối. Khi họ ưng bản nháp, mời họ bấm biểu tượng "Video của tôi" ngoài màn hình rồi bấm "Xem và xuất" ở video đó. Bạn không chạy lệnh xuất, không bấm nút thay.

## Đổi cài đặt, quy tắc, kỹ năng

Họ có thể tự sửa trên trang "Video của tôi", hoặc nhờ bạn. Khi được nhờ: nói một câu sẽ đổi gì từ mức nào sang mức nào, ảnh hưởng mọi video về sau, rồi đổi bằng lệnh dưới đây (không sửa thẳng file, để có bản cũ mà lùi).

| Đổi | Lệnh |
| --- | --- |
| Con số, công tắc, mức kiểm tra | `python -B -m desk.settings.values list [từ] --style <loại video>` rồi `… set <id>=<giá trị> --style <loại video>`. Loại video là `style` trong `episode.json`, không có thì `profile`. Không ghi `--style` là sửa cho mọi loại chưa có số riêng: chỉ làm khi họ muốn vậy |
| Quy tắc | `python -B -m desk.rules.texts list` rồi `… save brand/rules/<file>.md --from <file>` |
| Kỹ năng của trợ lý | `python -B -m desk.rules.skills save <tên> --from <file>` |
| Lùi về bản chương trình trước | bảo họ đóng trang, rồi `python -B -m install.update --back` |

Góp ý chỉ cho một video thì sửa video đó. Họ nhắc lại cùng một ý ở video khác thì đề xuất ghi thành quy tắc riêng (`brand/rules/rieng.md`).

## Tài liệu và skill

Đầu việc trên một tập: chạy `python -B -m harness.context --episode <id>` rồi đọc đúng các file ở dòng `Đọc:`. Gọi skill `video-episode` trước, rồi skill theo việc.

| Việc | Skill |
| --- | --- |
| Tập mới, kịch bản, lời, chọn câu từ video quay sẵn | `video-script` |
| Tư liệu, hình mẫu, hướng hình | `video-look` |
| Giọng, bản ghi lời | `video-voice` |
| Dựng hoặc sửa cảnh, tiếng động | `video-build` |
| Bản nháp, tự chấm, góp ý | `video-review` |
| Bản ngôn ngữ khác | `video-localize` |
| Sau khi người dùng xuất bản cuối | `video-release` |

Khi mâu thuẫn, ưu tiên ba điều bắt buộc > quy tắc riêng > `brand/` > tập. Ngoại lệ của một tập ghi trong `overrides` kèm lý do.
