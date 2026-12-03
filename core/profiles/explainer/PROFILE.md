# Profile · explainer (mặc định)

Video có lời dẫn 60–120 giây dựng từ bài báo, bản thảo hoặc nội dung có sẵn. Motion graphics và kinetic typography làm rõ diễn biến, bằng chứng và số liệu; ưu tiên ảnh, clip và biểu đồ nguồn khi chúng giúp người xem hiểu cảnh và phù hợp phạm vi sử dụng.

Khung chung: [WORKFLOW.md](../../WORKFLOW.md) · style: [`brand/styles/explainer.md`](../../../brand/styles/explainer.md) · luật cứng: [medical-release.md](../../rules/medical-release.md).

## Quy trình thực tế (theo tập `tai-kham`)

1. **Kịch bản và claim:** storyboard (`review/STORYBOARD-*.md`, bản máy đọc `review/scenes.json`), `claims.csv`, `assets.csv`.
2. **Duyệt hướng hình:** HTML cảnh mẫu theo [tiêu chí chung](../../WORKFLOW.md#một-html-đủ-để-duyệt-hướng).
3. **Giọng đọc:** `voice/master.wav` đã duyệt → cắt theo khoảng lặng khớp các `[pause]` của kịch bản → `voice/segments/S0x.wav` + `timeline.json` (0.2s trước câu đầu, giữ 0.8s sau câu cuối) → `voice/voice-track.wav`.
4. **Cue một nguồn:** mỗi cảnh có `cues.json`; sinh `cues.js` bằng `python -B -m tools.build_cues --scene-dir <dir>`. Câu dài thì tách cue ở khoảng nghỉ để phụ đề ≤ 2 dòng.
5. **Dựng cảnh:** HTML theo Kit (`brand/components/edopi-motion-kit.js` + adapter pixi/p5/three/paper), chuyển động tính theo `min(frame, holdStartFrame)`.
6. **Kiểm:** `tools.lint_scene`, `tools.check_seek`, ảnh khung 0 · ⅓ · ⅔ · giữ · cuối; khung giữ = khung cuối. Harness `official-timing`.
7. **Render:** `python -B -m tools.render_scenes --episode <id>` (Chromium tua từng khung qua `__edopiSeek` + `EDOPI.mediaReady()` → ffmpeg + `voice-track.wav`); xem skill [video-release](../../skills/video-release/SKILL.md) và `episodes/tai-kham/review/RENDER-REPORT.md`.

## Nhịp duyệt và dựng

Rút từ tập `dj-suy-gian-tinh-mach` (VI, EN), Owner 27–29/11/2026. Luật hình ở [style explainer](../../../brand/styles/explainer.md); mục này chỉ nói cách làm.

- **Cổng:** G1 kịch bản → G2 frame tĩnh cảnh khó (P1…Pn, gửi cùng lúc) + giọng → G3 khung theo lô 3–6 cảnh → G4 bản nháp ([workflow](../../rules/workflow.md)). Chốt ngôn ngữ hình (`EX-VIS-1`), hình giải phẫu và bản đồ với bác sĩ trước khi làm chuyển động.
- **Dựng (G3):** không dừng giữa các cảnh trong lô; giao ảnh tổng của lô. Mỗi cảnh xem khoảng 3 khung nhỏ; khung giữ = khung cuối kiểm bằng so điểm ảnh, không xem bằng mắt.
- **Giọng:** cắt đoạn tại điểm bắt đầu sóng âm, rồi nghe lại hai đầu mỗi đoạn để chắc không thừa hay thiếu âm.
- **SFX:** `sfx_probe.py` (lấy khung chạm) → `sfx_plan.py` (danh sách cue) → lọc theo `EX-AUD-2`. Đổi timing cảnh nào thì chạy lại probe cho cảnh đó.
- **Bản địa hoá:** nhân bản tập → thay giọng → cắt lại đoạn → tính lại cue, phụ đề, SFX (`EX-LOC`) → render.
- **Bản cuối:** Owner xác nhận tại terminal qua harness. Bản cuối cũ chuyển vào `build/`, không ghi đè.

| File riêng của profile | Nội dung |
| --- | --- |
| `review/scenes.json` | Revision, định dạng, `voice_master`, mỗi cảnh: lời đọc, chữ trên màn hình, hình, claim, asset |
| `review/kit-*/S0x/cues.json` | Cue theo frame của cảnh (nguồn thời gian duy nhất) |
| `voice/segments/timeline.json` | Vị trí từng cảnh trên trục thời gian tổng |

## Chọn engine (tham khảo khi đổi engine)

Tập `tai-kham` dùng cảnh HTML theo Kit, render bằng Chromium. Bảng dưới giữ cách so engine khi cần đổi.

| Phương án | Khi đáng thử | Điểm cần xác nhận tại máy Windows |
| --- | --- | --- |
| **HyperFrames** | Tập trung HTML/CSS, typography và bố cục DOM. Đề xuất làm ứng viên đầu cho cảnh siêu âm để tận dụng cách trình bày của bản duyệt. Chuyển mô tả chuyển động sang composition theo contract của HyperFrames, với GSAP paused timeline và media do runtime điều khiển. | Kiểm tra font tiếng Việt, seek, điểm crop, bố trí media, độ khớp của frame HTML với frame render và thời gian sửa một cue. [HyperFrames engine](https://hyperframes.heygen.com/packages/engine) · [CLI](https://github.com/heygen-com/hyperframes/blob/main/docs/developers/cli.mdx) |
| **Remotion** | Hợp khi muốn thư viện React, composition tham số hóa cho nhiều tập, dùng chung scene component. `<Sequence>` tổ chức thời điểm xuất hiện, `useCurrentFrame()` điều khiển motion. | So cùng đoạn bằng ảnh/clip, font và VO như HyperFrames nếu HyperFrames vướng điểm chính hoặc React mang lại lợi ích tìm thấy từ các tập tiếp theo. Đo cả công sửa layout và khả năng chạy lại. [Sequence](https://www.remotion.dev/docs/terminology/sequence) · [Animation math](https://www.remotion.dev/docs/animation-math) |
| **Bộ sản xuất trọn gói** | OpenMontage và Cinecode là nguồn tham khảo cho duyệt theo cảnh, tiếp tục từ file và QA. Cân nhắc tích hợp khi có nhu cầu thực sự về board, nhiều provider hoặc quản lý sản xuất. | Đợt đầu ưu tiên năm skill nhẹ, một engine/tập và artefact bàn giao trong workspace. [OpenMontage](https://github.com/OpenMontageInc/OpenMontage/blob/main/skills/meta/checkpoint-protocol.md) · [Cinecode](https://github.com/sarpstar/cinecode/blob/main/SKILL.md) |

Dùng cùng một cảnh 6–10 giây, cùng asset/placeholder và một cue lời đọc. Xem trên điện thoại, seek tới các mốc theo thứ tự bất kỳ, render hai lần để so các frame đã giải mã và sửa thử một nhịp hoặc crop. Ghi tốc độ, lỗi seek/render và mức công sửa. Tiêu chí chọn là chữ và asset đọc được, đúng nhịp, dễ sửa và có thể tái render. Sau khi chọn, khóa phiên bản engine cho tập. Chuẩn khởi điểm đề xuất là **1080×1920 dọc** hoặc **1920×1080 ngang**, **30 fps**. Khi cần cả hai tỷ lệ, bố trí lại chữ, crop và vùng an toàn cho từng tỷ lệ, dùng chung dữ liệu cảnh.

## Chuyển động và lời dẫn

Thu hoặc sinh VO theo câu/cụm, nghe thử phát âm tiếng Việt và đơn vị trước khi cố định timeline. Dùng timing từ provider nếu có và đã đối chiếu với audio. Với WAV thô, dùng alignment/ASR hoặc đánh mốc tay cho các từ thực sự cần highlight. Nếu timing chỉ đáng tin theo cụm, highlight theo cụm. Tiếng Việt có thể tách một từ ghép thành nhiều âm tiết, nên gom lại theo ý trước khi dựng caption. Với footage có thoại, giữ timestamp nguồn, chốt đoạn cắt rồi ánh xạ caption sang đầu ra. Nếu đốt phụ đề bằng FFmpeg, đốt sau các lớp overlay. [Video-use, hướng dẫn gốc](https://github.com/browser-use/video-use/blob/main/SKILL.md) · [VoiceStudio, hướng dẫn agent](https://github.com/debpalash/VoiceStudio/blob/main/docs/install/agent.md)

Một beat có một điểm nhìn chính. Dẫn mắt tới ảnh hoặc đồ thị, cho chữ xuất hiện theo cụm có nghĩa, giữ trạng thái đã ổn định đủ đọc rồi mới chuyển ý. Kinetic text dùng để đặt câu hỏi, nhấn bằng chứng hoặc nối hai ý. Caption bám sát lời nói và giữ chỗ ổn định. Đồ thị và số đo giữ đúng giá trị và đơn vị. Chụp frame ở lần chữ vừa vào, lúc đọc và ở ranh giới hai cảnh để nhìn lỗi khi scrub. [Kinetic-reel, skill gốc](https://github.com/tuzhechen2005/opus-video-skills/blob/main/skills/kinetic-reel/SKILL.md) · [Claude Animation Base, hướng dẫn gốc](https://github.com/JohnHeibel/ClaudeAnimationBase/blob/main/ANIMATION_GUIDE.md)
