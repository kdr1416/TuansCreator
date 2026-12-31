# SFX và âm thanh xuất

Áp dụng cho footage-edit. Explainer dùng `EX-AUD` ([style](../styles/explainer.md)). SFX nào đi với hiệu ứng nào: [effects](effects.md); với motion chữ nào: [text-emphasis-motion](../../core/skills/video-build/references/text-emphasis-motion.md).

- Có nhiều SFX cho video sinh động, nhưng hai tiếng phải cách nhau ≥ {lint.sfx_min_gap_sec} s, tính cả các lớp chồng nhau (lint chặn `SFX_GAP`).
- Tiếng trầm nặng có hạn trong một video (Owner 30/12/2026, lint chặn `SFX_KIND_MAX`): thụp trầm nặng (`thud`, `rumble`) ≤ {lint.sfx_kind_max.thud}, kick (`kick`, `808`) ≤ {lint.sfx_kind_max.kick}, bass ngắn, chắc (`mx-bass`) ≤ {lint.sfx_kind_max.bass}. Lint nhận loại theo tên file, nên tiếng mới phải mang tên loại của nó. Ngưỡng ở [rules.json](../../core/profiles/footage-edit/rules.json).
- Mỗi chữ nhấn hoặc icon có đúng 1 SFX (Owner 09/12/2026; đang {sfx.per_accent}), đặt bằng `on: <id overlay>`; mặc định rơi vào nhịp cuối, `beat` để chọn nhịp khác. Chưa có lint đếm, tự soát.
- Khi phải bỏ bớt, giữ theo thứ tự ưu tiên: chuyển cảnh > chữ nhấn chính > B-roll vào > thành phần mới hiện trên B-roll > lower-third.
- Khi một thành phần mới hiện trên B-roll, thêm một tiếng blip nhẹ (âm lượng ≤ {sfx.broll_volume}), chỉ khi cách SFX khác ≥ {lint.sfx_min_gap_sec} s. Nếu sát hơn thì bỏ tiếng, không dời bước hình.
- Không đặt SFX lúc B-roll rút về footage, hay ở chỗ nối B-roll mà không có gì mới hiện ra.
- Đặt đỉnh âm đúng khung hiệu ứng chạm.
- Độ to so với lời thoại tại điểm phát. Kick do Owner tự làm là mốc.

  | Nhóm | SFX tiêu biểu | Mức so với lời |
  | --- | --- | --- |
  | Impact | kick, sfx-wrong, sfx-rumble, sfx-alert-bass | {sfx.impact_db} dB |
  | Chuyển cảnh | whoosh, shimmer, swoosh, sfx-swoosh-short, sfx-alert, sfx-reveal, sfx-reveal-bass, sfx-zoom, sfx-glimmer | {sfx.transition_db} dB |
  | UI / nhỏ | pop, sfx-chime, sfx-blip | {sfx.ui_db} dB |

- Tiếng có sẵn, đủ quyền dùng: `brand/assets/sfx/sfx.csv` (cột `use`).
- File SFX đã chuẩn hoá ở `source/sfx/norm/`: cắt lặng đầu, đỉnh ≤ −1 dB, file gốc giữ nguyên. Đỉnh theo nhóm ghi trong `sfx.csv`. Build đặt thêm `volume` khi cần chỉnh cho riêng tập.
- Master {master.lufs} LUFS, đỉnh ≤ {master.peak_db} dBTP, LRA ≤ ~4 LU (khớp video TikTok tham khảo). Dùng hai bus: compressor chỉ trên giọng, SFX giữ nguyên transient. Lệnh `python -B -m tools.render_edit` ở [video-review](../../core/skills/video-review/SKILL.md).
