# Mô tả tính năng harness VideoCreatorAI

**Trạng thái:** Bản đề xuất để phân tích thiết kế. Phạm vi đã chốt là VideoCreatorAI, dùng Codex trước và hỗ trợ Claude Code sau. Việc triển khai code cần chỉ thị riêng của chủ dự án.

## 1. Vấn đề cần giải quyết

Khi đổi chat hoặc agent, người dựng phải xác định lại tập đang ở bước nào, phiên bản nào có hiệu lực, tư liệu nào được phép dùng và ai đã duyệt phần nào. Hiện workflow, trạng thái của ca thử và bằng chứng nằm ở nhiều tài liệu. Một lần duyệt hero frame có thể bị hiểu thành duyệt toàn bộ video, hoặc voice nháp được nhặt lại như voice chính thức.

Harness cho chủ dự án và agent cùng một câu trả lời khi mở tập: **tập đang ở đâu, bản nào có hiệu lực, việc nào được phép làm, điều gì đang chặn và căn cứ nằm ở đâu**. Workflow xác định cách làm video. Harness kiểm điều kiện bàn giao giữa các bước.

## 2. Người dùng và luồng sử dụng

1. **Chủ dự án** mở một tập và xem trạng thái. Harness chỉ ra phiên bản hiện hành của script, hình, voice và motion, cùng các mục đã duyệt, đang chờ hoặc cần duyệt lại.
2. **Agent** nhận đúng phần việc được giao cùng dữ liệu cần đọc, đầu ra được phép tạo và điều kiện phải dừng. Ví dụ, sau khi có quyền thử S03, agent nhận bốn beat mẫu, giới hạn tư liệu, tiêu chí số đo xuất hiện nguyên giá trị và checklist cần báo cáo.
3. **Chủ dự án hoặc người duyệt có vai trò tương ứng** xem bản cụ thể và ghi quyết định. Harness đối chiếu quyết định với phiên bản, cảnh và phạm vi sử dụng. Kết quả kiểm kỹ thuật và quyết định của người duyệt được ghi riêng.
4. **Agent ở chat mới** mở lại tập, đọc cùng hồ sơ và tiếp tục phần việc hợp lệ. Trạng thái có thể được tái lập từ hồ sơ tập mà không cần transcript chat cũ.

## 3. Tính năng đề xuất cho bản đầu

| Tính năng | Hành vi nhìn thấy được | Điều kiện nghiệm thu |
|---|---|---|
| **Xem trạng thái tập** | Hiện revision hiện hành, tiến độ theo năm công đoạn, các cổng đang chờ, việc được phép tiếp theo và nguồn của từng trạng thái. | Codex ở chat mới và chủ dự án nhìn thấy cùng một trạng thái với cùng bộ file. Dữ liệu thiếu hoặc mâu thuẫn được nêu rõ kèm file hoặc mục liên quan. |
| **Kiểm hồ sơ bàn giao** | Đọc ba file hiện có `claims.csv`, `assets.csv` và `scenes.json`. Kiểm ID trùng, liên kết hỏng, quyền tư liệu cho phạm vi yêu cầu và điều kiện về WAV master khi cần lập timeline chính thức. | Mỗi lỗi chỉ ra cảnh, claim hoặc asset bị ảnh hưởng và điều cần bổ sung. Thiếu voice master vẫn có thể xem hồ sơ và xem xét phép thử không định thời bản giao. |
| **Ghi và đối chiếu quyết định duyệt** | Mỗi quyết định có người duyệt, vai trò, ngày, phiên bản hoặc mục được duyệt, phạm vi, kết quả và bằng chứng. Hỗ trợ duyệt một cảnh, một variant hoặc một hạng mục. | Duyệt hero S03 chỉ mở phạm vi đã ghi. Kết quả kỹ thuật đạt không tự cấp quyền render. Thay đầu vào liên quan làm mất hiệu lực quyết định cho bản mới, đồng thời giữ lịch sử của bản cũ. |
| **Theo dõi phép thử và bằng chứng** | Ghi kết quả và bằng chứng cho đúng bốn phép thử lượt đầu: crop/độ nét, ba hook tắt tiếng, hold số đo trên điện thoại thật và checklist HyperFrames. Hiện trạng thái chưa chạy, đạt hoặc trượt. | Kết quả chưa chạy hoặc thiếu bằng chứng không được tính đạt. Checklist HyperFrames chỉ đạt khi font tiếng Việt, seek lặp lại và đủ bốn beat đều đạt. Chỉ kết quả trượt được ghi nhận mới mở việc xem xét Remotion. |
| **Kiểm điều kiện trước hành động** | Đối với việc xin chạy, báo phần nào được phép và phần nào bị chặn. Quyền duyệt visual, quyền dùng asset, quyền tạo voice và quyền render có phạm vi riêng. | Với ca y khoa, điều kiện cho bản cuối bao gồm QA, duyệt y khoa, duyệt pháp lý/quảng cáo y tế và xác nhận rõ cho phép render, đều khớp với bản hiện hành. Trạng thái `pending` của một mục bắt buộc giữ cổng tương ứng đóng. |
| **Bàn giao giữa Codex và Claude Code** | Một bộ hồ sơ và quy tắc dự án dùng chung. Mỗi công cụ có điểm vào mỏng để tìm hướng dẫn, xem trạng thái và đọc gói bàn giao. | Không cần nhập lại storyboard, asset ledger hoặc các quyết định khi chuyển agent. Bản đầu cần chứng minh tiếp tục được qua hai chat Codex. Điểm vào Claude Code sẽ được kiểm khi tích hợp công cụ đó. |

## 4. Quy tắc nghiệp vụ cần bảo toàn

- Năm công đoạn là **Story → Visual → Motion → QA bản chạy → Render và kiểm file**. Preview để xem và phản hồi. Prototype để kiểm một kỹ thuật hoặc giả thuyết. Bản cuối phải qua duyệt đúng phạm vi và có quyền xuất riêng.
- Voice master đã chọn là căn cứ thời gian của timeline chính thức. Chọn một bộ lời chỉ xác định script revision. WAV và timeline Piper trong archive phục vụ tra cứu lịch sử.
- Tư liệu bệnh nhân cần bằng chứng quyền và phạm vi riêng tư trước khi sử dụng. Fallback được khai báo trong hồ sơ. Với ảnh y khoa, cấm AI upscale/sharpen. Khi thiếu nguồn tốt hơn, phương án được xét là báo cáo nguyên trang đủ quyền, ô nhỏ với mức phóng khoảng tối đa 1,5×, hoặc thẻ dữ kiện có nguồn.
- Với S03, bảo toàn baseline đã duyệt. Mẫu mới giữ bốn beat và hiện thẳng **13 × 12 mm**. Count-up trong motion v5 là bằng chứng lịch sử về lỗi theo tiêu chí mới. Đổi crop, màu hay motion đã duyệt phải tạo variant và mở duyệt đúng phạm vi.
- Hình đọc rõ trên điện thoại và bằng chứng kiểm y khoa/pháp lý là việc con người xác nhận. Harness kiểm sự hiện diện, phạm vi và sự khớp phiên bản của xác nhận.

Các quy tắc trên lấy từ [kiểm toán workflow](../../review/KIEM-TOAN-WORKFLOW.md) và [storyboard VS-09-r1](../../review/STORYBOARD-TAI-KHAM.md).

## 5. Kịch bản nghiệm thu bằng ca thử

| Tình huống | Kết quả mong đợi |
|---|---|
| Mở tập tái khám ở chat mới | Báo `VS-09-r1`, chín cảnh, baseline S03 v4/v5, bốn phép thử chưa hoàn tất và các điểm chặn còn mở. Báo riêng phát hiện count-up ở v5, không ghi đè kết quả của phép thử mới. |
| Agent xin lập timeline chính thức khi chưa chọn WAV | Dừng lập timeline và nêu thiếu WAV master được duyệt. Script và storyboard vẫn xem được. |
| Agent đề xuất dùng đúng clip mổ đã kiểm kê khi quyền còn mở | Chặn sử dụng clip trong phạm vi đó. Chỉ ra phương án dự phòng trong asset ledger để chủ dự án xem xét. |
| Duyệt S03 rồi yêu cầu dựng cảnh khác hoặc đổi gradient | Báo phạm vi duyệt chỉ áp dụng S03 baseline. Chỉ ra phần cần tạo variant và duyệt nếu thay đổi. |
| Thay WAV sau khi đã duyệt timing | Đánh dấu timing và QA đồng bộ của bản mới cần xét lại. Lịch sử của phiên bản trước vẫn truy xuất được. |
| Có QA đạt nhưng thiếu duyệt y khoa, pháp lý hoặc quyền render | Cổng tương ứng giữ đóng và báo từng mục còn thiếu. |
| HyperFrames chưa chạy, đạt cả ba tiêu chí hoặc trượt | Chưa chạy thì ghi chờ phép thử. Đạt thì tiếp tục theo hướng HyperFrames. Trượt có bằng chứng thì cho phép xem xét phép thử Remotion, sau khi kiểm điều kiện giấy phép phù hợp. |

## 6. Ranh giới bản đầu và câu hỏi để phân tích

**[Đề xuất]** Bản đầu là công cụ local để xem trạng thái, kiểm dữ liệu, đối chiếu duyệt và chuẩn bị bàn giao. Runner tự gọi agent, dashboard, dịch vụ cloud và tự động sản xuất video nằm ngoài phạm vi bản đầu. Điểm tích hợp Codex có thể là hướng dẫn ngắn cộng bề mặt kiểm tra bằng CLI local. Thiết kế cụ thể của CLI và định dạng lưu quyết định chờ phân tích.

Các quyết định cần EGM soi:

1. **Ai được ghi quyết định duyệt?** Chọn cách phân biệt đề xuất của agent với xác nhận có thẩm quyền, nhất là quyền render. Cân nhắc trường hợp người dùng và agent cùng có quyền ghi workspace.
2. **Duyệt gắn với bản nào?** Chọn định danh đủ chính xác cho nội dung được duyệt, kể cả khi file được sửa nhưng tên revision chưa đổi. Xác định thay đổi nào làm mở lại từng cổng.
3. **Luật nằm ở đâu?** Xác định một nơi có thẩm quyền cho điều kiện chuyển bước. Kiểm cách xử lý tài liệu lịch sử, dữ liệu đang di trú và hai file đưa ra trạng thái khác nhau.
4. **Kiểm trước hay cưỡng chế?** Bản đầu có thể kiểm thao tác qua harness. Nếu yêu cầu chặn cả lệnh engine gọi trực tiếp, phân tích phần cần kiểm soát ở lớp thực thi hoặc quyền công cụ. Một thông báo trong chat không bảo đảm chặn được chương trình bên ngoài.
5. **Phạm vi nhỏ nhất đủ hữu ích là gì?** Xác định tối thiểu cần có để một chat mới tiếp tục đúng ca VS-09-r1. Giữ chỗ cho Claude Code bằng giao diện chung, rồi kiểm thực tế trước khi cam kết tương thích.

## 7. Tài liệu cho lượt review

- [Kiểm toán và bốn phép thử](../../review/KIEM-TOAN-WORKFLOW.md)
- [Storyboard chín đoạn](../../review/STORYBOARD-TAI-KHAM.md)
- [Claims](../../review/claims.csv), [assets](../../review/assets.csv) và [scenes](../../review/scenes.json)
- [Workflow hiện có và liên kết tới kiểm toán cập nhật](../../WORKFLOW.md)
- [Elephant–Goldfish Model và quy trình thiết kế](https://github.com/google/elephant-goldfish-model/blob/main/docs/getting_started.md)
