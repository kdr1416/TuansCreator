# EDOPI Health

[Hồ sơ brand](brand.json) · [STYLE.md](STYLE.md) · [tokens.json](tokens.json).
Quyền và trạng thái duyệt của tư liệu nằm trong hồ sơ từng tập.

## Sửa gì đọc nấy

Góp ý sửa nhỏ: chỉ đọc file ở dòng tương ứng, không đọc lại cả bộ theo cổng. Thêm [medical-release](../core/rules/medical-release.md) khi đụng số, claim hoặc tư liệu người bệnh.

| Việc | File |
| --- | --- |
| Cắt ghép, điểm cắt tiếng | [cut-audio](rules/cut-audio.md) |
| Phụ đề | [captions](rules/captions.md) |
| Chữ nhấn, icon, lower-third | [accents](rules/accents.md); dựng mới hoặc đổi chuyển động: [text-emphasis-motion](../core/skills/video-build/references/text-emphasis-motion.md) |
| Hiệu ứng video, chuyển cảnh | [effects](rules/effects.md) |
| Chọn B-roll, nhịp B-roll | [broll](rules/broll.md) |
| Hình minh hoạ, animation | [illustration](rules/illustration.md) |
| SFX, độ to | [sfx](rules/sfx.md) |
| Che, làm mờ, quyền dùng | [privacy](rules/privacy.md) |
| Kịch bản, lời, claim | skill `video-script` |
| Tên trường, giá trị trong `edit.json` | [edit-fields](../docs/edit-fields.md) |
