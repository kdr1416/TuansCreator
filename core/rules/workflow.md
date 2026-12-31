---
level: default
status: approved
version: "0.2"
---

# Workflow VideoCreatorAI

Hai vòng tổ chức công việc theo phạm vi brand và tập.

## Vòng A — Xây dựng hệ thống brand

Thực hiện tại `brand/` một lần cho mỗi phiên bản. Chuyển quy tắc thành token trong `tokens.json`, component tái sử dụng trong `components/` và kiểm tra lint cho các điều kiện có thể đo tự động. Ghi quy tắc nguồn và phiên bản cho mỗi đầu ra để người kiểm tra truy lại được lý do và bằng chứng.

| Trạng thái quy tắc | Bằng chứng cần có |
| --- | --- |
| `candidate` | Mô tả quy tắc, nguồn và cách kiểm thử dự kiến. |
| `tested` | Có kết quả thử và bằng chứng trên đúng phiên bản. |
| `approved` | Có quyết định duyệt của người có thẩm quyền cho đúng phiên bản và phạm vi. |
| `frozen` | Phiên bản đã duyệt được cố định để các tập có thể ghim. Thay đổi mở một phiên bản mới. |

Vòng B dùng quy tắc `approved` hoặc `frozen` theo phiên bản ghim. Nếu thử một quy tắc `candidate`, ghi cảnh báo kèm tên quy tắc, phiên bản, lớp áp dụng và lý do. Kết quả thử được ghi vào hồ sơ thử nghiệm, còn bản giao cuối dùng các quy tắc đã qua duyệt.

## Vòng B — Sản xuất theo tập

Thực hiện tại `episodes/<id>/`. Đường dẫn tính từ thư mục tập. Profile (`episode.json` → `profile`: `explainer` mặc định hoặc `footage-edit`) chỉ đổi đầu ra và lệnh trong từng bước; cổng duyệt và skill dùng chung (chi tiết: `core/profiles/<profile>/PROFILE.md`).

Bản 0.2 (Owner 29/11/2026; approved 09/12/2026): bốn cổng Owner và một lần phát hành, thay cho tám lớp. Giữa hai cổng, agent tự làm và tự kiểm, không dừng chờ duyệt. Mỗi cổng một phiên chat mới (G3 và G4 chung một phiên), mở bằng `harness.context`.

| Cổng | Owner xem | explainer | footage-edit | Skill |
| --- | --- | --- | --- | --- |
| **G1 · Kịch bản** | Thông điệp, hook, lời, độ dài, danh sách claim, quyền tư liệu | lời thoại + storyboard, `scenes.json` | paper edit: câu sau cắt trong `edit.json` | `video-script` |
| **G2 · Hướng hình và âm** | Frame tĩnh cảnh khó (giải phẫu, bản đồ, bằng chứng), ngôn ngữ hình; nguồn âm | giọng master | bản ghi lời đã soát, lớp phủ mẫu trên footage | `video-look`, `video-voice` |
| **G3 · Khung theo lô** | Ảnh tổng các khung của một lô {work.batch} cảnh/đoạn | cảnh HTML theo Kit | lớp phủ, B-roll trên `edit.json` | `video-build` |
| **G4 · Bản nháp** | Một MP4 đầy đủ: giọng, phụ đề, SFX | `tools.render_scenes` | `tools.render_edit` | `video-review` |
| **Phát hành** | Bác sĩ và pháp lý duyệt hết danh sách treo; Owner xác nhận tại terminal | | | `video-release` |

File tạm của agent (script dò, ảnh, log) để ở `build/tmp/` của tập.

Đọc theo cổng, ngoài `decisions.md` và `episode.json` của tập (`harness.context` in đúng dòng của cổng kế). Có hình vẽ hoặc animation thì thêm `brand/rules/illustration.md`; sửa nhỏ chỉ đọc theo bảng ở `brand/AGENTS.md`:

| Cổng | explainer | footage-edit |
| --- | --- | --- |
| Mọi cổng | `core/rules/medical-release.md` `brand/STYLE.md` | `core/rules/medical-release.md` `brand/STYLE.md` |
| G1 | `core/profiles/explainer/PROFILE.md` `brand/styles/explainer.md` | `core/profiles/footage-edit/PROFILE.md` `brand/rules/cut-audio.md` |
| G2 | `core/profiles/explainer/PROFILE.md` `brand/styles/explainer.md` `brand/rules/cut-audio.md` | `brand/styles/footage-edit.md` `brand/rules/captions.md` `brand/rules/accents.md` `brand/rules/broll.md` `brand/rules/privacy.md` |
| G3 | `core/profiles/explainer/PROFILE.md` `brand/styles/explainer.md` | `brand/styles/footage-edit.md` `brand/rules/captions.md` `brand/rules/accents.md` `brand/rules/effects.md` `brand/rules/broll.md` `brand/rules/sfx.md` `docs/edit-fields.md` |
| G4 | `brand/rules/captions.md` | `brand/rules/captions.md` `brand/rules/sfx.md` |

- **Danh sách treo:** điểm cần bác sĩ hoặc pháp lý (claim, hình giải phẫu, bản đồ, học vị) ghi ở `decisions.md` mục "Mở". Danh sách treo không chặn G1–G4, chỉ chặn phát hành. Riêng hình giải phẫu và bản đồ: bác sĩ hoặc pháp lý duyệt trước G3 để không dựng lại.
- **Sửa sau cổng:** góp ý ở G3 hoặc G4 sửa trong vòng lặp của cổng đó. Đổi lời mở lại G1 cho cảnh bị chạm; đổi giọng hoặc ngôn ngữ hình mở lại G2; sửa nhỏ trong phạm vi đã duyệt chỉ cần kiểm lại cảnh và điểm nối.
- **Bản ngôn ngữ khác** (`video-localize`): G1 (lời dịch) → G2 (giọng) → G4 → phát hành. Bố cục và motion kế thừa bản gốc nên bỏ G3, trừ khi Owner yêu cầu.
- **Ghi duyệt:** mỗi cổng một mục `decisions.md` (ngày, lời Owner, phạm vi). Harness: G1 → `script_decision`; G2 → `voice_decision` (hoặc `transcript_decision`) + `preview`; G3 → một bản ghi `prototype` mỗi cảnh của lô, chung `evidence`; G4 → `qa-artifact`; phát hành → `final-render`.

Áp dụng [quy tắc cứng hiện hành](medical-release.md) xuyên suốt: dữ kiện, quyền tư liệu, số y khoa, duyệt trước bản cuối.

## Số liệu thử

Mỗi lần thử ghi một dòng cho từng cổng G1–G4 và phát hành, gắn với tập và revision để đối chiếu giữa các lần chạy. Ghi `0` khi đã đo và không phát hiện trường hợp nào. Mục chưa đo ghi `chưa đo`.

| Tập / revision | Cổng | Thời gian thực hiện | Số vòng sửa sau lượt đầu | Số lỗi lọt qua cổng | Số lỗi lệch quy tắc |
| --- | --- | --- | --- | --- | --- |
|  |  |  |  |  |  |

Lỗi lọt qua cổng được ghi về cổng đã cho qua, kèm cổng phát hiện. Với lỗi lệch quy tắc, ghi quy tắc, phiên bản và bằng chứng. Có thể ghi một lỗi ở cả hai cột nếu nó vừa lệch quy tắc vừa lọt qua cổng.
