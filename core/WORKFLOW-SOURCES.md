# Căn cứ tham khảo cho workflow

Tách từ `WORKFLOW.md` ngày 24/11/2026; nội dung giữ nguyên.

## Căn cứ từ 15 ghi chú

Đã đọc toàn bộ 15 file và đối chiếu bản trong vault theo SHA-256. Bảng dưới chuyển từng ghi chú thành một quyết định áp dụng hoặc điều kiện sử dụng. Số lượt xem, thống kê hành vi, thời gian render và chi phí trong ghi chú mang tính tham khảo. Với các tài liệu gốc trên GitHub chỉ trả đoạn được lập chỉ mục, phần áp dụng giới hạn vào nội dung đọc được. Quy tắc render HyperFrames đối chiếu với skill cài tại máy, Remotion và FFmpeg đối chiếu tài liệu chính thức.

| Ghi chú | Dùng trong workflow |
| --- | --- |
| [Awesome Opus 5.5 Videos](<archive/pre-layer-layout/references/Awesome Opus 5.5 Videos tuyển tập prompt làm video bằng code.md>) | Bóc chữ, nhịp và cách đưa asset từ mẫu Explainers/Motion Graphics. Viết lại theo tư liệu của tập. |
| [Cinecode](<archive/pre-layer-layout/references/Cinecode làm phim bằng code từ kịch bản tới MP4.md>) | Duyệt khung đại diện trước khi dựng toàn bộ, lưu revision và việc kế tiếp, để credit cùng output. |
| [Claude Animation Base](<archive/pre-layer-layout/references/Claude Animation Base làm phim hoạt hình vẽ tay bằng code.md>) | Chia theo thứ tự đọc, giữ ý sau chuyển động, rà contact sheet. Quy tắc chữ của phim painted thuộc riêng style đó. |
| [Video hoạt hình Blender 2.5D](<archive/pre-layer-layout/references/Làm video hoạt hình 2.5D bằng code không cần vẽ tay.md>) | Căn với VO thật, soát timestamp và lời nghe sai. Độ dài shot tùy mức thông tin. |
| [Lemo Opuscar](<archive/pre-layer-layout/references/Lemo Opuscar 99 phong cách phim làm bằng code.md>) | So khung mẫu thực, ghi quy tắc đã duyệt thành nhận diện để dùng lại. Style thư viện là tham chiếu. |
| [OpenMontage](<archive/pre-layer-layout/references/OpenMontage hệ thống sản xuất video agentic mã nguồn mở.md>) | Cổng duyệt theo artefact, xem tư liệu theo cảnh và xác minh file đã render. |
| [Opus Video Skills](<archive/pre-layer-layout/references/Opus Video Skills làm video hoạt hình và kinetic typography.md>) | Chữ vào, ổn định để đọc, rồi trao tiêu điểm cho ý sau. Chuyển cảnh liên tục theo hình khi có lý do. Render theo thời gian xác định. |
| [Viral Post Strategist](<archive/pre-layer-layout/references/Prompt 2026 Viral Post Strategist của Sifu Yik.md>) | Tạo nhiều góc mở, giữ chi tiết có căn cứ, trả lời điều hook hứa. Dùng điểm để sửa hook, dữ liệu thực tế mới dùng để đánh giá hiệu quả. |
| [AI Edit Video](<archive/pre-layer-layout/references/Sách AI Edit Video của Huy Hiếu Lee.md>) | Duy trì luồng lời nói → timing → chữ/đồ họa → âm thanh sạch và QA, viết brief cụ thể theo vai trò/bối cảnh/định dạng. |
| [Skill slide web tương tác](<archive/pre-layer-layout/references/Skill biến tài liệu thành slide web tương tác HTML.md>) | HTML mở được để rà độc lập, đi tới cảnh cần nhận xét, kiểm tra tự chứa và font/media trước khi giao. |
| [Shorts 3D phong cách RicksClips](<archive/pre-layer-layout/references/Skill làm Shorts 3D phong cách RicksClips bằng three.js.md>) | Rà ảnh ở đầu/giữa/cuối nhịp, caption tránh che điều người xem cần nhìn. Công thức kể chuyện và thiết lập 3D thuộc format của repo. |
| [YouTube Agent](<archive/pre-layer-layout/references/Skill YouTube Agent viết kịch bản chấm hook và đọc retention.md>) | Viết hai ứng viên hook đáng so, ghi hình trên từng beat, một CTA. Chấm biên tập theo tiếng Việt và xem retention thực khi có. [Skill gốc](https://github.com/Jakeschincariol/youtube-agent-skill/blob/main/skills/yt-script/SKILL.md) |
| [Guide TechDaily về Lemo](<archive/pre-layer-layout/references/Tạo video hoạt hình bằng Claude Code và skill Lemo-Opuscar.md>) | Chốt format, storyboard trước render, thử đoạn ngắn để phát hiện lỗi timing, chữ và cạnh bị cắt. |
| [Video-use](<archive/pre-layer-layout/references/Video-use dựng video bằng hội thoại với coding agent.md>) | Với footage, dùng transcript + filmstrip, cắt theo biên lời, remap caption sang timeline đích và tự xem file đã render. |
| [VoiceStudio](<archive/pre-layer-layout/references/VoiceStudio làm giọng đọc và lồng tiếng chạy hoàn toàn trên máy.md>) | Ứng viên VO tiếng Việt chạy local. Nghe thử phát âm và xác nhận timing từ nguồn thực tế. Giọng clone cần sự cho phép của chủ giọng. |
