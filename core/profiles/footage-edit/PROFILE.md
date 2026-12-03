# Profile · footage-edit

Edit video từ footage quay sẵn (bác sĩ nói trước máy quay, phỏng vấn, quay tại phòng khám): cắt ghép theo lời nói, giữ nhịp, chèn B-roll, icon động, text nhấn, phụ đề, hiệu ứng vừa phải.

Trạng thái: **approved** — Owner duyệt phương án 24/11/2026; quy trình dưới đây chốt 27/11/2026 sau tập thử `cat-mi-han-quoc` (giao 27/11). Công cụ: `tools/transcribe.py`, `tools/lint_edit.py`, `tools/build_edit.py`, `engines/remotion/` (chạy trên Windows); skill dùng chung theo cổng ([WORKFLOW](../../WORKFLOW.md#cổng-duyệt-và-skill)): paper edit ở [`video-script`](../../skills/video-script/SKILL.md), transcript ở [`video-voice`](../../skills/video-voice/SKILL.md), dựng ở [`video-build`](../../skills/video-build/SKILL.md).

Khung chung: [WORKFLOW.md](../../WORKFLOW.md) · style: [`brand/styles/footage-edit.md`](../../../brand/styles/footage-edit.md) · luật cứng: [medical-release.md](../../rules/medical-release.md).

## Khác biệt gốc so với explainer

- **Nguồn thời gian** là tiếng gốc của footage (bản ghi lời có mốc từng từ), không phải giọng đọc thu riêng.
- **Đơn vị làm việc** là đoạn cắt (clip, in/out), không phải cảnh dựng từ đầu.
- **Claim** gắn với câu người nói *sau khi cắt ghép*; bác sĩ duyệt câu đã cắt, không chỉ bản gốc.

## Quy trình

1. **Nhận footage:** kiểm kê clip vào `assets.csv` (độ dài, người xuất hiện). Footage do bác sĩ gửi: bác sĩ và mọi người xuất hiện đã đồng ý (bác sĩ hỏi người bệnh trước khi khám) → `privacy_status=cleared`, `rights_evidence` = "Owner xác nhận: bác sĩ gửi source, người xuất hiện đã đồng ý với bác sĩ" (Owner 27/11/2026). Footage từ nguồn khác: theo hồ sơ lưu riêng của Owner; không có đồng ý thì làm mờ hoặc loại.
   - Footage HDR (HLG/PQ): tone-map về BT.709 SDR (zscale → linear npl 203 → bt709 + hable), đối chiếu màu trung bình với ảnh Owner chụp từ trình phát; xoá metadata → `approved-candidates/`.
2. **Bản ghi lời (Windows):** `faster-whisper`, timestamp từng từ → `source/transcript.json`. Soát tên riêng, thuật ngữ, số và đơn vị.
3. **Paper edit:** chọn câu trên bản ghi lời → `edit.json` (clip, in/out theo giây nguồn, câu, `claim_ids`). Bác sĩ duyệt câu sau khi cắt; pháp lý duyệt trước bản cuối.
4. **Dựng thô:** cắt ở ranh giới từ/hơi thở, bỏ từ đệm, J/L cut; chốt nhịp tổng.
5. **Lớp phủ:** B-roll, icon động, text nhấn, tên người nói, phụ đề lấy từ bản ghi lời đã soát. Cue lớp phủ tính theo frame đầu ra (sinh từ `edit.json`, như `build_cues` của explainer).
6. **Âm thanh:** khử ồn nhẹ, nhạc tự hạ khi có lời. SFX: bản chuẩn hoá ở `source/sfx/norm/` (cắt lặng đầu, đỉnh ≤ −1 dB, file gốc giữ nguyên). Master **−12 LUFS / ≤ −1 dBTP** (Owner 27/11/2026, theo video TikTok tham khảo): `acompressor=threshold=-22dB:ratio=2.5:attack=15:release=250:makeup=1` + `loudnorm=I=-12:TP=-1.5:LRA=4` 2 lượt (`linear=true`), `aresample=48000`, AAC 192k, `-c:v copy`, `-movflags +faststart`.
7. **Xem trước:** ảnh tĩnh / contact sheet (`npx remotion still`); không render mp4 chỉ để nghe SFX; render nháp khi Owner yêu cầu.
8. **QA** theo khung chung → **render** (Remotion, `remotion.config.ts`: `yuv420p`, BT.709 limited) → master âm thanh → `ffprobe` + ảnh bìa + `review/RENDER-REPORT.md`.

| File riêng của profile | Nội dung |
| --- | --- |
| `source/transcript.json` | Đầu ra faster-whisper: đoạn, từ, `start`/`end` (giây nguồn), clip nguồn, sha256 file âm thanh |
| `edit.json` | Revision, danh sách đoạn: `clip`, `in`, `out`, `text` (câu sau cắt), `claim_ids`; B-roll và lớp phủ theo đoạn |
| `build/props.json` | Sinh từ `edit.json` + bản ghi lời: frame đầu ra của đoạn, phụ đề, lớp phủ (đầu vào cho Remotion) |

## Engine: Remotion dùng chung Kit

Gói riêng `engines/remotion/` (package.json và node_modules riêng; `package.json` gốc và luồng explainer không đổi). Cài và render trên Windows.

```
engines/remotion/
  src/index.ts, src/Root.tsx      # <Composition id="Episode"> 1080×1920, 30fps; độ dài từ props
  src/kit/load-kit.ts             # import brand/components/edopi-tokens.css + edopi-motion-kit.js
  src/kit/KitBlock.tsx            # gắn block của Kit (captionBar, clinicalMetric…) và gọi .atFrame(frame)
  src/layers/ARoll.tsx, BRoll.tsx # <OffthreadVideo> theo in/out đã quy ra frame
  src/layers/Overlays.tsx         # text nhấn, icon động, tên người nói (class của Kit)
  scripts/sync-public.mjs         # chép brand/fonts + media đã duyệt của tập vào public/ (không commit)
```

- Không viết lại CSS hay màu: lớp phủ dùng token, class và block của Kit → nhận diện trùng explainer.
- Render: `npx remotion render src/index.ts Episode ../../episodes/<id>/output/final.mp4 --props=../../episodes/<id>/build/props.json`.

## Kiểm tra

`python -B -m tools.lint_edit --episode <id> [--json] [--strict]` đọc `edit.json` cạnh `episode.json`. Ngưỡng nằm trong [`rules.json`](rules.json) (`lint_edit`).

```json
{ "transcript": "source/transcript.json",
  "segments": [{ "id": "E01", "clip": "V1", "in": 12.40, "out": 18.95, "text": "câu giữ lại", "claimIds": ["C01"], "zoom": 1.0 }],
  "overlays": [{ "id": "O1", "type": "text|icon|lower-third|broll", "segment": "E01", "start": 0.5, "end": 2.0, "text": "…", "assetId": "B1" }] }
```

| Chặn | Cảnh báo |
| --- | --- |
| `EDIT_SCHEMA`, `IN_OUT_RANGE`, `WORD_BOUNDARY` (cắt giữa từ), `TRANSCRIPT_MISMATCH` (chữ khác lời được giữ), `CLAIM_ID_TRACE` (thiếu `claimIds` hoặc `noClaimReason`), `ASSET_UNKNOWN`, `OVERLAY_RANGE`, `ZOOM_LIMIT` > 1.5×, `SFX_RANGE`, `SFX_VOLUME`, `SFX_GAP` < 0.8s | `MIN_SEGMENT` < 1s, `CLAIM_PENDING`, `ASSET_RIGHTS_PENDING`, `ZOOM_LIMIT` > 1.2×, `TEXT_OVERLAY_DENSITY` < 5s (trừ cặp `pairWith`), `TEXT_OVERLAY_LENGTH` > 32 ký tự, `BROLL_HOLD` (giữ khung cuối < 1s), `BROLL_GAP` (footage giữa hai B-roll < 2.5s), `PROFILE_MISMATCH` |

- `lint_scene` cho lớp phủ HTML: tắt `HOLD_DURATION_CHECK` và `MULTI_LAYER_CHOREOGRAPHY` theo `rules.json`; luật cứng (claim, count-up, quyền asset, cue một nguồn) không tắt được.
- Harness `official-timing`: thay cho `voice_master`, registration ghi `transcript_decision` và `edit_decision` (`path`, `sha256`, `status: approved`, `evidence`; `edit_decision` thêm `revision` khớp `edit.json`). Mã chặn: `edit_missing`, `edit_approval_stale`, `edit_scope_mismatch`, `transcript_missing`, `transcript_stale`. Clip thiếu bằng chứng đồng ý → cảnh báo `consent_evidence_missing`. Lấy sha256: `python -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <file>`.

Tham khảo cách làm footage: [Video-use](https://github.com/browser-use/video-use/blob/main/SKILL.md) — transcript + filmstrip, cắt theo biên lời, remap caption sang timeline đích, tự xem file đã render.
