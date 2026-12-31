# Điểm cắt và nhịp

Phần đầu áp dụng mọi profile (Owner 05–06/12/2026). Phần footage-edit chỉ áp dụng cho profile đó.

## Điểm cắt tiếng

- Không cắt cụt giọng và không để sót mẩu tiếng thừa.
- Nếu giọng tắt hẳn trong ≤ {lint.cut_tail_max_sec} s sau từ cuối, giữ phần tắt đó cộng khoảng {lint.cut_tail_breath_sec} s hơi thở, không lấn sang tiếng kế tiếp.
- ASR hay lệch mốc, nên đầu hoặc cuối đoạn có thể dính đuôi từ trước hoặc đầu từ sau. Khi đó cắt vào quãng lặng.
- Lấy mốc cắt từ âm gốc, không lấy từ mốc ASR.
- Kiểm bằng `python -B -m tools.cut_breath --episode <id>`. Với footage-edit, lệnh kiểm các đoạn trong `edit.json` và lint báo `CUT_TIGHT`. Với explainer, lệnh kiểm các file `voice/segments/*.wav`.
- Nếu cố ý cắt gắt thì bỏ qua cảnh báo và ghi lý do trong `decisions.md`.

## footage-edit

- Cắt ở ranh giới từ hoặc chỗ lấy hơi, bỏ từ đệm. Khi đổi cảnh có lời thì dùng J/L cut.
- Mỗi đoạn dài tối thiểu khoảng {lint.min_segment_sec} s. Footage không có đoạn đứng yên; chỉ B-roll và thẻ kết mới có đoạn giữ khung.
- Cắt nối không được đổi nghĩa lời người nói. Bác sĩ duyệt câu sau khi cắt. Được đổi thứ tự đoạn nếu bác sĩ duyệt.
- Giữ nhận xét của bác sĩ về chỉ định của cơ sở khác, miễn là không nêu tên hay logo cơ sở đó.
- Engine làm mờ âm equal-power tại mọi điểm cắt: 3 khung lúc vào, 8 khung lúc ra. `out` đặt trong chỗ lặng sau chữ cuối; lời nối liền không có chỗ lặng thì đặt `tailFrames` (1–8) cho đoạn đó để đuôi chữ không bị nuốt. Nếu cắt bớt đầu một đoạn, sửa luôn mốc từ trong transcript.
- Căn lại mốc từ trước khi xếp phụ đề và chữ nhấn: [video-voice](../../core/skills/video-voice/SKILL.md).
