# Profile · explainer (mặc định)

Khung chung: [WORKFLOW.md](../../WORKFLOW.md) · cổng: [workflow](../../rules/workflow.md) · luật hình, chữ, chuyển động, âm thanh: [style explainer](../../../brand/styles/explainer.md) · số và hiệu ứng riêng của loại này: [`rules.json`](rules.json) · luật cứng: [medical-release](../../rules/medical-release.md).

## Dùng khi nào

Video có lời dẫn dựng từ bài báo, bản thảo hoặc nội dung có sẵn. Motion graphics và kinetic typography làm rõ diễn biến, bằng chứng và số liệu; ưu tiên ảnh, clip và biểu đồ nguồn khi chúng giúp người xem hiểu cảnh và phù hợp phạm vi sử dụng.

- **Nguồn thời gian** là giọng đọc thu riêng.
- **Đơn vị làm việc** là cảnh dựng từ đầu.
- **Claim** gắn với lời đọc của từng cảnh.

## Quy trình theo cổng

1. **G1 · Kịch bản và claim:** storyboard (`review/STORYBOARD-*.md`, bản máy đọc `review/scenes.json`), `claims.csv`, `assets.csv`.
2. **G2 · Hướng hình:** frame tĩnh cảnh khó (P1…Pn, gửi cùng lúc) theo [tiêu chí chung](../../WORKFLOW.md#một-html-đủ-để-duyệt-hướng). Chốt ngôn ngữ hình (`EX-VIS-1`), hình giải phẫu và bản đồ với bác sĩ trước khi làm chuyển động.
3. **G2 · Giọng:** `voice/master.wav` đã duyệt → cắt tại điểm bắt đầu sóng âm, khớp các `[pause]` của kịch bản → `voice/segments/S0x.wav` + `timeline.json` (`EX-TIM-1`) → `voice/voice-track.wav`. Nghe lại hai đầu mỗi đoạn để chắc không thừa hay thiếu âm.
4. **G2 · Cue một nguồn:** mỗi cảnh có `cues.json`; sinh `cues.js` bằng `python -B -m tools.build_cues --scene-dir <dir>`. Câu dài thì tách cue ở khoảng nghỉ để phụ đề đúng `EX-TXT-1`.
5. **G3 · Dựng theo lô {work.batch} cảnh:** không dừng giữa các cảnh trong lô; giao ảnh tổng của lô. Chuyển động tính theo `min(frame, holdStartFrame)`.
6. **G3 · SFX:** `sfx_probe.py` (lấy khung chạm) → `sfx_plan.py` (danh sách cue) → lọc theo `EX-AUD-2`. Đổi timing cảnh nào thì chạy lại probe cho cảnh đó.
7. **G4 · Bản nháp:** `python -B -m tools.render_scenes --episode <id>`, rồi [video-review](../../skills/video-review/SKILL.md).
8. **Bản cuối:** Owner xác nhận tại terminal qua harness ([video-release](../../skills/video-release/SKILL.md)). Bản cuối cũ chuyển vào `build/`, không ghi đè.

Bản địa hoá: nhân bản tập → thay giọng → cắt lại đoạn → tính lại cue, phụ đề, SFX (`EX-LOC`) → render.

| File riêng của profile | Nội dung |
| --- | --- |
| `review/scenes.json` | Revision, định dạng, `voice_master`, mỗi cảnh: lời đọc, chữ trên màn hình, hình, claim, asset |
| `review/kit-*/S0x/cues.json` | Cue theo frame của cảnh (nguồn thời gian duy nhất) |
| `voice/segments/timeline.json` | Vị trí từng cảnh trên trục thời gian tổng |

## Công cụ dựng

Cảnh HTML theo Kit (`brand/components/edopi-motion-kit.js` + adapter pixi/p5/three/paper). `tools.render_scenes` cho Chromium tua từng khung qua `__edopiSeek` + `EDOPI.mediaReady()`, ffmpeg ghép với `voice-track.wav`. Cách dựng cảnh và hiệu ứng: [video-build](../../skills/video-build/SKILL.md).

## Kiểm tra

- `tools.lint_scene`, `tools.check_seek` cho từng cảnh; harness `official-timing` sau khi có giọng và cue.
- Ảnh khung 0 · ⅓ · ⅔ · giữ · cuối. Mỗi cảnh xem khoảng 3 khung nhỏ; khung giữ = khung cuối kiểm bằng so điểm ảnh, không xem bằng mắt.
- Mức Chặn / Nhắc / Tắt của từng kiểm tra ở `rules.json` (`levels`); luật cứng (claim, count-up, quyền asset, cue một nguồn) không tắt được.

## Trạng thái

**approved**. Quy trình rút từ một tập hai bản VI, EN (Owner 27–29/11/2026); xếp lại theo khuôn chung 31/12/2026.
