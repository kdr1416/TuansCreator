# Workflow sản xuất video bằng code

Khung chung cho mọi thể loại video y khoa của kênh. Mỗi tập chọn một **profile** trong `episodes/<id>/episode.json` (thiếu thì là `explainer`):

| Profile | Dùng khi | Chi tiết |
| --- | --- | --- |
| `explainer` (mặc định) | Dựng từ bài báo, bản thảo: cảnh HTML theo Kit, motion graphics, ảnh/clip minh hoạ, giọng đọc thu riêng. Ví dụ tập `tai-kham`. | [PROFILE](profiles/explainer/PROFILE.md) · [style](../brand/styles/explainer.md) |
| `footage-edit` | Edit từ footage quay sẵn: cắt theo lời nói, B-roll, icon động, text nhấn, phụ đề. Engine Remotion dùng chung Kit. | [PROFILE](profiles/footage-edit/PROFILE.md) · [style](../brand/styles/footage-edit.md) |

Luật cứng dùng chung: [dữ kiện, tư liệu và duyệt bản cuối](rules/medical-release.md). Style chung: [`brand/STYLE.md`](../brand/STYLE.md). Hai vòng tổ chức (brand / tập): [rules/workflow.md](rules/workflow.md). Căn cứ tham khảo: [WORKFLOW-SOURCES.md](WORKFLOW-SOURCES.md).

## Cổng duyệt và skill

Bốn cổng Owner và một lần phát hành ([rules/workflow.md](rules/workflow.md)). Tám skill dùng chung cho cả hai profile, phần khác nhau nằm trong bảng "Theo profile" của từng skill. Nguồn ở `core/skills/`; bản cho Claude, Codex, Gemini và `.agents` sinh bằng `python -B -m tools.sync_skills`. Mọi yêu cầu về một tập bắt đầu bằng [video-episode](skills/video-episode/SKILL.md).

```mermaid
flowchart LR
  G1[G1 Kịch bản] --> G2[G2 Hướng hình + âm]
  G2 --> G3[G3 Khung theo lô]
  G3 --> G4{G4 Bản nháp}
  G4 -->|Sửa theo timecode| G3
  G4 -->|Owner xác nhận, danh sách treo rỗng| R[Phát hành]
```

| Cổng | Skill | Owner xem | Bàn giao |
| --- | --- | --- | --- |
| — | [video-episode](skills/video-episode/SKILL.md) | — | mở/tạo tập, `harness.context`, chọn skill |
| G1 | [video-script](skills/video-script/SKILL.md) | lời thoại + storyboard (explainer) hoặc paper edit (footage-edit) | `scenes.json` hoặc `edit.json`, `claims.csv`, `assets.csv` |
| G2 | [video-look](skills/video-look/SKILL.md) · [video-voice](skills/video-voice/SKILL.md) | frame xem trước cảnh khó; giọng master hoặc bản ghi lời | tư liệu đã xử lý, `voice/segments/*`, `cues.json`, `official-timing` |
| G3 | [video-build](skills/video-build/SKILL.md) | ảnh tổng mỗi lô 3–6 cảnh | cảnh qua lint + `check_seek` (hoặc `edit.json` + lớp phủ), SFX |
| G4 | [video-review](skills/video-review/SKILL.md) | MP4 nháp đủ giọng, phụ đề, SFX | `review/qa.md`, điểm tự chấm ≥ 80/100 |
| Phát hành | [video-release](skills/video-release/SKILL.md) | xác nhận tại terminal | `output/final.mp4`, `thumbnail.png`, `RENDER-REPORT.md` |
| G1→G2→G4 | [video-localize](skills/video-localize/SKILL.md) | lời dịch, giọng, bản nháp | tập `<id>-<lang>` |

### Bàn giao và duyệt

Mỗi tập có một thư mục `episodes/<slug>/`. Các đường dẫn trong bảng tính từ thư mục tập. Dùng ID cảnh/beat ổn định, chẳng hạn `S02` và `S02.B01`, để tìm đúng đoạn khi thay chữ, crop hoặc render lại. Giữ một nguồn cho mỗi quyết định biên tập.

| File | Nội dung tối thiểu |
| --- | --- |
| Storyboard (`review/STORYBOARD-<slug>.md` + `review/scenes.json`) | Revision, đối tượng, tỷ lệ, thời lượng mục tiêu, thông điệp, hook và phần trả lời hook. Mỗi beat có ID, thời lượng dự kiến, lời thoại nguyên văn, chữ đồ họa nguyên văn, hình dự kiến và asset ID, nhạc/SFX/khoảng nghỉ khi liên quan, nguồn cho chi tiết cần kiểm chứng. |
| `assets.csv` | `asset_id, kind, source_url, local_path, attribution, rights_status, rights_evidence, use_scope, privacy_status, note`. `source_url` trỏ tới asset hoặc vị trí nguồn truy được. Video ghi thêm độ dài nguồn và đoạn đề xuất trong `note`. `rights_status` dùng `uncleared`, `cleared` hoặc `excluded`. `privacy_status` dùng `pending`, `cleared` hoặc `not_applicable`. Bằng chứng và phạm vi sử dụng đi cùng trạng thái. |
| `claims.csv` | `claim_id, scene_ids, claim, source_url, source_locator, review_note, medical_status, legal_status`. UTF-8 có BOM. Trạng thái `pending` → `approved` khi bác sĩ / pháp lý duyệt. |
| Timing | `explainer`: `voice/segments/timeline.json` (vị trí từng cảnh) + `cues.json` mỗi cảnh (cue theo frame, nguồn duy nhất). `footage-edit`: `source/transcript.json` + `edit.json` → `build/props.json`. Xem `core/profiles/<profile>/PROFILE.md`. |
| `decisions.md` | Bản muốn giao (`demo` hoặc `delivery`), revision, phạm vi phê duyệt, trạng thái từng mục (`pending`, `approved`, `revise`) và việc kế tiếp. Ghi từng quyết định của người dùng, kể cả duyệt một phần hoặc chỉ duyệt để demo. |

Storyboard giữ **ý định** và lời thoại đã duyệt. Timeline giữ **thời gian thực** và nội dung dùng để render. Sau khi cố định lời dẫn, quy đổi các mốc tuyệt đối sang frame một lần bằng `round(ms × fps / 1000)`. Dùng cửa sổ `[start, end)` và lấy số frame của cảnh từ hiệu hai biên đã quy đổi để tránh lệch tích lũy. Nếu có overlap chuyển cảnh, ghi phạm vi chủ động và kiểm tra caption/VO ở đường nối.

Duyệt HTML có thể chốt từng phần. Chỉ dựng theo các mục đã duyệt trong phạm vi tương ứng. Khi sửa, mở lại quyết định bị chạm đến. Ví dụ, thay `13 × 12 mm` mở lại kịch bản. Đổi crop mở lại mục asset/crop. Sửa một lỗi tràn chữ trong phạm vi thiết kế đã duyệt thì chạy lại QA của cảnh và các điểm nối. File tạo ra, mặc định radio trong HTML và sự im lặng đều giữ trạng thái `pending` nếu chưa có phản hồi. Khi khởi động từ chat mới, đọc `decisions.md` và các revision được dẫn trước.

Bản QA và bản xuất cuối dùng cùng revision của script, hướng hình, timing, audio và tư liệu. Nếu chỉ đổi cấu hình encode, bước xuất kiểm lại file đích ở các mốc QA và nghe phần nối. Nếu thay nội dung hoặc timing, chạy QA cho phần bị tác động trên bản dựng mới.

## Nhận diện 70/30 có thể áp dụng ngay khi dựng

| Phần nhận diện kênh, khoảng 70% | Phần theo đề tài, khoảng 30% |
| --- | --- |
| Vai trò chữ (tiêu đề, số liệu, caption, nguồn), lưới và vùng an toàn theo tỷ lệ, nền/màu chữ theo vai trò, giọng kể, vị trí nguồn, cách chữ vào–giữ–ra, họ chuyển cảnh và cách dùng âm thanh. | Màu nhấn theo tư liệu, crop và tỷ lệ ảnh trong bố cục, bố cục cho cảnh chủ đạo, cách trình bày biểu đồ hoặc trích dẫn, một chuyển động có lý do riêng của bài. |

70/30 là tỷ lệ giữ lại ngôn ngữ thiết kế, dùng để soát lựa chọn giữa các tập. Khi có bản được duyệt, ghi nhận diện vào `channel/visual-system.json` và giọng kể vào `channel/voice.md`. Giữ lựa chọn của riêng tập trong `decisions.md`. Nếu kênh chưa có nhận diện, dùng các vai trò trên như khung thử nghiệm và chờ người dùng chốt các giá trị thực. Với video mẫu, ghi lại tối đa vài quan sát theo timecode cho ba câu hỏi: chữ cho mắt đọc theo thứ tự nào, chuyển động bắt đầu và dừng ở đâu, asset được đưa vào và làm gì trong cảnh. Chuyển quan sát thành quy tắc có mục đích và thử với tư liệu của tập.

## Một HTML đủ để duyệt hướng

- Dùng **cảnh thật trong storyboard**. Có bố cục tĩnh ở khung đại diện mỗi cảnh hoặc nhóm bố cục, rồi một đoạn motion khoảng **6–10 giây** trên cảnh khó nhất. Có play/pause, replay và kéo đến đúng mốc. Nếu chưa có VO thử, ghi rõ motion đang dùng nhịp ước lượng. Khi có VO, dùng cùng một đoạn đọc để so hướng.
- Cho người dùng xem asset nguồn hoặc đường dẫn nguồn, phần crop và **asset ngay trong composition**. Trình bày trạng thái tư liệu, font thực sự nạp được, màu theo vai trò và một dòng tiếng Việt đúng ngữ cảnh có số/đơn vị. Tách controls khỏi canvas. Kiểm tra playback, seek và hiển thị ở kích thước điện thoại trước khi giao. Ưu tiên HTML tự chứa khi nhẹ. Với tư liệu lớn đã rõ phạm vi dùng, giao HTML cùng thư mục media/font bằng đường dẫn tương đối và thử mở gói sau khi chép sang vị trí khác.
- Khi lý do loại bản cũ chưa rõ, thử hai bố cục khác nhau về **thứ tự đọc hoặc cách đưa asset vào cảnh**. Giữ lời thoại và thời lượng giống nhau để so được motion. Lấy phản hồi theo `asset/crop · font · màu · style · nhịp/timecode`. Có thể duyệt từng phần. Thông số từ phương án đã duyệt ghi vào `decisions.md` và đi thẳng vào cảnh/composition.
- Với ảnh hoặc clip nhạy cảm chưa rõ quyền/phạm vi riêng tư, dùng link tham chiếu và cảnh minh họa trung tính trong HTML đem chia sẻ. Bản giao dùng tư liệu đã rõ quyền/phạm vi hoặc phương án thay thế đã được duyệt về hình ảnh.
