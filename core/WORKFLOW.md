# Workflow sản xuất video bằng code

Khung chung cho mọi thể loại video y khoa của kênh. Mỗi tập chọn một **profile** trong `episodes/<id>/episode.json` (thiếu thì là `explainer`):

| Profile | Dùng khi | Chi tiết |
| --- | --- | --- |
| `explainer` (mặc định) | Dựng từ bài báo, bản thảo: cảnh HTML theo Kit, motion graphics, ảnh/clip minh hoạ, giọng đọc thu riêng. Ví dụ tập `tai-kham`. | [PROFILE](profiles/explainer/PROFILE.md) · [style](../brand/styles/explainer.md) |
| `footage-edit` | Edit từ footage quay sẵn: cắt theo lời nói, B-roll, icon động, text nhấn, phụ đề. Engine Remotion dùng chung Kit. | [PROFILE](profiles/footage-edit/PROFILE.md) · [style](../brand/styles/footage-edit.md) |

Luật cứng dùng chung: [dữ kiện, tư liệu và duyệt bản cuối](rules/medical-release.md). Style chung: [`brand/STYLE.md`](../brand/STYLE.md). Hai vòng tổ chức (brand / tập): [rules/workflow.md](rules/workflow.md). Căn cứ tham khảo: [WORKFLOW-SOURCES.md](WORKFLOW-SOURCES.md).

## Cổng duyệt và skill

Bảng cổng, skill và file cần đọc ở [rules/workflow.md](rules/workflow.md).

### Bàn giao và duyệt

Mỗi tập có một thư mục `episodes/<slug>/`. Các đường dẫn trong bảng tính từ thư mục tập. Dùng ID cảnh/beat ổn định, chẳng hạn `S02` và `S02.B01`, để tìm đúng đoạn khi thay chữ, crop hoặc render lại. Giữ một nguồn cho mỗi quyết định biên tập.

| File | Nội dung tối thiểu |
| --- | --- |
| Storyboard (`review/STORYBOARD-<slug>.md` + `review/scenes.json`) | Revision, đối tượng, tỷ lệ, thời lượng mục tiêu, thông điệp, hook và phần trả lời hook. Mỗi beat có ID, thời lượng dự kiến, lời thoại nguyên văn, chữ đồ họa nguyên văn, hình dự kiến và asset ID, nhạc/SFX/khoảng nghỉ khi liên quan, nguồn cho chi tiết cần kiểm chứng. |
| `assets.csv` | `asset_id, kind, source_url, local_path, attribution, rights_status, rights_evidence, use_scope, privacy_status, note`. `source_url` trỏ tới asset hoặc vị trí nguồn truy được. Video ghi thêm độ dài nguồn và đoạn đề xuất trong `note`. `rights_status` dùng `uncleared`, `cleared` hoặc `excluded`. `privacy_status` dùng `pending`, `cleared` hoặc `not_applicable`. Bằng chứng và phạm vi sử dụng đi cùng trạng thái. |
| `claims.csv` | `claim_id, scene_ids, claim, source_url, source_locator, review_note, medical_status, legal_status`. UTF-8 có BOM. Trạng thái `pending` → `approved` khi bác sĩ / pháp lý duyệt. |
| Timing | `explainer`: `voice/segments/timeline.json` (vị trí từng cảnh) + `cues.json` mỗi cảnh (cue theo frame, nguồn duy nhất). `footage-edit`: `source/transcript.json` + `edit.json` → `build/props.json`. Xem `core/profiles/<profile>/PROFILE.md`. |
| `decisions.md` | Bản muốn giao (`demo` hoặc `delivery`), revision, phạm vi phê duyệt, trạng thái từng mục (`pending`, `approved`, `revise`) và việc kế tiếp. Ghi từng quyết định của người dùng, kể cả duyệt một phần hoặc chỉ duyệt để demo. |

Storyboard giữ **ý định** và lời đã duyệt; timeline giữ **thời gian thực**. Sau khi cố định lời, quy đổi mốc tuyệt đối sang frame một lần bằng `round(ms × fps / 1000)`, cửa sổ `[start, end)`, số frame của cảnh = hiệu hai biên đã quy đổi để không lệch tích lũy.

Duyệt có thể chốt từng phần; chỉ dựng theo mục đã duyệt. Sửa thì mở lại quyết định bị chạm: đổi số liệu mở lại kịch bản, đổi crop mở lại asset, sửa tràn chữ thì chỉ kiểm lại cảnh và điểm nối. Im lặng, file mới tạo hay mặc định trong HTML đều là `pending`.

Bản QA và bản cuối dùng cùng revision của lời, hình, timing, âm và tư liệu. Chỉ đổi cấu hình encode: kiểm lại file ở các mốc QA. Đổi nội dung hoặc timing: chạy QA cho phần bị tác động.

## Nhận diện 70/30 có thể áp dụng ngay khi dựng

Khoảng 70% giữ chung cho kênh: vai trò chữ, lưới và vùng an toàn, màu theo vai trò, giọng kể, vị trí nguồn, cách chữ vào–giữ–ra, họ chuyển cảnh, cách dùng âm thanh. Khoảng 30% theo đề tài: màu nhấn theo tư liệu, crop, bố cục cảnh chủ đạo, cách trình bày biểu đồ hoặc trích dẫn, một chuyển động có lý do riêng của bài.

Lựa chọn được duyệt cho kênh ghi vào `brand/tokens.json` và [`brand/STYLE.md`](../brand/STYLE.md); lựa chọn riêng của tập ghi vào `decisions.md`. Video mẫu: ghi vài quan sát theo timecode (mắt đọc chữ theo thứ tự nào, chuyển động bắt đầu và dừng ở đâu, asset làm gì trong cảnh) rồi thử với tư liệu của tập.

## Một HTML đủ để duyệt hướng

- Dùng **cảnh thật trong storyboard**: bố cục tĩnh ở khung đại diện, rồi một đoạn motion **6–10 giây** trên cảnh khó nhất, có play/pause, replay và kéo tới mốc. Chưa có VO thì ghi rõ nhịp là ước lượng; có VO thì so các hướng trên cùng một đoạn đọc.
- Cho xem asset nguồn, phần crop và **asset ngay trong composition**, trạng thái tư liệu, font thực sự nạp được, một dòng tiếng Việt có số/đơn vị. Controls tách khỏi canvas. Kiểm playback, seek và cỡ điện thoại trước khi giao; media đi kèm bằng đường dẫn tương đối.
- Chưa rõ vì sao bản cũ bị loại: thử hai bố cục khác nhau về **thứ tự đọc hoặc cách đưa asset vào cảnh**, giữ nguyên lời và thời lượng. Lấy phản hồi theo `asset/crop · font · màu · style · nhịp/timecode`; thông số được duyệt ghi vào `decisions.md`.
- Tư liệu nhạy cảm chưa rõ quyền: HTML đem chia sẻ dùng link tham chiếu và cảnh minh họa trung tính.
