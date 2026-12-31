# Changelog · EDOPI Health

## Chưa phát hành (25/12/2026) — tách luật hiệu ứng và hình minh hoạ

- Thêm `rules/effects` (chuyển từ hai style footage-edit) và `rules/illustration` (chuyển từ `rules/broll`, thêm tiêu chí chất lượng animation và danh sách cảnh `anim`).
- `rules/sfx`: giới hạn số lần dùng thụp trầm nặng, kick và bass ngắn trong một video (Owner 30/12/2026, lint chặn).
- `AGENTS.md` có bảng "Sửa gì đọc nấy"; bỏ phần lặp giữa `STYLE.md`, `rules/broll`, `rules/privacy` và luật cứng core.

## 0.1.0 (09/12/2026) — tách luật theo miền

- Luật footage/brand tách vào `brand/rules/`: `captions`, `accents`, `sfx`, `cut-audio`, `privacy`, `broll`; style chỉ còn bản sắc và danh mục, trỏ tới các file này.
- Thành quy tắc: phụ đề ≥ 1,2 s mọi profile (ngoại lệ hỏi đáp ngắn, lời quá ngắn); chữ nhấn xanh/đỏ viền trắng; mỗi chữ nhấn/icon đúng 1 SFX; chữ hiện đúng lúc nói, không sớm.
- Bỏ ngưỡng định lượng mật độ chữ nhấn/cụm đỏ khỏi luật chữ (giữ nguyên tắc "chữ đỏ hiếm").
- `footage-edit-punchy` và workflow v0.2: approved.
- Không đổi code, ngưỡng lint hay đầu ra build.

## Chưa phát hành (24/12/2026) — hiệu ứng ống kính

- `footage-edit-punchy` bỏ `fx: "splitcut"` (Owner 24/12/2026); tập cũ dựng lại phải bỏ hiệu ứng này.
- Thêm `fx`: `dolly`, `ghost`, `focuspull`, `spotlight`, `lightleak`; Owner duyệt 25/12/2026.

## Chưa phát hành (24/12/2026) — chữ diễn nghĩa

- `footage-edit-punchy` thêm motion `stone`, `warp`, `press`, `swell`: chữ nhấn diễn nghĩa của từ, khoảng 70% chữ nhấn, chỗ nào hợp. Owner chọn mẫu A 24/12/2026. SFX mặc định là đề xuất, nghe lại ở G3.

## Chưa phát hành (21/12/2026) — hiệu ứng trên footage

- `footage-edit-punchy` thêm `fx`: `chroma` (tách RGB thật), `cinebars` (viền điện ảnh). Owner duyệt demo 21/12/2026; bỏ `bloom`.

## Chưa phát hành (10/12/2026) — hiệu ứng cảm xúc và lời khen

- `rules/broll`: B-roll canvas chọn một phong cách cho cả tập, A · bán thực hoặc B · phẳng, dáng người (Owner 11/12/2026).
- `rules/broll` B: đổi từ vector phẳng sang minh hoạ đổ bóng mềm, dáng người tạo bằng AI theo công cụ Owner chỉ định (bỏ hướng Blender + SDXL local, 11/12/2026).
- `footage-edit-punchy` thêm `fx`: glitch, shockwave, warmglow, sunrays, heartbeat, splitcut, shine, softring, hearts, stars; motion `highlight`, `countup`; overlay `review`. Owner duyệt demo MoodDemo 10/12/2026. Lint: ánh sáng nền một lúc một cái, đổi khung không trùng, không chạy trên B-roll.
- Thêm `sfx-glimmer.wav` (SFX16, tự tổng hợp) cho tia nắng / số liệu hài lòng.
- Thêm `sfx-zoom.wav` (SFX17, tự tổng hợp bằng `original/synth_sfx.py`) cho `fx: "punchzoom"`. Owner duyệt 12/12/2026.

## Chưa phát hành (06/12/2026) — nâng cấp thư viện SFX và tách bus âm thanh

- Xoá `sfx-tick.wav` (bị lỗi sau chuẩn hoá cũ); SFX5 bỏ khỏi `sfx.csv`.
- Thêm 5 SFX mới theo nhóm cảm xúc (SFX7–SFX11); tất cả chuẩn hoá không limiter, peak theo nhóm chức năng, fade vào 3 ms:
  - `sfx-alert` (SFX7, cảnh báo, −5 dBFS) — Warning Notification / Universfield / Pixabay
  - `sfx-chime` (SFX8, tích cực/đúng, −8.8 dBFS) — Correct / DRAGON-STUDIO / Pixabay
  - `sfx-blip` (SFX9, UI/annotation, −10.3 dBFS) — Ping / DrMrSir / Pixabay
  - `sfx-reveal` (SFX10, bật mí/burst/sparkle, −5 dBFS) — Mixkit #871 / Mixkit Free License
  - `sfx-wrong` (SFX11, sai/mark:x/speedlines, −2 dBFS) — Mixkit #948 / Mixkit Free License
- `brand/styles/footage-edit-punchy.md`: thêm bảng ánh xạ hiệu ứng → SFX (flash→shimmer, punch→kick, alert→sfx-alert, check→sfx-chime, burst/sparkle→sfx-reveal, mark:x/speedlines→sfx-wrong, annotation→sfx-blip).
- `brand/styles/footage-edit.md`: SFX section thay "kick +5 dB cố định" bằng bảng nhóm chức năng (impact −4/−2 dB, chuyển cảnh −8/−5 dB, UI −12/−9 dB so với lời).
- `tools/master_audio.py`: thêm dual-bus mode (`--voice` + `--sfx`): compressor chỉ trên voice bus, SFX bus bypass compressor giữ nguyên transient, final limiter sau mix. Legacy mode (`--sfx` combined) vẫn hoạt động.

## Chưa phát hành (05/12/2026) — soát chính tả bản ghi, cắt giữ hơi thở, sửa nhỏ không render cả video

- Owner duyệt: `brand/spelling.json` (cặp chữ ASR hay ghi sai, sai → đúng; bắt đầu sệ→xệ, bụt→bụp); `lint_edit` cảnh báo `TRANSCRIPT_SPELLING` trên chữ giữ lại; video-voice soát theo danh sách, Owner bắt lỗi mới thì thêm cặp.
- Owner duyệt: chỗ cắt không cụt tiếng. Engine (`ARoll.tsx`) làm mờ âm kiểu equal-power 2 khung vào / 4 khung ra ở mọi điểm cắt. `tools/cut_breath.py` đo độ to âm gốc (10 ms); `lint_edit` cảnh báo `CUT_TIGHT` khi giọng tắt hẳn trong ≤ 0,2s sau điểm cắt (gợi ý in/out giữ phần tắt + 0,15s hơi thở), không kéo sang tiếng kế; gợi ý cắt bỏ mẩu âm dư (đuôi từ trước/đầu từ sau ≤ 0,4s trước quãng lặng); không chặn `WORD_BOUNDARY` khi điểm cắt nằm trong khoảng lặng thật. Style footage-edit thêm một dòng ở "Nhịp và cắt".
- Owner 06/12: quy tắc điểm cắt tiếng chuyển lên `STYLE.md` (mọi profile); `tools.cut_breath` soát thêm `voice/segments/*.wav` của explainer (đầu/đuôi cụt hoặc mẩu tiếng thừa).
- video-review: sửa sau góp ý kiểm bằng ảnh tĩnh/đoạn ngắn; render lại cả video chỉ khi Owner yêu cầu.
- Engine: `burst` với chữ dài (> 3 ký tự) tự nhỏ 0.58× và nâng lên; phụ đề viết tay cho phép `nói=hiện` (vd. `xử=chỉnh`) khi Owner duyệt đổi chữ.

## Chưa phát hành (04/12/2026) — phụ đề footage-edit v2

- Owner duyệt: phụ đề 86px, bóng nhẹ, đặt ngay trên đầu người nói (mép dưới y 450, `captionTop` riêng đoạn); ẩn khi có chữ nhấn, xuống đáy khi có B-roll; thẻ ≤ ~32 ký tự ngắt theo nghĩa, ≥ ~0,6s. Engine: `edit.json` `captionStyle` (opt-in, `Episode.tsx`), `build_edit` truyền `captionStyle`, `captionTop`. Thay "Trên nền B-roll giữ nguyên kiểu phụ đề" và "phụ đề giữ ở đáy" của punchy.

## Chưa phát hành (03/12/2026) — style footage-edit-punchy (candidate)

- Thêm `styles/footage-edit-punchy.md`, kế thừa footage-edit. Owner cho nới: filter footage trong khung hiệu ứng, chớp đỏ nhẹ, pop vượt ≤ 8%, chữ nhấn cách ≥ 1s, CTA do Owner tự chèn. Không dùng card; sản phẩm dùng ảnh thật. Giữ chống nháy ≤ 3 lần/giây.
- Tập chọn bằng `episode.json` → `style`. Ngưỡng lint: `core/profiles/footage-edit/styles/footage-edit-punchy.json`.
- Catalog hiệu ứng mới (`mono`, `invert`, `alert`, `speedlines`, `mark`, `sparkle`, `burst`, `spam`, `float`, `fill: blur`): Owner duyệt demo r2 (font Montserrat Black; mono/invert ≤ 1 lần mỗi video) và đã nối pipeline (`Punchy.tsx`, `build_edit`, lint `STYLE_EFFECT`, `FX_ONCE`, `FX_OVERLAP`, `FX_LENGTH`, `FLICKER_RATE`).
- Hiệu ứng khung và chữ `burst`, `spam` chỉ chạy trên footage, không trong B-roll (`FX_IN_BROLL`), cách B-roll ≥ 1.5s (`FX_BROLL_GAP`). Phụ đề giữ ở đáy.
- Góp ý bản thử (03/12/2026): `speedlines` chạy cùng chữ nhấn 2–5s (trước: 3 khung). footage-edit: B-roll kéo tới điểm cắt (`BROLL_CUT_GAP`); build bỏ fade-out ở điểm cắt và cho B-roll nối nhau mờ chồng, không lộ footage.
- B-roll minh hoạ hiện dần theo từ khoá (Owner: H1–H6 thiếu motion): bước = bản vẽ đã duyệt ẩn bớt phần, nối mờ chồng; build chặn bước sau chen vào lúc hiệu ứng vào chưa xong.
- Owner duyệt 04/12/2026 ("Áp dụng 1–4"): lint `BROLL_STATIC` (hình tự dựng tĩnh > 3s); công cụ `tools.illustration_steps` (spec `steps.json` cạnh HTML); SFX bước hình là blip ≤ 0.5, cách ≥ 0.8s hoặc bỏ; punchy `invert` thành opt-in theo tập (`opt_in` trong style JSON, lint `FX_OPT_IN`).

## Chưa phát hành (29/11/2026) — style explainer 2.0

- Owner duyệt bản 2.0 (29/11/2026).
- Viết lại `styles/explainer.md`:
  - bảng tham số §2;
  - nguyên tắc;
  - luật có mã `EX-<NHÓM>-<số>`, mức Phải/Nên;
  - mục thêm/đổi luật.
- File style tự đủ, không còn "dùng chung footage-edit trừ…". Quy trình chuyển sang `core/profiles/explainer/PROFILE.md`.
- Luật mới, Owner duyệt qua một tập VI/EN:
  - mỗi tập chọn một ngôn ngữ hình phẳng hoặc 2.5D (`EX-VIS-1`; mã cũ `hai-hoa-no-2.5d` trỏ về đây);
  - mọi cảnh trên nền lưới sáng;
  - hình người và cơ thể hợp lý;
  - bản đồ phóng vùng liên quan, có Hoàng Sa và Trường Sa;
  - bằng chứng dùng ảnh chụp gốc;
  - mỗi cảnh một chỗ đỏ;
  - cụm đỏ không bị ngắt dòng;
  - lower-third theo bác sĩ duyệt;
  - kết không CTA;
  - âm đoạn không lấn cảnh bên;
  - bản địa hoá (`EX-LOC`).
- Token mới, chỉ thêm biến; giá trị lấy từ luật đã duyệt: `--focus`, `--focus-stroke`, `--caption-font`, `--caption-size`, `--caption-max-w`, `--stage-light`, `--grid-step`, `--grid-line`.

## Chưa phát hành (27/11/2026) — quy tắc style footage-edit

- `styles/explainer.md` SFX (Owner 28/11/2026): pop thưa, khoảng một nửa số thành phần mới; kick ở giọng −4 dB, mọi tiếng khác ở giọng −7 dB.
- Owner duyệt bộ quy tắc rút từ tập footage-edit đầu tiên. `styles/footage-edit.md` lên **approved**: phụ đề Bebas Neue Pro Bold 72px xanh viền trắng, chữ nhấn 2 tầng không hộp, lower-third, catalog motion r7 + chống nháy, nền minh hoạ lưới 108px + bóng màu da, B-roll giữ khung cuối ≥ 1s và nối liền khi khe footage < 2.5s, luật SFX, master −12 LUFS / ≤ −1 dBTP.
- `styles/explainer.md` thêm mục "Dùng chung với footage-edit": phụ đề, motion, nền, SFX cho tập explainer mới; `tai-kham` giữ nguyên. Engine explainer chưa hỗ trợ.
- Catalog motion footage-edit thêm (Owner duyệt sau demo canvas): B-roll `split`; chữ nhấn `marker`, `underline`, `stack` (≤ 3 từ, không số); lớp `annotation` vòng/mũi tên nét đỏ #D7261E. Chỉ dùng khi cảnh hợp. Loại: `zoomcut`, `blur`, `wipe`, `card`, `kenburns`, rút `iris`.
- `styles/explainer.md` thêm mục "Vòng khoanh và mũi tên" (Owner yêu cầu 27/11/2026): dùng khi lời gọi tên đúng một chỗ trên hình, bác sĩ duyệt vị trí; `circle` cho vùng, `arrow` cho chi tiết nhỏ/dài; tính là điểm nhấn của cảnh, không hai cảnh liền nhau, ~1 lần/20s và ≤ 4 lần mỗi tập. Catalog motion explainer cập nhật theo footage-edit.
- Thêm thư viện `assets/sfx/` (6 SFX chuẩn hoá + bản gốc, `sfx.csv` ghi tác giả, giấy phép, sha256). Mỗi tập vẫn đăng ký lại SFX trong `assets.csv`.
- `assets/sfx/sfx-tick.wav` thay bằng bản sạch (28/11/2026, Owner duyệt): bản chuẩn hoá cũ bị limiter ép đuôi thành tiếng rè ~70 ms; bản mới một tick 0,2 s, đỉnh −1 dBFS, sha256 mới trong `sfx.csv`. Tập cũ dùng bản sao riêng nên không đổi.

## Chưa phát hành (24/11/2026)

- `STYLE.md` chỉ giữ quy tắc chung; thêm `styles/explainer.md` (nhịp, đoạn giữ 0.8s, bố cục khối, cảnh mở đầu, hài hoà) và `styles/footage-edit.md` (candidate). Nội dung đã duyệt giữ nguyên, chỉ chuyển chỗ.
- Sửa tham chiếu cũ: `FACTS.md` → `claims.csv`, `manifest.json` → `assets.csv`.
- Thêm `components/footage-edit-tokens.css` (candidate; Owner duyệt hướng tách file 24/11/2026): token `--fe-*` cho lớp phủ footage-edit, nạp sau `edopi-tokens.css`, không ghi đè token gốc. Font nhấn Be Vietnam Pro 700/800 tự host ở `fonts/be-vietnam-pro/` (OFL 1.1, đủ bộ ký tự tiếng Việt, kiểm 26/11/2026); engine Remotion chưa nạp file này.

## 0.0.1

- Tạo bố cục hồ sơ brand. Chép nguyên byte style hiện có và bộ font Barlow cùng giấy phép đi kèm.
- `STYLE.md` và `tokens.json` ở trạng thái `candidate`. Hồ sơ tokens dẫn đến bảng màu S03 hiện có. Bộ tokens/components v0.1 vẫn chưa được thiết lập.
