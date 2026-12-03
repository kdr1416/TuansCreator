---
name: video-voice
description: Gate G2 audio half, both profiles: the episode's time source. Use when a narration master arrives or is re-recorded, when segments must be re-cut (audio bleeding or missing at scene edges), when cues need re-timing, or for a footage transcript (faster-whisper) that the paper edit is built on.
---

# Voice (cổng G2 · nguồn thời gian)

Âm thanh là nguồn thời gian duy nhất của tập. Đọc PROFILE, `decisions.md`, lời đã duyệt ở G1 và `claims.csv`.

## explainer: giọng master → cue

1. **Duyệt master.** Owner nghe `voice/master.wav` đúng revision lời; câu có số, đơn vị, thuật ngữ đưa vào danh sách treo cho bác sĩ. Chưa duyệt thì dừng.
2. **Đăng ký.** `scenes.json` → `voice_master` (tương đối, không `..`); registration → `voice_decision` (`path`, `sha256`, `revision`, `status: approved`, `reviewer_role`, `date`, `evidence`).
3. **Cắt đoạn.** `ffmpeg -i voice/master.wav -af silencedetect=noise=-38dB:d=0.15 -f null -`, khớp khoảng lặng với `[pause]` và ranh giới cảnh. Điểm cắt đặt tại chỗ sóng âm bắt đầu, không theo ước lượng. Mỗi đoạn: `lead` trước câu đầu, `hold` sau câu cuối (`EX-TIM-1`), không lấn âm cảnh bên. **Nghe lại hai đầu mọi đoạn** (hoặc đo đỉnh 50 ms đầu/cuối) trước khi giao. Ghi `voice/segments/S0x.wav`, `CUTS.txt`, `timeline.json`, `voice/voice-track.wav` khớp frame. `tools.align_voice` chỉ dùng khi có ASR.
4. **Cue.** `cues.json` mỗi cảnh: `startFrame = round(ms × 0.03)`; cue cuối kết thúc ở `holdStartFrame = durationFrames − holdFrames`. Câu dài hơn 2 dòng phụ đề → tách cue tại mốc từ. Cue chứa số y khoa: `requiresHumanConfirmation: true` tới khi xác nhận. Sinh `cues.js` bằng `python -B -m tools.build_cues --scene-dir <dir>`, không sửa tay.
5. **Kiểm.** `python -B -m tools.lint_scene --episode <id> --scene-dir <dir>`; `python -B -m videocreator_harness check --episode <id> --action official-timing` → `eligible`.

## footage-edit: bản ghi lời

1. `python -B -m tools.transcribe --episode <id> --clip V1=source/media/approved-candidates/V1.mp4`.
2. Soát `source/transcript-review.txt`: tên riêng, thuật ngữ, số, đơn vị; sửa trong `transcript.json`, giữ mốc thời gian.
3. Sau paper edit G1: `transcript_decision` và `edit_decision` vào registration, rồi `official-timing`.

## Khi timing đổi

Cắt lại giọng hoặc đổi cue của cảnh nào thì: sinh lại `cues.js`, cập nhật mốc phụ đề, **chạy lại `sfx_probe` cho cảnh đó** ([video-build](../video-build/SKILL.md)), kiểm lại khung giữ. Giữ nguyên độ khớp hình–tiếng đã duyệt: dời mốc theo từ, không kéo giãn.

Giao ở G2: master hoặc bản ghi lời đã đăng ký, đoạn cắt, cue, kết quả harness. Đổi lời → về G1.
