---
name: video-localize
description: Make another-language version of an approved episode (e.g. "làm bản EN"), both profiles. Use when the Owner wants the same video in a new language: clone the episode, translate on-screen text, captions and narration, re-time everything to the new voice, keep layout and motion. Gates: G1 → G2 (voice) → G4 → release.
---

# Localize (bản ngôn ngữ khác)

Luật: `EX-LOC` trong [style explainer](../../../brand/styles/explainer.md). Bản mới là một tập riêng, giữ bố cục, ngôn ngữ hình và motion đã duyệt của bản gốc.

## Các bước

1. **Nhân bản.** `episodes/<id>-<lang>/` từ tập gốc: chép cảnh, `_shared`, tư liệu, `claims.csv`, `assets.csv`, `overrides` (ghi lại lý do và người duyệt). **Không kế thừa:** giọng, cue/thời gian, phụ đề, chữ trên hình, các lần duyệt cảnh và render. Ghi mục "Nhân bản" trong `decisions.md` kèm thời lượng cho phép (vượt mục tiêu khi lời cần tự nhiên, `EX-LOC-3`). Đăng ký harness mới.
2. **Lời dịch (G1).** `review/LOI-THOAI-<LANG>.md` + `.txt`: giữ số cảnh, vị trí cụm đỏ, độ dài câu gần bản gốc. Liệt kê chỗ cần bác sĩ/pháp lý (học vị, thuật ngữ, phân loại, so sánh) vào danh sách treo. Owner duyệt.
3. **Giọng (G2).** Theo [video-voice](../video-voice/SKILL.md): cắt đoạn tại sóng âm, nghe lại hai đầu mọi đoạn. Mốc tính lại theo giọng mới; tái dùng `make_cues.py` của tập gốc nếu có, dời mốc theo từ, không kéo giãn.
4. **Thay chữ.** Chữ trên hình, nhãn, lower-third, phụ đề sang ngôn ngữ mới; nhãn "Hình minh hoạ" → "Illustration". Ảnh chụp bằng chứng giữ nguyên gốc. Đo lại mọi thẻ phụ đề (≤ 2 dòng) và chữ dài hơn bản gốc (tràn khối).
5. **Kiểm.** Lint, `check_seek`, khung giữ = khung cuối cho mọi cảnh; ảnh tổng khung giữa và khung giữ. Không cần G3 trừ khi bố cục phải đổi vì chữ dài, hoặc Owner yêu cầu.
6. **SFX.** Dò lại khung chạm toàn bộ (`sfx_probe`), lập lại `sfx_plan` với mốc mới.
7. **Bản nháp (G4)** theo [video-review](../video-review/SKILL.md), rồi [video-release](../video-release/SKILL.md).
