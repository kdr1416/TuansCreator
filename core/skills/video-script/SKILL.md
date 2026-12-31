---
name: video-script
description: Gate G1, both profiles. Use when turning an article, notes or footage transcript into the approved script: message, hook options, narration or paper edit, claims.csv, assets.csv and rights. Also use when the Owner edits lines, adds a claim or new source material before build.
---

# Script (cổng G1)

Đọc `episode.json`, `decisions.md`, PROFILE của profile và [bàn giao chung](../../WORKFLOW.md#bàn-giao-và-duyệt). Kết quả của skill là một gói G1 Owner duyệt một lần.

## Các bước

1. **Ý chính.** Một thông điệp, đối tượng, điều người xem cần hiểu, điểm ngoặt, câu kết (CTA cuối video: {work.cta}). Giữ nguồn và vị trí nguồn cho mọi số liệu, trích dẫn, sự kiện. Kể đúng mức chứng cứ nguồn cho phép.
2. **Hook.** {work.hooks} phương án, mỗi phương án: câu đầu, khung hình đầu, điều video sẽ trả lời. Chấm 0–2 mỗi tiêu chí: rõ khi tắt tiếng, cụ thể có nguồn, vào ý trong 3–5 s, thân bài trả đúng điều hứa. Ưu tiên hình thật mở đầu.
3. **Lời.** Theo profile (bảng dưới). Đọc thành tiếng, tính thời lượng gồm khoảng nghỉ; cắt ý lặp khi vượt mục tiêu.
4. **Claim.** `claims.csv` (UTF-8 có BOM): `claim_id, scene_ids, claim, source_url, source_locator, review_note, medical_status, legal_status`. Trạng thái `pending` tới khi bác sĩ/pháp lý duyệt; đưa các điểm cần duyệt vào mục "Mở" của `decisions.md`.
5. **Tư liệu.** `assets.csv`: mỗi ảnh/clip/sơ đồ có chức năng trong cảnh, nguồn, quyền, phạm vi, riêng tư, dự phòng cho asset quan trọng chưa xác nhận. Tư liệu mới vào `source/media/inbox/` + `ghi-chu.csv` (xử lý ở [video-look](../video-look/SKILL.md)).
6. **Tự rà.** Hook, mạch, câu kết, số và đơn vị, mỗi beat có hình kể được.

## Theo profile

| | explainer | footage-edit |
| --- | --- | --- |
| Lời | Lời thoại có `[pause Nms]`; storyboard `review/STORYBOARD-<slug>.md` (cảnh · lời · chữ · hình · claim) + `review/scenes.json` (`script_revision`, mỗi cảnh `id, title, voice_segment, voice_text, on_screen, visual, claim_ids, asset_ids`) | Paper edit trên bản ghi lời (cần [video-voice](../video-voice/SKILL.md) bước footage trước): `edit.json` mỗi đoạn `clip, in, out` (giây nguồn, ranh giới từ), `text` = câu giữ lại, `claimIds` hoặc `noClaimReason`. Cắt nối không đổi nghĩa |
| Bác sĩ duyệt | Claim và cách đọc số | Câu **sau khi cắt** |

## Giao ở G1

Gửi Owner một lượt: thông điệp, hook đã chọn (và phương án còn lại), lời hoặc paper edit, thời lượng ước tính, danh sách claim và tư liệu cùng tình trạng quyền, danh sách treo. Owner duyệt → ghi mục G1 và `script_decision` (harness). Sửa lời sau G1 → mở lại G1 cho cảnh bị chạm.
