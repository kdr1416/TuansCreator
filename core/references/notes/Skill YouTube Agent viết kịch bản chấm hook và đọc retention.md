---
categories:
  - "[[Clippings]]"
  - "[[AI Content Production]]"
tags:
  - clippings
  - youtube
  - script
  - hooks
  - retention
author:
  - Jakeschincariol
url: "https://github.com/Jakeschincariol/youtube-agent-skill"
created: 2026-11-17
published:
topics:
  - AI Content Production
  - viết kịch bản YouTube
  - hook
  - giữ chân người xem
  - lời thoại
tools:
  - Claude Code
stage:
  - Scriptwriting
  - Ideation
  - Analytics
applicability: "Cao — yt-script, yt-retention và voice.md áp dụng ngay cho kịch bản Shorts và video dài; hookscore.py chạy bằng Python thuần, không cần API key."
type: clipping
origin: muse
content_access: partial
status: processed
---

# Skill YouTube Agent viết kịch bản, chấm hook và đọc retention

## Tổng quan nhanh

Bộ 11 skill Claude chạy một kênh YouTube: viết kịch bản, chấm hook, đọc retention, cắt Shorts, làm title và thumbnail, lên lịch tuần. Tác giả Jakeschincariol, 6.212 sao, MIT, miễn phí, không cần đăng ký hay API key. Nguyên tắc chung: skill chỉ viết, người đăng; mỗi lần chạy kết thúc bằng câu hỏi "ship it, or change it?".

## Kịch bản — yt-script

- Một ý tưởng thành kịch bản: viết 5 hook theo 21 công thức trong `hooks.json`, chấm điểm bằng `hookscore.py`, giữ 2 hook tốt nhất kèm điểm số. Không bao giờ đưa chỉ một hook.
- **15 giây đầu là toàn bộ công việc.** Phải làm 3 việc: xác nhận cú click mà title đã hứa, mở một câu hỏi người xem không đóng lại được, chứng minh payoff tồn tại.
- **The turn (0:15-0:45):** nói video sẽ làm gì trong một câu, rồi bắt đầu làm ngay. Không intro kênh, không "before we get started", không kêu subscribe. Theo skill, đó là nguyên nhân phổ biến nhất gây ra cú rớt ở 0:30.
- **Thân bài:** một beat một ý, mỗi beat ghi rõ cái gì đang hiện TRÊN MÀN HÌNH, không chỉ lời nói. Talking head không có gì để nhìn thì chỉ là podcast.
- **Payoff:** đưa đúng thứ hook đã hứa, nói rõ là đang đưa ("that is the prompt, it is in the description"). **Kết:** chỉ một lời kêu gọi, không ba.
- Trả về: 2 hook tốt nhất kèm bảng điểm, kịch bản từng beat có `[ON SCREEN: ...]`, ước lượng thời lượng ở 150 từ/phút, một dòng nêu hook thắng dùng công thức nào và vì sao hợp ý tưởng này.
- 21 công thức hook: The Statistic, Someone Else's Result, The Mistake, Contrarian Flip, The Reveal, The Superlative, The Clock, I Tried It, The Question, Before and After, The Teardown, The Stack, The Warning, The List, The Receipt, The Insider, The Impossible Claim, The Comparison, The Origin, The Deadline, The Direct Address.

## Chấm hook bằng code — hookscore.py

- 5 chỉ số, mỗi cái 0-100: specificity (cụ thể, có số, không mơ hồ), address (nói thẳng với "you"), stakes (cái giá nếu bỏ qua), curiosity (khoảng trống tò mò, trừ điểm nếu hook tự giải đáp), brevity (ngắn gọn).
- Điểm cuối = 60% trung bình + 40% chỉ số yếu nhất. Cố tình dùng điểm yếu nhất làm trọng số vì một hook mạnh 4 mặt mà chết 1 mặt thì vẫn rò ở mặt chết đó, trung bình sẽ che mất.
- Hiệu chuẩn trên 74 hook short-form thật (15 giây đầu của auto-caption, top-8 và bottom-8 theo view ở 5 kênh). Tác giả nói thẳng: tách hook cố tình dở khỏi hook thật thì tốt, tách hit khỏi miss của cùng một creator thì gần như không. Điểm thấp là lý do xem lại, điểm cao không phải lời hứa.

## Lời thoại — voice.md

- Trước khi viết, skill đọc `~/.claude/youtube/voice.md`. Chưa có thì xin 3 video của chính người dùng, suy ra giọng nói rồi viết file đó.
- File gồm: nói với ai (một người cụ thể, ví dụ "người dưới 1.000 sub, làm 9 video mà không video nào quá 400 view", không phải "creators"); cách nói thật (dán transcript video hay nhất, không phải giọng mình ước); từ không bao giờ dùng ("unlock", "game-changer", "dive in"); từ quen dùng (câu cửa miệng của mình, giữ lại); điều không được tuyên bố (số không chứng minh được, kết quả không phải của mình); format của mình.
- Câu chốt của tác giả: "a script in the wrong voice is worse than no script, because they have to read it out loud" — kịch bản sai giọng còn tệ hơn không có kịch bản, vì người ta phải đọc thành tiếng.

## Giữ chân người xem — yt-retention

- Đọc file export audience retention từ YouTube Studio (Analytics → Engagement → tải "Audience retention"), chạy `retention.py`. Tác giả gọi retention graph là "phản hồi trung thực duy nhất YouTube cho bạn".
- Ba vấn đề khác nhau, ba cách sửa khác nhau:
  - **HOOK LEAK:** mất bao nhiêu trong 30 giây đầu. Dưới 25% là khỏe. Luôn sửa đầu tiên, và luôn sửa bằng 15 giây đầu của kịch bản, không phải bằng edit.
  - **CLIFFS:** rớt dốc tại một điểm: đổi chủ đề không báo trước, đọc sponsor, setup quá dài. Kèm transcript thì tool in ra đúng lúc đó đang nói gì, nhờ vậy báo cáo mới hành động được thay vì chỉ thú vị.
  - **SLIDE:** rò rỉ đều ở giữa video. Slide phẳng là vấn đề pacing, sửa bằng cách cắt, không phải viết lại.
- Trả về: một leak lớn nhất và một thay đổi cho nó, không phải danh sách năm thứ. Nếu hook leak khỏe và slide phẳng thì video ổn, vấn đề nằm ở packaging, qua `/yt-package`.

## Công cụ giữ chân hỗ trợ

- **yt-edit:** transcript thành danh sách cắt: DEAD (khoảng lặng dài hơn ngưỡng, cắt ở GIỮA để hai bên còn hơi thở), FILLER (chỉ toàn "um", "so yeah"), REPEAT (câu nói lại từ đầu). Không chạm vào media; cắt 40% trên báo cáo là 40% lời nói.
- **yt-shorts:** tìm Shorts đã có sẵn trong video dài. Đoạn 20-55 giây phải thỏa cả ba: mở đầu bằng một ý hoàn chỉnh, có một bước ngoặt (tuyên bố rồi chứng minh hoặc làm phức tạp), kết bằng một câu trọn vẹn. Viết câu đầu mới (chạy qua hookscore), chữ trên màn hình 2 giây đầu khác với lời nói, và một loop point để câu cuối dẫn về câu đầu.
- **yt-package:** title và thumbnail là một cặp, kiểm tra cắt ngắn, trùng lặp và mơ hồ. Viết riêng là lý do nửa bề mặt click nói trùng nhau.
- **yt-plan:** một tuần gồm 1 video trụ, 1 video rẻ (làm từ thứ đã có), 3 Shorts cắt từ video trụ. Ba upload trên bảy ngày, không phải bảy.

## Phân tích và ứng dụng

- Điểm mạnh nhất: mọi thứ đều đo được bằng code thay vì cảm tính — hook chấm điểm trước khi quay, retention đọc từ số thật của Studio, edit list sinh từ transcript có timecode. Voice.md là phần khác biệt lớn nhất so với prompt hook chung chung: cùng một kịch bản, đọc bằng giọng của mình mới quay được.
- Hạn chế: hookscore chỉ là heuristic, không dự đoán view; 21 công thức và từ cấm trong voice.md đều là tiếng Anh, áp vào tiếng Việt cần chỉnh nhịp và từ ngữ (giống lưu ý đã ghi trong note Sifu Yik); chưa kiểm chứng với kênh nhỏ tiếng Việt.
- Áp dụng ngay: làm voice.md cho kênh của mình trước khi viết kịch bản; dùng khung 15 giây + the turn cho Shorts Quảng Ngãi và các video giải thích; khi video rớt view, xuất retention CSV rồi phân biệt hook leak, cliff hay slide thay vì đoán.

## Chú thích của mình

Tuan gửi repo lúc 16:31 và yêu cầu tập trung vào kịch bản, lời thoại và cách giữ chân người xem.

## Những điều cần kiểm chứng

- Partial: đọc hết README, 6 file SKILL.md thuộc nhóm trọng tâm (yt-script, yt-retention, yt-plan, yt-edit, yt-shorts, voice.md), toàn bộ hooks.json (21 công thức) và phần đầu hookscore.py, retention.py. 5 skill còn lại (yt-audit, yt-comment, yt-seo, yt-chapters, yt-package, yt-viral) mới chỉ đọc qua bảng trong README. Chưa cài và chạy thử tool nào.
- Chưa kiểm chứng hookscore với hook tiếng Việt.

## Nguồn

- URL gốc: https://github.com/Jakeschincariol/youtube-agent-skill
- Tác giả: Jakeschincariol, giấy phép MIT
- Note liên quan trong vault: "Prompt 2026 Viral Post Strategist của Sifu Yik" (7 power pattern, so với 21 công thức ở đây), "Skill làm Shorts 3D phong cách RicksClips bằng three.js" (công thức hook 3 giây đầu), "Sách AI Edit Video của Huy Hiếu Lee" (3 giây đầu quyết định tất cả)
