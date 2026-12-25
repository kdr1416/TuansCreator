# Profile · footage-edit

Edit video từ footage quay sẵn (bác sĩ nói trước máy quay, phỏng vấn, quay tại phòng khám): cắt ghép theo lời nói, giữ nhịp, chèn B-roll, icon động, text nhấn, phụ đề, hiệu ứng vừa phải.

Trạng thái: **approved** — Owner duyệt phương án 24/11/2026; quy trình chốt 27/11/2026. Cổng và skill: [workflow](../../rules/workflow.md).

Khung chung: [WORKFLOW.md](../../WORKFLOW.md) · style: [`brand/styles/footage-edit.md`](../../../brand/styles/footage-edit.md) · luật cứng: [medical-release.md](../../rules/medical-release.md).

## Khác biệt gốc so với explainer

- **Nguồn thời gian** là tiếng gốc của footage (bản ghi lời có mốc từng từ), không phải giọng đọc thu riêng.
- **Đơn vị làm việc** là đoạn cắt (clip, in/out), không phải cảnh dựng từ đầu.
- **Claim** gắn với câu người nói *sau khi cắt ghép*; bác sĩ duyệt câu đã cắt, không chỉ bản gốc.

## Quy trình

1. **Nhận footage:** kiểm kê clip vào `assets.csv` (độ dài, người xuất hiện); quyền và đồng ý theo [privacy](../../../brand/rules/privacy.md).
   - Đổi mặt khách để ẩn danh: Higgsfield Video Face Swap ([medical-release](../../rules/medical-release.md)). Owner tự đăng nhập; mỗi clip hỏi Owner trước khi upload, ghi `decisions.md`; kết quả về `approved-candidates/`, giữ nguyên tiếng và timing để `edit.json` không đổi.
   - Footage HDR (HLG/PQ): tone-map về BT.709 SDR (zscale → linear npl 203 → bt709 + hable), đối chiếu màu trung bình với ảnh Owner chụp từ trình phát; xoá metadata → `approved-candidates/`.
2. **Bản ghi lời:** [video-voice](../../skills/video-voice/SKILL.md).
3. **Paper edit:** chọn câu trên bản ghi lời → `edit.json` (clip, in/out theo giây nguồn, câu, `claim_ids`). Bác sĩ duyệt câu sau khi cắt; pháp lý duyệt trước bản cuối.
4. **Dựng thô:** theo [cut-audio](../../../brand/rules/cut-audio.md); chốt nhịp tổng.
5. **Lớp phủ:** B-roll, icon động, text nhấn, tên người nói, phụ đề lấy từ bản ghi lời đã soát. Cue lớp phủ tính theo frame đầu ra (sinh từ `edit.json`, như `build_cues` của explainer).
6. **Âm thanh:** khử ồn nhẹ, nhạc tự hạ khi có lời; SFX và master theo [sfx](../../../brand/rules/sfx.md).
7. **Xem trước:** ảnh tổng do `python -B -m tools.edit` in ra ([video-build](../../skills/video-build/SKILL.md)); không render mp4 chỉ để nghe SFX; render nháp khi Owner yêu cầu.
8. **Nháp và bản cuối:** [video-review](../../skills/video-review/SKILL.md) rồi [video-release](../../skills/video-release/SKILL.md) (Remotion, `remotion.config.ts`: `yuv420p`, BT.709 limited).

| File riêng của profile | Nội dung |
| --- | --- |
| `source/transcript.json` | Đầu ra faster-whisper: đoạn, từ, `start`/`end` (giây nguồn), clip nguồn, sha256 file âm thanh |
| `edit.json` | Revision, danh sách đoạn: `clip`, `in`, `out`, `text` (câu sau cắt), `claim_ids`; B-roll và lớp phủ theo đoạn |
| `build/props.json` | Sinh từ `edit.json` + bản ghi lời: frame đầu ra của đoạn, phụ đề, lớp phủ (đầu vào cho Remotion) |

## Engine: Remotion dùng chung Kit

Gói riêng `engines/remotion/` (package.json và node_modules riêng; `package.json` gốc và luồng explainer không đổi). Cài và chạy: [README](../../../engines/remotion/README.md).

- Không viết lại CSS hay màu: lớp phủ dùng token, class và block của Kit → nhận diện trùng explainer.
- Lệnh render ở [video-review](../../skills/video-review/SKILL.md).

## Kiểm tra

`python -B -m tools.lint_edit --episode <id> [--json] [--strict]` đọc `edit.json` cạnh `episode.json`. Ngưỡng nằm trong [`rules.json`](rules.json) (`lint_edit`). Tập có `"style"` trong `episode.json` thì ngưỡng trong `styles/<style>.json` ghi đè lên (`INVALID_STYLE` nếu không có hoặc không kế thừa profile này). Hiệu ứng riêng của style chỉ dùng được khi style bật; lint của style ở [`footage-edit-punchy.md`](../../../brand/styles/footage-edit-punchy.md).

Trường của `edit.json`: [docs/edit-fields.md](../../../docs/edit-fields.md) (sinh từ code).

| Chặn | Cảnh báo |
| --- | --- |
| `EDIT_SCHEMA`, `IN_OUT_RANGE`, `WORD_BOUNDARY` (cắt giữa từ), `TRANSCRIPT_MISMATCH` (chữ khác lời được giữ), `CLAIM_ID_TRACE` (thiếu `claimIds` hoặc `noClaimReason`), `ASSET_UNKNOWN`, `OVERLAY_RANGE`, `ZOOM_LIMIT` > 1.5×, `SFX_RANGE`, `SFX_VOLUME`, `SFX_GAP` < 0.8s, `TRANSCRIPT_TIMEBASE`, lỗi của bộ xếp phụ đề/chữ nhấn (`tools/plan_edit.py`) | `MIN_SEGMENT` < 1s, `CLAIM_PENDING`, `ASSET_RIGHTS_PENDING`, `ZOOM_LIMIT` > 1.2×, `TEXT_OVERLAY_DENSITY` (trừ cặp `pairWith`), `TEXT_OVERLAY_LENGTH`, `CUT_TIGHT`, `TEXT_SPEECH_SYNC`, `ACCENT_UNSPOKEN`, `CAPTION_ECHO`, `CAPTION_DROPPED` (bỏ phủ định/số khỏi phụ đề), `MOTION_REPEAT`, `BROLL_HOLD` (giữ khung cuối < 1s), `BROLL_GAP` (footage giữa hai B-roll < 2.5s), `BROLL_CUT_GAP` (footage giữa B-roll và điểm cắt < 2.5s), `BROLL_STATIC` (hình tự dựng đứng yên > 3s), `PROFILE_MISMATCH` |

- `lint_scene` cho lớp phủ HTML: tắt `HOLD_DURATION_CHECK` và `MULTI_LAYER_CHOREOGRAPHY` theo `rules.json`; luật cứng (claim, count-up, quyền asset, cue một nguồn) không tắt được.
- Harness `official-timing`: thay cho `voice_master`, registration ghi `transcript_decision` và `edit_decision` (`path`, `sha256`, `status: approved`, `evidence`; `edit_decision` thêm `revision` khớp `edit.json`). Mã chặn: `edit_missing`, `edit_approval_stale`, `edit_scope_mismatch`, `transcript_missing`, `transcript_stale`. Clip thiếu bằng chứng đồng ý → cảnh báo `consent_evidence_missing`. Lấy sha256: `python -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <file>`.

Tham khảo cách làm footage: [Video-use](https://github.com/browser-use/video-use/blob/main/SKILL.md) — transcript + filmstrip, cắt theo biên lời, remap caption sang timeline đích, tự xem file đã render.
