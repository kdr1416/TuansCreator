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

Luật ở `brand/rules/` ([cut-audio](../../../brand/rules/cut-audio.md), [captions](../../../brand/rules/captions.md), [accents](../../../brand/rules/accents.md), [broll](../../../brand/rules/broll.md), [sfx](../../../brand/rules/sfx.md)). Motion chữ nhấn punchy: [`references/text-emphasis-motion.md`](references/text-emphasis-motion.md) (chỉ đọc khi dựng/sửa chữ nhấn).

1. Dựng thô theo cut-audio; `python -B -m tools.lint_edit --episode <id>` tới khi hết lỗi chặn.
2. `overlays`, `captions`, `sfx` trong `edit.json`. Chữ nhấn khai báo `say`, SFX gắn `on: <overlay>`; bộ xếp `tools/plan_edit.py` tự tính mốc, lint báo đúng điều sẽ render. Tập có `"style"` thì theo thêm style đó.
3. Xem và sửa theo id, không đọc hay viết lại cả file: `python -B -m tools.edit --episode <id> show [ID …]` và `… apply --sheet` (JSON qua stdin, mẫu ở `tools/edit.py`): lint, ghi, build, ảnh ba khung của mục vừa đổi. Chỉ build: `python -B -m tools.build_edit --episode <id>`. `edit.json` là bản duy nhất ở gốc tập; bản cũ vào `build/history/`.

## SFX (cả hai profile)

1. explainer: dò khung chạm bằng script `sfx_probe.py` của tập → danh sách ứng viên. footage-edit: cue gắn `on` theo overlay, không cần dò.
2. Lập `sfx_plan.py`: mỗi cue `(cảnh, khung, SFX, mức, ghi chú)`; lọc theo `EX-AUD-2`, mật độ pop và mức theo `EX-AUD-3`, `EX-AUD-4` (footage-edit theo style của nó).
3. Ghi `build/sfx.json`, `review/SFX-LIST.md`. Đổi timing cảnh nào → dò lại cảnh đó.

## Giao ở G3

Mỗi lô: một ảnh tổng (contact sheet) gồm khung vào, khung đọc và khung giữ của từng cảnh, kèm ghi chú ngắn chỗ nào lệch frame G2 và vì sao. Owner duyệt → ghi mục G3 cho lô (một bản ghi `prototype` mỗi cảnh, chung `evidence`), rồi dựng lô kế. Góp ý sửa trong lô đó, gửi lại cảnh đã sửa. Đổi hướng hình → về [video-look](../video-look/SKILL.md); đổi cue → [video-voice](../video-voice/SKILL.md). Xong mọi lô → [video-review](../video-review/SKILL.md).
