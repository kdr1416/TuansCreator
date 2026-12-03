# Changelog · Core

## Chưa phát hành (29/11/2026) — workflow 0.2, skill theo việc

- `rules/workflow.md` 0.2: Vòng B thay bằng 4 cổng Owner + phát hành (G1 kịch bản, G2 hướng hình + âm, G3 khung theo lô 3–6 cảnh, G4 bản nháp). Bác sĩ/pháp lý gom vào danh sách treo, chỉ chặn phát hành (hình giải phẫu, bản đồ duyệt trước G3). Ánh xạ cổng sang action harness hiện có; không đổi code harness.
- Thay 7 skill theo lớp bằng 8 skill theo việc, dùng chung hai profile: `video-episode` (điểm vào), `video-script`, `video-look`, `video-voice`, `video-build`, `video-review`, `video-localize`, `video-release`. Bản cũ ở `archive/skills-2026-11-29/` (kèm bảng ánh xạ).
- `WORKFLOW.md`, hai PROFILE, `engines/remotion/README.md`, AGENTS.md trỏ sang skill mới; `sync_skills` thêm đích `.gemini/skills`.

## Chưa phát hành (29/11/2026) — đồng bộ skill

- `tools/sync_skills.py`:
  - sinh skill sang cả `.claude/skills`, `.agents/skills` và `.codex/skills`;
  - kiểm mỗi file < 12.000 ký tự;
  - thêm `--prune` để xoá bản sao không còn nguồn.
- Đã xoá bản sao `video-motion-engineering` cũ trong `.agents` và `.codex`; bản gốc vẫn ở `archive/skills-2026-11-24/`.
- AGENTS.md trỏ sang lệnh này, thay cho `style-lab/bakeoff/sync_instructions.py` đã lỗi thời.

## Chưa phát hành (24/11/2026)

- Thêm profile: `core/profiles/explainer/PROFILE.md` (mặc định) và `core/profiles/footage-edit/PROFILE.md` (candidate).
- `WORKFLOW.md` rút gọn thành khung chung (17.5k → 8.2k ký tự). Phần engine, chuyển động–lời dẫn sang profile explainer; 15 ghi chú tham khảo sang `WORKFLOW-SOURCES.md`; ghi chú ca thử sang `episodes/tai-kham/review/WORKFLOW-CA-THU.md`. Giữ anchor `#bàn-giao-và-duyệt` và `#một-html-đủ-để-duyệt-hướng` cho các skill.
- `profiles/<p>/rules.json`: bật/tắt luật `lint_scene` theo profile (luật cứng không tắt được) + ngưỡng `lint_edit`. Thêm `tools/lint_edit.py` cho `edit.json`.
- Harness: `official-timing` theo profile; `footage-edit` duyệt `transcript_decision` + `edit_decision` (`videocreator_harness/footage.py`).
- footage-edit: `tools/transcribe.py` (faster-whisper), `tools/build_edit.py` (→ `build/props.json`), `engines/remotion/` (Remotion 4.0.242, dùng Kit), skill `video-footage-edit`.
- Skill: bộ 7 skill theo 8 lớp Vòng B; tách `video-motion-engineering` → `video-voice-timing` + `video-scene-build` (bản cũ ở `archive/skills-2026-11-24/`); viết lại `video-art-direction`, `video-render-output`; sửa `video-story-director`, `video-quality-gate`; bỏ `visual.json`. `core/skills/` là nguồn duy nhất, `tools/sync_skills.py` sinh `.claude/skills/`. Thêm `tools/render_scenes.py` (render explainer bằng Chromium).
- `rules/workflow.md`: lớp 3 "Kế hoạch dựng", lớp 4 "Âm thanh" trung tính theo profile.

## 0.0.1

- Khởi tạo bố cục ba lớp. Chuyển nguyên byte các skill và ghi chú tham khảo đã có.
- Gắn `level: hard` cho các yêu cầu y khoa và quyền sử dụng đã được xác định. Phiên bản này theo dõi cấu trúc và khả năng truy vết.
