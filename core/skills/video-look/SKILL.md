---
name: video-look
description: Gate G2 visual half, both profiles. Use when receiving new photos or clips, choosing the episode's visual language (flat or 2.5D), drawing preview frames for hard scenes (anatomy, maps, evidence), or when the Owner asks to change the look of an approved scene.
---

# Look (cổng G2 · hướng hình)

Chốt hướng hình trên tư liệu thật trước khi dựng. Luật ở [STYLE chung](../../../brand/STYLE.md) và style của profile ([explainer](../../../brand/styles/explainer.md) · [footage-edit](../../../brand/styles/footage-edit.md)); skill này không chép luật, chỉ gọi mã luật.

## Các bước

1. **Nhận tư liệu.** Từ `source/media/inbox/` + `ghi-chu.csv` sang `source/media/approved-candidates/<ID>.<ext>`: xoá metadata; video bỏ tiếng, 30 fps, cao ≤ 1080; chỉ thu nhỏ, không AI upscale; footage HDR tone-map về BT.709 (PROFILE footage-edit). Tên gốc vào `source/media/restricted-origin-manifest.json`. Ghi `assets.csv`. Ảnh/báo từ web: `python -B -m tools.harvest_press` (mặc định `uncleared`).
2. **Nhạy cảm.** Không vết mổ hở, mô, máu. Vùng da nhạy cảm chỉ khi Owner duyệt. Người trong footage cần bằng chứng đồng ý (footage bác sĩ gửi = đã đồng ý).
3. **Ngôn ngữ hình.** Chọn phẳng hoặc 2.5D cho cả tập (`EX-VIS-1`). Liệt kê cảnh khó: hình giải phẫu, cơ chế, bản đồ, bằng chứng thật, cảnh mở đầu.
4. **Frame xem trước.** Mỗi cảnh khó một ảnh tĩnh 1080×1920 (P1…Pn) với token, font và tư liệu thật, phụ đề mẫu; khung minh hoạ dựng và chụp bằng [`tools.frame_kit`](../../../tools/frame_kit/__init__.py) (tự báo chữ đè, chữ tràn), theo [illustration](../../../brand/rules/illustration.md). Bằng chứng thật dùng ảnh chụp gốc (`EX-EVD-1`). Hình giải phẫu và bản đồ đưa vào danh sách treo cho bác sĩ/pháp lý ngay khi có frame, để duyệt trước G3. Khi hướng còn mở, so tối đa hai cách trên cùng beat. Cần xem chuyển động: một đoạn 6–10 s có scrub ([tiêu chí](../../WORKFLOW.md#một-html-đủ-để-duyệt-hướng)).
5. **footage-edit.** Thay frame cảnh khó bằng ảnh tĩnh lớp phủ mẫu (chữ nhấn, lower-third, B-roll, phụ đề) trên khung footage thật, tránh mặt và miệng.

## Giao ở G2

Gửi cùng lượt với nguồn âm của [video-voice](../video-voice/SKILL.md) nếu kịp: ảnh tổng các frame, ngôn ngữ hình đã chọn, ngoại lệ style cần ghi `overrides`, danh sách treo hình. Owner duyệt → ghi mục G2 theo từng frame (`visual_status` trong `scenes.json`, bản ghi `preview` nếu harness cần). Góp ý từng frame sửa trong vòng lặp G2, chỉ gửi lại frame đã sửa.

Lựa chọn dùng lại cho kênh (một kiểu hình, một hiệu ứng mới) đề xuất vào style của profile khi Owner duyệt; hiệu ứng mới cần demo ảnh tĩnh.
