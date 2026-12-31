---
level: default
status: approved
version: "0.2"
---

# Cách làm một video

Mã G1–G4 chỉ dùng trong file và lệnh, không nói với người dùng. Đường dẫn tính từ thư mục tập `episodes/<id>/`. Profile (`episode.json` → `profile`: `explainer` là video minh hoạ, `footage-edit` là video quay sẵn) chỉ đổi đầu ra và lệnh trong từng bước (chi tiết: `core/profiles/<profile>/PROFILE.md`).

| Cổng | Người dùng xem | explainer | footage-edit | Skill |
| --- | --- | --- | --- | --- |
| **G1 · Kịch bản** (dừng: kịch bản) | Thông điệp, câu mở đầu, lời, độ dài, nguồn của số liệu | lời thoại + storyboard, `scenes.json` | paper edit: câu sau cắt trong `edit.json` | `video-script` |
| **G2 · Hình mẫu và giọng** (dừng: hình mẫu) | Vài hình mẫu ở chỗ khó nhất, giọng | giọng master | bản ghi lời đã soát, lớp phủ mẫu trên footage | `video-look`, `video-voice` |
| **G3 · Dựng** (không dừng) | | cảnh HTML theo Kit | lớp phủ, B-roll trên `edit.json` | `video-build` |
| **G4 · Bản nháp** (luôn dừng) | Một MP4 đầy đủ: giọng, phụ đề, SFX | `tools.render_scenes` | `tools.render_edit` | `video-review` |
| **Bản cuối** | Người dùng tự xuất trên trang | | | `video-release` |

- **Dừng hay không:** theo `work.stops` và câu "làm luôn tới bản nháp" của tập. Không dừng ở G1 hoặc G2 thì tự chọn phương án đề xuất, tự kiểm, ghi duyệt với chữ "làm luôn" rồi đi tiếp.
- **G3 là việc của trợ lý:** dựng từng lô {work.batch} cảnh/đoạn, tự xem ảnh tổng của lô, tự sửa, dựng lô kế. Xong hết ghi `## <ngày> · Duyệt G3 · trợ lý tự kiểm` rồi render nháp ngay. Chỉ hỏi khi phải đổi khác hình mẫu người dùng đã chọn.
- File tạm (script dò, ảnh, log) để ở `build/tmp/` của tập.

## Đọc theo cổng

Ngoài `decisions.md` và `episode.json` của tập (`harness.context` in đúng dòng của cổng kế). Có hình vẽ hoặc animation thì thêm `brand/rules/illustration.md`; sửa nhỏ chỉ đọc theo bảng ở `brand/AGENTS.md`:

| Cổng | explainer | footage-edit |
| --- | --- | --- |
| Mọi cổng | `core/rules/medical-release.md` `brand/STYLE.md` `brand/rules/rieng.md` | `core/rules/medical-release.md` `brand/STYLE.md` `brand/rules/rieng.md` |
| G1 | `core/profiles/explainer/PROFILE.md` `brand/styles/explainer.md` | `core/profiles/footage-edit/PROFILE.md` `brand/rules/cut-audio.md` |
| G2 | `core/profiles/explainer/PROFILE.md` `brand/styles/explainer.md` `brand/rules/cut-audio.md` | `brand/styles/footage-edit.md` `brand/rules/captions.md` `brand/rules/accents.md` `brand/rules/broll.md` `brand/rules/privacy.md` |
| G3 | `core/profiles/explainer/PROFILE.md` `brand/styles/explainer.md` | `brand/styles/footage-edit.md` `brand/rules/captions.md` `brand/rules/accents.md` `brand/rules/effects.md` `brand/rules/broll.md` `brand/rules/sfx.md` `docs/edit-fields.md` |
| G4 | `brand/rules/captions.md` | `brand/rules/captions.md` `brand/rules/sfx.md` |

## Ghi lại

- **Duyệt:** mỗi cổng một mục `decisions.md`, tiêu đề `## <ngày> · Duyệt G1` (G2, G3, G4), kèm lời người dùng và phạm vi. `harness.context` đọc tiêu đề này để biết bước kế.
- **Sửa sau cổng:** sửa trong vòng của cổng đó. Đổi lời thì làm lại lời, giọng, phụ đề của cảnh bị chạm và báo người dùng; đổi giọng hoặc ngôn ngữ hình thì gửi lại hình mẫu; sửa nhỏ chỉ cần kiểm lại cảnh và điểm nối.
- **Danh sách treo:** điều còn thiếu (nguồn của một con số, quyền của một tư liệu) ghi ở mục "Mở" của `decisions.md`, nói với người dùng ở lần dừng kế, xong thì xoá.
- **Bản ngôn ngữ khác** (`video-localize`): lời dịch → giọng → bản nháp. Bố cục và chuyển động theo bản gốc.
- Lệnh `videocreator_harness check` cần `script_decision`, `voice_decision` (hoặc `transcript_decision`) + `preview`; G4 → `qa-artifact`.

Áp dụng [ba điều bắt buộc](medical-release.md) xuyên suốt.
