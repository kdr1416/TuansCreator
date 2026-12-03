---
name: video-build
description: Gate G3, both profiles. Use when building or fixing scenes or segments after G2: explainer HTML scenes with the EDOPI Kit, footage-edit overlays and B-roll in edit.json, SFX planning, self-checks, and a contact sheet per batch of 3–6 scenes for the Owner. Also use for "sửa cảnh S0x" or "chỉnh SFX".
---

# Build (cổng G3 · khung theo lô)

Dựng theo lô 3–6 cảnh/đoạn đã qua G2, tự kiểm, rồi giao ảnh tổng của lô. Không dừng giữa các cảnh trong lô. Luật hình gọi theo mã (`EX-…`) trong [style explainer](../../../brand/styles/explainer.md) hoặc [style footage-edit](../../../brand/styles/footage-edit.md). Đọc `decisions.md` và frame đã duyệt ở G2.

## explainer: cảnh HTML theo Kit

1. **Khung cảnh.** `<main class="edopi-scene">` → `.edopi-camera-rig` (các khối) → `#caption-slot`. Nạp `cues.js` → thư viện từ `node_modules` nếu cần → `brand/components/edopi-motion-kit.js` → adapter (`pixi`/`p5`/`three`/`paper`; p5-adapter nạp trước p5). Thời gian chỉ từ `window.EDOPI_SCENE_TIMING` (`T.byId`, `T.captionSpan`, `T.mark`).
2. **Khối Kit.** `clinicalMetric`, `evidenceVideo` (tua theo frame, `bleed`, `crop`), `evidenceMedia`, `schematicStage`, `captionBar`. Gắn `claimId`, `assetId`, `voiceCueId`. Màu và cỡ đọc từ token. Phần dùng chung trong tập (nền, phụ đề, icon) đặt ở `review/<kit>/_shared/`.
3. **Chuyển động.** Mọi giá trị tính theo `f = Math.min(frame, HOLD)`. Phần tử hiện đúng cue gọi tên nó. Theo `EX-MOT`; canvas tất định (hash số nguyên, không `Math.random`).
4. **Tự kiểm mỗi cảnh.**
   - `python -B -m tools.lint_scene --episode <id> --scene-dir <dir>` (0 lỗi chặn) và `python -B -m tools.check_seek --scene-dir <dir>` (PASS).
   - Lint chặn cả `MOTION_PAST_HOLD`, `FOOTAGE_TOO_SHORT` (Chromium).
   - Phụ đề: đo mọi thẻ ≤ 2 dòng, cụm đỏ không ngắt dòng (`EX-TXT-1`, `EX-TXT-3`).
   - Xem khoảng 3 khung nhỏ mỗi cảnh (vào · đọc · giữ): chữ trong vùng an toàn, khối cách phụ đề `gap`, một điểm nhấn (`EX-FOC-1`), hình hợp lý (`EX-VIS-3`).
   - Xem nhanh: `python -B -m tools.render_scenes --episode <id> --only S0x`.

## footage-edit: lớp phủ trên edit.json

1. Dựng thô: bỏ từ đệm, đoạn ≥ ~1 s, J/L cut; `python -B -m tools.lint_edit --episode <id>` tới khi hết lỗi chặn.
2. `overlays`, `captions`, `sfx` trong `edit.json` theo style footage-edit (chữ nhấn ~1 lần/5–8 s, lower-third lần đầu, B-roll giữ khung cuối ≥ 1 s). Lớp phủ tránh mặt/miệng; phóng ≤ 1.2× để che jump cut.
3. `python -B -m tools.build_edit --episode <id>`; trong `engines/remotion`: `npm run sync -- --episode <id>`, ảnh tĩnh bằng `npx remotion still`.

## SFX (cả hai profile)

1. Dò khung chạm: script `sfx_probe.py` của tập (mẫu ở `episodes/dj-suy-gian-tinh-mach/review/kit-v01-trials/`) → danh sách ứng viên.
2. Lập `sfx_plan.py`: mỗi cue `(cảnh, khung, SFX, mức, ghi chú)`; lọc theo `EX-AUD-2`, mật độ pop và mức theo `EX-AUD-3`, `EX-AUD-4` (footage-edit theo style của nó).
3. Ghi `build/sfx.json`, `review/SFX-LIST.md`. Đổi timing cảnh nào → dò lại cảnh đó.

## Giao ở G3

Mỗi lô: một ảnh tổng (contact sheet) gồm khung vào, khung đọc và khung giữ của từng cảnh, kèm ghi chú ngắn chỗ nào lệch frame G2 và vì sao. Owner duyệt → ghi mục G3 cho lô (một bản ghi `prototype` mỗi cảnh, chung `evidence`), rồi dựng lô kế. Góp ý sửa trong lô đó, gửi lại cảnh đã sửa. Đổi hướng hình → về [video-look](../video-look/SKILL.md); đổi cue → [video-voice](../video-voice/SKILL.md). Xong mọi lô → [video-review](../video-review/SKILL.md).
