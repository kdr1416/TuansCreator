# Bản cho nhân viên, đợt 1: kế hoạch triển khai

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Một nhân viên cài một lần, tự làm video tới bản cuối và tự chỉnh cấu hình, quy tắc, skill, thư viện trên một trang web chạy ở máy mình, không cần mở terminal.

**Architecture:** `desk/` là trang web, chia thư mục theo nghiệp vụ, đọc và ghi thẳng các file đang dùng. Con số đang viết cứng trong `.md` và code gom về `brand/settings.json`; `.md` chỉ gọi tên con số. Repo của Owner vẫn là nguồn: `staff/build` chép file theo danh sách cho phép, thay các câu cần thay, đóng thành một file zip có bộ cài.

**Tech Stack:** Python 3.12 (thư viện chuẩn, numpy, Playwright để kiểm trang), HTML/JS không framework, PowerShell + winget cho bộ cài, Remotion và FFmpeg đang dùng.

**Spec:** [`docs/superpowers/specs/2026-12-31-dua-workflow-cho-nhan-vien-design.md`](../specs/2026-12-31-dua-workflow-cho-nhan-vien-design.md) (Owner duyệt 31/12/2026; file này chỉ có trên máy Owner). Khác spec một chỗ, theo góp ý của Owner sau khi duyệt: trang có thêm mục **Cấu hình**, tách khỏi Quy tắc.

# Phần 1. Cho Owner đọc

## Làm những gì

| # | Làm gì | Xong thì có |
| --- | --- | --- |
| 1 | Mỗi quy tắc máy kiểm có ba mức Tắt, Nhắc, Chặn | Đổi mức mà không sửa code |
| 2 | Cấu hình riêng của từng máy ra một file | Chạy được trên máy khác |
| 3 | Gom các con số đang khoá cứng về một file | Sửa một chỗ, máy và trợ lý cùng theo |
| 4 | Màu, kiểu chữ, vị trí chữ theo cấu hình | Đổi được diện mạo chữ |
| 5 | Phần lưu cấu hình | Kéo số, về bản mẫu, hoàn tác |
| 6 | Phần lưu quy tắc và skill | Sửa, thêm, tắt lời dặn |
| 7 | Phần thư viện | Nghe, xem, thêm, ẩn |
| 8 | Xuất bản cuối | 5 ô tích, ba khoá, nhật ký, sao lưu |
| 9 | Trang web năm mục | Dùng được mọi phần trên bằng chuột |
| 10 | Trợ lý nói lời thường | Bỏ câu đòi bác sĩ, pháp lý; ba lần dừng |
| 11 | Hình xem thử, 8 cặp A/B chọn gu | Không dùng hình bệnh nhân |
| 12 | Đóng gói | Một file zip, tự dò dữ liệu bị lọt |
| 13 | Bộ cài, cập nhật, chạy thử thật | Sẵn sàng cho 2 người thử |

Để nguyên cấu hình mẫu thì video của Owner ra y như hôm nay. Owner cũng mở được trang này trên máy mình.
Đợt 2 (Bàn dựng, hỏi lưu gu) và đợt 3 (Xưởng hiệu ứng, so bản mẫu mới, chia sẻ) có kế hoạch riêng sau.

## Thư mục chia thế nào

```
desk/                  TRANG WEB, mỗi nghiệp vụ một thư mục
├─ common/             ghi file an toàn, lịch sử, hoàn tác
├─ settings/           Cấu hình: con số, màu, bật/tắt
├─ rules/              Quy tắc và skill: lời dặn trợ lý
├─ library/            Thư viện: âm thanh, hình, hiệu ứng, kiểu chữ
├─ export/             Xem nháp, xuất bản cuối, nhật ký, sao lưu
├─ onboard/            8 cặp A/B chọn gu lần đầu
├─ web/                giao diện, mỗi mục một file
└─ tests/              kiểm tự động của trang

staff/                 PHÁT HÀNH, chỉ Owner dùng
├─ build/              đóng gói
├─ text/               câu chữ khác bản của Owner
├─ install/            bộ cài và cập nhật
├─ previews/           dựng đoạn xem thử
├─ guide/              hướng dẫn một trang
└─ tests/

local/                 RIÊNG TỪNG MÁY: cấu hình máy, lịch sử sửa (không lên git)
```

| Ai | Đụng vào đâu |
| --- | --- |
| Nhân viên | Trang web và `episodes/<tên video>/source` (bỏ footage). Trang có nút "Mở thư mục video" |
| Trợ lý | `episodes/`, đọc `brand/`, `core/`. Sửa quy tắc qua lệnh của `desk` để hoàn tác được |
| Máy | `tools/`, `engines/`, `videocreator_harness/`, `harness/`, `local/` |
| Owner | Tất cả, thêm `staff/` để phát hành |

**Chưa dời `tools/`** (34 file đang nằm chung). 146 file trong các tập cũ gọi thẳng tên ở đó, dời là hỏng việc dựng lại tập cũ. Đợt này thêm `tools/README.md` xếp 34 file theo nghiệp vụ; muốn dời thật thì làm riêng một đợt.

## Cấu hình nào đang khoá cứng, sẽ mở ra trang

Mỗi thông số trên trang có một trong ba nhãn: **Máy làm** (đổi là lần dựng sau khác ngay), **Máy kiểm** (máy soi và báo, có thêm mức Tắt, Nhắc, Chặn), **Trợ lý theo** (trợ lý đọc và làm theo, máy không ép).

| Nhóm trên trang | Chỉnh được |
| --- | --- |
| Phụ đề | Cỡ, vị trí, bóng, đi theo cụm lời nói, thời gian hiện, số chữ mỗi thẻ, kiểu chữ, màu xanh, màu đỏ |
| Chữ nhấn, icon | Vị trí, cỡ, thời gian hiện, khoảng cách, độ dài, cỡ icon |
| Cắt ghép | Đoạn ngắn nhất, khoảng thở đầu và cuối câu, không cắt giữa chữ |
| Hình chèn | Giữ bao lâu, cách nhau bao xa, ảnh đứng yên tối đa, phóng tối đa |
| Hiệu ứng | Dùng bao lâu, đi với tiếng nào, cách hình chèn bao xa, được chồng hay lặp không |
| Âm thanh | Khoảng cách, số tiếng trống, độ to từng loại, độ to cả video |
| Hình minh hoạ | Phong cách, thời gian mỗi bước, có dùng ảnh AI không |
| Video giải thích | Độ dài cảnh, khoảng nghỉ, cỡ tiêu đề và phụ đề, nhịp nhấn đỏ và khoanh |
| Cách làm việc | Số câu mở đầu để chọn, có kêu gọi cuối video không, số cảnh mỗi lô, điểm tối thiểu, các lần dừng |
| Từ ngữ | Từ đệm bị bỏ, lỗi chính tả hay gặp |

Danh sách đủ, kèm số mặc định và khoảng cho phép, ở việc 3 và 5. Câu chữ còn lại trong `.md` vẫn sửa được ở mục Quy tắc.

**Vẫn cố định, có lý do:** ba khoá (nguồn y khoa, bệnh nhân, nháy sáng 3 lần/giây); khung 1080×1920, 30 hình/giây; bề ngang phụ đề; vài khung hình làm mượt chỗ cắt (đổi dễ sinh tiếng lụp bụp); màu trong hình vẽ giải phẫu (màu ở đó mang nghĩa); kiểu chữ của chữ nhấn (nhiều hình vẽ đo theo nó).

## "Test" là gì

Là đoạn kiểm nhỏ **máy tự chạy trên code**, ví dụ: "kéo khoảng cách âm thanh thành 2 giây, tải lại trang, số có còn là 2 không". Nó giúp biết phần mới chạy đúng và phần cũ không hỏng. Nó không chấm video, và Owner hay nhân viên không phải viết hay chạy. Repo đang có sẵn 240 cái như vậy.

# Phần 2. Cho người lập trình

## Global Constraints

- Ba khoá không tắt được: `CLAIM_ID_TRACE`; không lộ thông tin bệnh nhân (`brand/rules/privacy.md` + ô tích); `FLICKER_MAX = 3`. Không thêm khoá thứ tư. Lỗi kỹ thuật vẫn chặn.
- Không có bước bác sĩ, pháp lý hay Owner duyệt trong bản nhân viên.
- **Cấu hình mẫu cho ra kết quả giống hôm nay.** Giá trị ghi trong `edit.json` của tập luôn thắng cấu hình chung.
- Mỗi thư mục một nghiệp vụ, mỗi file một việc; phần nào cũng chỉ gọi `common`, không gọi chéo nhau (trừ `onboard` → `settings`, `web` → tất cả).
- Trang chỉ nghe `127.0.0.1`, có mã phiên, không gọi ra mạng, không thêm thư viện Python.
- Mọi lần lưu đều hoàn tác được. Lưu hỏng thì file cũ còn nguyên.
- Chữ trên trang là tiếng Việt thường, không hiện mã lỗi hay tên file kỹ thuật.
- File chỉ dẫn, quy tắc, skill: dưới 12.000 ký tự.
- Không đưa lên repo hoặc vào gói: tên tập, dữ liệu tập, hình bệnh nhân, lời góp ý của Owner, tên người, công cụ nội bộ không công bố. `staff/` chỉ được chứa nội dung công khai được.
- Từ chối cài khi RAM dưới 16 GB hoặc ổ trống dưới 40 GB (cho phép sai số 1 GB RAM vì Windows báo thiếu).
- Làm trên nhánh `ban-nhan-vien`, mỗi việc một commit, không push. Test: `python -B -m tools.run_tests <file>`; trước khi giao chạy cả bộ.

## Review Focus

1. Trợ lý sửa một file trong lúc trang đang mở, rồi người dùng bấm Lưu: trang báo "đã đổi ở nơi khác", không ghi đè (việc 5, 6).
2. Bản nháp bị dựng lại, hoặc video bị sửa, sau khi người dùng đã xem: không cho xuất, nói rõ phải xem lại (việc 8).
3. Bấm biểu tượng hai lần, hoặc cổng đang bị chương trình khác chiếm: vẫn mở đúng một trang chạy được (việc 9).
4. Thư mục cài có dấu và khoảng trắng, ví dụ `Nguyễn Văn A\Video của tôi`: trang, đóng gói và render chạy bình thường (việc 9, 12, 13).
5. Mất mạng hoặc tắt máy giữa lúc cài hay cập nhật: chạy lại thì làm tiếp, bản cũ còn dùng được (việc 13).

## File Structure

| File | Nhiệm vụ |
| --- | --- |
| `videocreator_harness/profile.py` (sửa) | Kiểm và gộp `levels` |
| `tools/lint_edit.py`, `tools/lint_scene.py` (sửa) | Áp mức |
| `tools/machine.py` | Đo máy, đọc `local/machine.json` |
| `brand/settings.json`, `videocreator_harness/settings.py` | Con số dùng chung và cách đọc |
| `brand/fonts/fonts.json` | Các kiểu chữ phụ đề được chọn |
| `desk/common/store.py` | `StoreError`, ghi file, lịch sử, hoàn tác, bản mẫu |
| `desk/settings/{catalog.json, values.py}` | Tên tiếng Việt, khoảng, nơi ghi; đọc và lưu thông số |
| `desk/rules/{texts.py, skills.py}` | Lời dặn; skill |
| `desk/library/{items.py, previews/}` | Thư viện; đoạn xem thử hiệu ứng |
| `desk/export/{videos.py, release.py, flicker.py, backup.py, guard.py}` | Danh sách video; xuất và nhật ký; đo nháy; sao lưu; chặn trợ lý xuất thay |
| `desk/onboard/{taste.py, taste.json, previews/}` | 8 cặp A/B |
| `desk/__main__.py`, `desk/web/{server.py, api.py, index.html, app.js, style.css, pages/*.js}` | Mở trang; máy chủ; đường dẫn API; giao diện, mỗi mục một file |
| `staff/build/{pack.py, allow.txt, requirements.txt, requirements-voice.txt}` | Đóng gói, dò lọt |
| `staff/text/{replace.json, files/}` | Câu thay, file thay nguyên |
| `staff/install/{Cai-dat.cmd, install.ps1, update.py}` | Bộ cài và cập nhật |
| `staff/previews/make.py`, `staff/guide/HUONG-DAN.md` | Dựng đoạn xem thử; hướng dẫn |
| `tools/README.md` | 34 công cụ xếp theo nghiệp vụ |

Hạ tầng test (việc 5): `tools/run_tests.py` tìm test ở `tests/`, `desk/tests/`, `staff/tests/` (thư mục nào không có thì bỏ qua); `PACKAGES` thêm `desk`, `staff`; regex nhận tên nhiều tầng (`desk.export.release`). Thư mục test **không** có `__init__.py`, tên file test không trùng nhau. `.gitignore` là danh sách cho phép: thêm `desk/`, `staff/`, `brand/settings.json`, `brand/fonts/fonts.json`. `local/` mặc nhiên bị bỏ qua.

---

### Task 1: Ba mức Tắt, Nhắc, Chặn

**Files:** Modify `videocreator_harness/profile.py`, `tools/lint_edit.py`, `tools/lint_scene.py` · Test `tests/test_lint_levels.py`

**Interfaces:**
- Produces: khoá `"levels": {"<MÃ>": "off"|"warn"|"block"}` ở gốc `rules.json` và file style (style thắng profile); `profile.TASTE_LINT_RULES: frozenset[str]`; `profile.check_levels(data: dict) -> str | None`; `profile.merge_levels(rules: dict, style_rules: dict) -> dict[str, str]`.

`TASTE_LINT_RULES` là danh sách **được phép**, mã lạ bị từ chối: `SFX_GAP SFX_KIND_MAX FX_IN_BROLL FX_ONCE FX_OVERLAP FX_OPT_IN FX_LENGTH FX_BROLL_GAP ZOOM_LIMIT WORD_BOUNDARY MIN_SEGMENT CUT_TIGHT TRANSCRIPT_SPELLING CLAIM_PENDING ASSET_RIGHTS_PENDING TEXT_OVERLAY_LENGTH TEXT_OVERLAY_DENSITY BROLL_STATIC BROLL_HOLD BROLL_CUT_GAP BROLL_GAP CAPTION_MIN_DURATION HOLD_DURATION_CHECK SCHEMATIC_BADGE_AND_SOURCE MULTI_LAYER_CHOREOGRAPHY KIT_IMPORT_REQUIRED NO_COUNT_UP_OR_RAW_COUNTER ACCENT_REPEATED ACCENT_UNSPOKEN ACCENT_SHORT ACCENT_OVERLAP ACCENT_TAIL_ON_BROLL CAPTION_UNDER_ACCENT CAPTION_SHORT CAPTION_LINES CAPTION_DROPPED CAPTION_ON_ACCENT CAPTION_ECHO TEXT_SPEECH_SYNC MOTION_REPEAT SOURCE_CUT VOICE_LEVEL INBOX_UNUSED KEEP_ON_FOOTAGE`. `SAY_NOT_SPOKEN`, `CAPTION_MISMATCH`, `HOLD_UNTIL` là lỗi dựng nên không có. `HARD_LINT_RULES` cho `lint_scene.disabled` giữ nguyên.

- [ ] **Step 1: Chụp kết quả hiện tại** của lint trên mọi tập có `edit.json` vào thư mục tạm, để so ở Step 5.
- [ ] **Step 2: Viết test** (dùng `LintEditFixture`; edit mẫu có hai âm cách nhau 0,3 giây)

```python
def test_level_off_hides_code(self):      # levels {"SFX_GAP": "off"}  -> không có trong blockers, warnings
def test_level_warn_moves_to_warnings(self):  # "warn" -> warnings, status không phải blocked, bước planner vẫn chạy
def test_level_block_promotes_warning(self):  # {"BROLL_HOLD": "block"} -> blockers
def test_style_level_beats_profile(self):
def test_lock_cannot_be_levelled(self):
    for code in ("CLAIM_ID_TRACE", "FLICKER_RATE", "EDIT_SCHEMA", "KHONG_CO"):
        self.assertIn(code, check_levels({"levels": {code: "off"}}))
def test_lint_scene_uses_levels(self):    # {"HOLD_DURATION_CHECK": "off"}
```

- [ ] **Step 3: Chạy** `python -B -m tools.run_tests tests/test_lint_levels.py` → FAIL
- [ ] **Step 4: Viết code.** `load_profile_rules` và `load_style_rules` trả lỗi của `check_levels`. Trong `lint_edit`, áp mức ngay trong hàm `block`/`warn`, để hạ một quy tắc xuống "nhắc" không làm bỏ qua các bước kiểm sau. Trong `lint_scene`, áp ở chỗ lọc `disabled_rules`. Mức đã đặt thắng `--strict`.
- [ ] **Step 5: Chạy lại** → PASS; so với Step 1 → giống hệt. Commit.

### Task 2: Cấu hình từng máy

**Files:** Create `tools/machine.py` · Modify `tools/render_edit.py` (`LANES`), `tools/transcribe.py` (mặc định), `tools/clean_episode.py:24`, `tools/illustration_steps.py:23`, `engines/remotion/remotion.config.ts` · Test `tests/test_machine.py`

**Interfaces:**
- Produces: `load(root: Path = ROOT) -> dict` với khoá `lanes, whisper_model, device, compute_type, temp, chrome, user, backup_dir`; `measure() -> dict` (`ram_gb, free_gb, vram_gb, gpu`); `choose(m: dict) -> dict` (`tier, lanes, whisper_model, device, compute_type, refuse`); lệnh `python -B -m tools.machine [--write]`.

Không có `local/machine.json` → đúng giá trị hôm nay: 3 luồng, `large-v3`, `auto`, `auto`, `D:/Temp/remotion` khi có ổ D.

- [ ] **Step 1: Viết test**

```python
def test_missing_file_keeps_today_values(self):
def test_tiers(self):
    self.assertEqual(choose({"ram_gb": 32, "free_gb": 200, "vram_gb": 8})["lanes"], 3)
    self.assertEqual(choose({"ram_gb": 24, "free_gb": 200, "vram_gb": 6})["compute_type"], "int8_float16")
    self.assertEqual(choose({"ram_gb": 15.8, "free_gb": 200, "vram_gb": 0})["device"], "cpu")   # máy 16 GB, 1 luồng, int8, model "medium"
    self.assertIn("RAM", choose({"ram_gb": 8, "free_gb": 200, "vram_gb": 0})["refuse"])
    self.assertIn("ổ", choose({"ram_gb": 32, "free_gb": 39, "vram_gb": 8})["refuse"])
def test_user_choice_survives_write(self):  # --write giữ user, backup_dir và mục người dùng đã đổi
```

- [ ] **Step 2: Chạy** → FAIL · **Step 3: Viết code.** RAM đo bằng `ctypes` `GlobalMemoryStatusEx`, VRAM bằng `nvidia-smi` (không có → 0). Mức Vừa: 2 luồng khi RAM từ 24 GB, còn lại 1.
- [ ] **Step 4: Chạy** test của các file đã sửa → PASS; render lại một đoạn ngắn để thấy Remotion vẫn nhận thư mục tạm. Commit.

### Task 3: Gom con số về `brand/settings.json`

**Files:** Create `brand/settings.json`, `videocreator_harness/settings.py` · Modify `tools/plan_edit.py`, `tools/build_edit.py`, `tools/lint_edit.py`, `tools/lint_punchy.py`, `tools/lint_scene.py:755`, `tools/cut_breath.py`, `tools/master_edit.py`, `tools/master_audio.py`, `harness/context.py`, `core/rules/workflow.md`, `brand/AGENTS.md`, `brand/STYLE.md`, `brand/rules/{captions,accents,broll,cut-audio,effects,sfx,illustration}.md`, `brand/styles/{explainer,footage-edit,footage-edit-punchy}.md`, các skill có số ở nhóm `work` · Test `tests/test_settings.py`

**Interfaces:**
- Produces: `settings.load(root: Path = ROOT) -> dict`; `settings.resolve(name: str, root: Path, style: str | None) -> object` với `name` là `<nhóm>.<khoá>`, `lint.<khoá>` (gộp như lint: style thắng `rules.json`) hoặc `css.<token>`; `settings.fill(text: str, root, style) -> str` thay `{tên}` bằng giá trị; `settings.caption_style(edit: dict, root) -> dict`; lệnh `python -B -m videocreator_harness.settings <file.md> [--style X]` in file đã điền số.

`brand/settings.json` (chỉ giá trị; M = máy làm, K = máy kiểm, T = trợ lý theo):

| Khoá | Mặc định | Khoảng, bước | Ai | Nơi đang khoá cứng |
| --- | --- | --- | --- | --- |
| `caption.size` | 86 | 60–120, 2 | M | captions.md |
| `caption.top` (mép dưới phụ đề cách đỉnh khung) | 450 | 200–1800, 10 | M | captions.md |
| `caption.shadow`, `caption.phrase` | bật | bật/tắt | M | captions.md |
| `caption.min_sec` | 1,2 | 0,5–3, 0,1 | M | `plan_edit.CARD_MIN_SEC` |
| `caption.max_chars` | 56 | 24–80, 2 | M | `build_edit.CAPTION_MAX_CHARS` |
| `caption.font` | `bebas` | chọn trong `fonts.json` | M | việc 4 |
| `accent.top` | 260 | 100–900, 10 | M | `ACCENT_TOP`, việc 4 |
| `accent.min_sec` | 1,2 | 0,5–3, 0,1 | M | `plan_edit.ACCENT_MIN_SEC` |
| `accent.size` / `accent.icon_px` / `accent.lower_third_sec` | 150 / 240 / 3 | 80–180, 2 / 120–400, 10 / 1–8, 0,5 | T | accents.md, skill |
| `broll.zoom_max` | 1,2 | 1–1,5, 0,05 | T | broll.md |
| `effects.sec` (mỗi hiệu ứng một số) | theo effects.md | 0,3–5, 0,1 | T | effects.md |
| `effects.mono_max_sec` / `effects.speedlines_sec` | 3,5 / [2, 5] | 1–6, 0,5 | K | `lint_punchy.MAX_LEN`, `build_edit.SPEEDLINES_SEC` |
| `effects.sound` (mỗi hiệu ứng một tiếng hoặc không) | theo effects.md | chọn trong thư viện | T | bảng SFX ở effects.md |
| `sfx.impact_db` / `transition_db` / `ui_db` | [−4, −2] / [−8, −5] / [−12, −9] | −30–0, 1 | T | sfx.md |
| `sfx.broll_volume` | 0,5 | 0–1, 0,05 | T | sfx.md |
| `sfx.per_accent` | bật | bật/tắt | T | sfx.md |
| `master.lufs` / `master.peak_db` | −12 / −1 | −20–−9, 0,5 / −6–−1, 0,5 | M | `master_edit`, `master_audio` |
| `drawing.style` | hỏi mỗi video | A, B, hỏi | T | illustration.md |
| `drawing.step_sec` | 0,8 | 0,3–3, 0,1 | T | illustration.md |
| `drawing.ai_images` | chỉ khi được yêu cầu | không, khi được yêu cầu, được dùng | T | illustration.md |
| `explainer.hold_sec` | 0,8 | 0,3–2, 0,1 | K | `lint_scene` |
| `explainer.scene_sec` / `lead_sec` | [4, 7] / 0,2 | 2–15, 0,5 / 0–1, 0,1 | T | explainer.md §2 |
| `explainer.red_every_sec` / `ring_max` / `pop_rate` | [10, 12] / 4 / 0,5 | 3–60, 1 / 0–10, 1 / 0–1, 0,1 | T | explainer.md §2 |
| `explainer.kick_db` / `sfx_db` | −4 / −7 | −30–0, 1 | T | explainer.md §2 |
| `work.hooks` / `work.cta` | [2, 3] / tắt | 1–5, 1 / bật/tắt | T | skill, footage-edit-punchy.md |
| `work.batch` / `work.score_min` | [3, 6] / 80 | 1–10, 1 / 0–100, 5 | T | workflow.md, skill |
| `work.stops` (chỉ có trong gói nhân viên) | kịch bản, hình mẫu, bản nháp | bản nháp luôn có | T | việc 10 |
| `words.fillers` / `words.spoken_forms` | như code | danh sách | M | `plan_edit.CAPTION_FILLERS`, `SPOKEN_FORMS` |

Quyết định:
- **Tên hằng số Python giữ nguyên**, chỉ lấy giá trị từ `settings.load()` lúc import (`CARD_MIN_SEC = S["caption"]["min_sec"]`), nên test và `tools/edit_fields.py` không phải đổi cách gọi.
- Thiếu khoá, sai kiểu hoặc JSON hỏng → dừng, nêu tên khoá. Không âm thầm dùng số khác.
- Ngưỡng lint vẫn ở `rules.json` và file style, màu và cỡ của explainer vẫn ở `edopi-tokens.css`; không chép sang đây để khỏi có hai nguồn. `tools.cut_breath` chạy riêng thì lấy ngưỡng gộp như `lint_edit`, không lấy `DEFAULTS`.
- **`.md` gọi tên thay cho số:** "hiện ít nhất `{caption.min_sec}` giây", "cách nhau `{lint.sfx_min_gap_sec}` giây". Dữ kiện, ví dụ, ngày duyệt và số thuộc phần cố định thì để nguyên.
- **Trợ lý thấy số bằng cách nào:** `harness.context` in thêm một dòng `Thông số:` gồm giá trị của mọi tên xuất hiện trong các file ở dòng `Đọc:`, cộng nhóm `work`, đã gộp theo style của tập. Trợ lý không phải tự mở JSON rồi đoán cái nào thắng.
- **Test không phụ thuộc cấu hình người dùng đang chỉnh:** biến môi trường `VIDEO_SETTINGS` trỏ sang file khác; `run_tests` đặt nó vào `tests/fixtures/settings.json` (bản mẫu, thêm vào `.gitignore`), nếu không ai đổi cỡ chữ cũng làm hỏng test.
- Phụ đề video mới ghi `"captionStyle": "settings"`; `caption_style()` mở ra thành `size, top, shadow, phrase` cho `build_edit`, `plan_edit`, `lint_edit`. Tập cũ ghi số cụ thể thì giữ số đó.
- Đổi thông số không đụng video đã xuất. Dựng lại tập cũ sau khi đổi thì phần không ghi riêng trong tập theo số mới; trang nói rõ điều này.

- [ ] **Step 1: Chụp kết quả hiện tại:** `props.json` do `build_edit` sinh và kết quả lint của mọi tập có `edit.json`, vào thư mục tạm.
- [ ] **Step 2: Viết test**

```python
def test_defaults_equal_today(self):         # CARD_MIN_SEC 1.2, CAPTION_MAX_CHARS 56, MAX_LEN["mono"] 3.5, --target -12.0
def test_missing_key_names_it(self):         # bỏ caption.size -> ValueError có "caption.size"
def test_caption_settings_expand(self):      # "settings" -> size 86, top 450; {"size": 72} giữ nguyên
def test_min_sec_changes_plan(self):         # caption.min_sec 2.0 -> thẻ ngắn nhất kéo tới 2,0 giây
def test_lint_name_uses_style(self):         # lint.text_overlay_min_gap_sec: 5.0; punchy: 1.0
def test_every_token_resolves(self):         # mọi {tên} trong brand/, core/ tra ra giá trị
def test_context_prints_values(self):        # dòng "Thông số:" có lint.sfx_min_gap_sec khi file đọc có tên đó
```

- [ ] **Step 3: Chạy** `python -B -m tools.run_tests tests/test_settings.py` → FAIL · **Step 4: Viết code**, rồi thay số trong `.md`
- [ ] **Step 5: So chữ:** `fill()` từng `.md` với cấu hình mẫu rồi so với bản cũ trong git; chỉ được khác cách viết số (`0.8`/`0,8`). Mọi file vẫn dưới 12.000 ký tự; chạy `sync_skills`.
- [ ] **Step 6: Chạy cả bộ** → PASS; so với Step 1 → giống hệt. Commit.

### Task 4: Màu, kiểu chữ, vị trí chữ theo cấu hình

**Files:** Create `brand/fonts/fonts.json` · Modify `engines/remotion/src/{Episode.tsx, types.ts, anim/Anim.tsx}`, `engines/remotion/src/layers/{Meaning,Mood,Overlays,Punchy}.tsx`, `brand/components/edopi-tokens.css`, `tools/build_edit.py`, `tools/plan_edit.py`, `tools/frame_kit/__init__.py` · Test `tests/test_text_look.py`

**Interfaces:**
- Consumes: `settings.load`, `caption_style` (việc 3).
- Produces: `fonts.json` = `[{"id", "name", "family", "file", "license"}]` với `bebas`, `barlow`, `be-vietnam-pro`, `montserrat`; `settings.caption_font(root) -> dict`; props mới `captionFont: {family, file}` (thiếu thì dùng Bebas như hôm nay).

Quyết định:
- **Màu chữ:** hằng `RED`, `GREEN` của phụ đề và chữ nhấn đổi thành `var(--focus)`, `var(--primary)`; trang ghi thẳng hai token này. Chỗ nào cần màu dạng số (canvas, ghép độ trong) thì đọc token một lần. Màu trong hình vẽ (`anim/*.ts`, `frame_kit`) để nguyên.
- **Vị trí chữ nhấn:** khi `accent.top` khác 260, `build_edit` ghi `top` cho chữ nhấn chưa có `top` riêng; phần dựng hình không đổi. `plan_edit` đo theo cùng số.
- **Kiểu chữ phụ đề:** `Episode.tsx`, `Anim.tsx`, `plan_edit` (đo bề ngang), `frame_kit` và `--caption-font` cùng theo `caption.font`. Đo bằng đúng file font đã chọn, nếu không thẻ sẽ tràn dòng.

- [ ] **Step 1: Dựng ảnh tĩnh mốc** từ `PunchyDemo`, `MoodDemo` và 3 khung có phụ đề của một tập trên máy (không đưa vào git).
- [ ] **Step 2: Viết test:** `accent.top` 400 → props có `top` 400, chữ có `top` riêng giữ nguyên; `caption.font` `barlow` → props trỏ file Barlow và `plan_edit` đo khác Bebas; font không có trong danh sách → lỗi nêu tên; mỗi `file` trong `fonts.json` có thật và đủ dấu tiếng Việt.
- [ ] **Step 3: Chạy** → FAIL · **Step 4: Viết code** · **Step 5: Chạy** → PASS
- [ ] **Step 6: So ảnh:** cấu hình mẫu → trùng từng điểm ảnh với Step 1. Đổi màu đỏ, kiểu chữ, vị trí → xem ảnh, không tràn, không còn màu cũ ở phụ đề và chữ nhấn. Commit.

### Task 5: Lưu cấu hình

**Files:** Create `desk/__init__.py`, `desk/common/{__init__,store}.py`, `desk/settings/{__init__,values}.py`, `desk/settings/catalog.json`, `tools/README.md` · Modify `.gitignore`, `tools/run_tests.py` · Test `desk/tests/test_desk_store.py`, `desk/tests/test_desk_settings.py`, `tests/test_run_tests.py`

**Interfaces:**
- Consumes: `levels`, `TASTE_LINT_RULES` (việc 1); `settings.resolve` (việc 3); `fonts.json` (việc 4); `tools.edit.dump_like`.
- Produces (lỗi cho người dùng là `StoreError`, lời tiếng Việt):
  - `store.write(root, label: str, files: dict[str, bytes | None]) -> None` (ghi có lịch sử, `None` là xoá); `store.undo(root) -> str` (tên việc vừa lùi); `store.template(root, path: str) -> bytes | None`; `store.sha(root, path) -> str`
  - `values.list_settings(root, style: str | None) -> list[dict]`: nhóm `{name, items}`; item `{id, title, help, kind, value, options, min, max, step, unit, by, level, changed}`; `kind` là `number|range|switch|choice|color|list|map`, `by` là `machine|check|assistant`
  - `values.set_values(root, style, changes: dict[str, dict], sha: str) -> None`: `{id: {"value": …, "level": …}}`, mỗi khoá tuỳ chọn; cả lần gọi là một việc trong lịch sử
  - `values.reset(root, style, ids: list[str]) -> None`
  - lệnh cho trợ lý: `python -B -m desk.settings.values set <id>=<giá trị> [--style X]`

Quyết định:
- **Mỗi mục trong `catalog.json`** có tên tiếng Việt, một câu giải thích, loại nút, khoảng, nhãn, và `targets`: `settings:caption.size`, `lint:sfx_min_gap_sec`, `css:--focus`. Một nút ghi được nhiều nơi. Khoảng cho phép chỉ khai ở đây.
- Mục nào không có khoá tương ứng trong file thì không hiện (nhờ vậy `work.stops` chỉ hiện ở gói nhân viên).
- **Nơi ghi số và mức của lint:** đang chọn style thì ghi vào file style, không thì ghi `rules.json`. Đó luôn là giá trị thắng lúc lint. Lint gộp nông, nên đổi một loại trống phải ghi lại cả `sfx_kind_max`. Trang mặc định mở `footage-edit-punchy`.
- **Lịch sử** `local/history/<số>.json` giữ nội dung trước của từng file; lùi lần lượt từ việc mới nhất. Ghi bằng file tạm cùng thư mục rồi `os.replace`.
- **Về bản mẫu** lấy từ `template/`. Máy Owner không có thư mục này thì ẩn nút, vẫn có Hoàn tác.
- Lưu xong mục có mặt trong `docs/edit-fields.md` thì sinh lại file đó.

Thông số của lint và token, thêm vào các mục `brand/settings.json` ở việc 3:

| Tên trên trang | Khoá | Mã | Khoảng, bước |
| --- | --- | --- | --- |
| Âm thanh cách nhau ít nhất | `lint:sfx_min_gap_sec` | `SFX_GAP` | 0–5 giây, 0,1 |
| Trống đấm / trống kick / âm trầm, tối đa mỗi video | `lint:sfx_kind_max.thud/kick/bass` | `SFX_KIND_MAX` (chung một mức) | 0–10, 1 |
| Phóng to tối đa | `lint:zoom_max` + `lint:zoom_warn` (cùng số, để mức Chặn không chặn dưới số đã chọn) | `ZOOM_LIMIT` | 1–2 lần, 0,05 |
| Mỗi đoạn dài ít nhất | `lint:min_segment_sec` | `MIN_SEGMENT` | 0,3–5 giây, 0,1 |
| Khoảng thở cuối câu / tối đa / đầu câu | `lint:cut_tail_breath_sec` / `cut_tail_max_sec` / `cut_lead_sec` | `CUT_TIGHT` (chung một mức) | 0–0,5 giây, 0,01 |
| Chữ nhấn cách nhau ít nhất | `lint:text_overlay_min_gap_sec` | `TEXT_OVERLAY_DENSITY` | 0–10 giây, 0,5 |
| Chữ nhấn dài tối đa | `lint:text_overlay_max_chars` | `TEXT_OVERLAY_LENGTH` | 8–60 chữ cái, 1 |
| Hình chèn giữ ít nhất | `lint:broll_hold_min_sec` | `BROLL_HOLD` | 0,5–5 giây, 0,1 |
| Ảnh đứng yên tối đa | `lint:broll_static_max_sec` | `BROLL_STATIC` | 1–10 giây, 0,5 |
| Hai hình chèn cách nhau ít nhất | `lint:broll_footage_gap_min_sec` | `BROLL_GAP` `BROLL_CUT_GAP` | 0–10 giây, 0,5 |
| Hiệu ứng cách hình chèn ít nhất | `lint:fx_broll_gap_min_sec` | `FX_BROLL_GAP` | 0–5 giây, 0,1 |
| Giọng các đoạn lệch nhau tối đa | `lint:voice_level_max_lu` | `VOICE_LEVEL` | 1–8, 0,5 |
| Chỉ có mức: không cắt giữa chữ; mỗi hiệu ứng dùng một lần; không chồng hiệu ứng; không đặt hiệu ứng lên hình chèn; hiệu ứng không quá dài; sai chính tả | | `WORD_BOUNDARY` `FX_ONCE` `FX_OVERLAP` `FX_IN_BROLL` `FX_LENGTH` `TRANSCRIPT_SPELLING` | |
| Màu xanh / màu đỏ của chữ | `css:--primary` / `css:--focus` | | chọn màu |
| Video giải thích: cỡ tiêu đề / cỡ phụ đề / phụ đề cách đáy | `css:--headline-size` / `--caption-size` / `--caption-bottom` | | 48–110 / 48–100 / 240–500 px, 2 |
| Lỗi chính tả hay gặp | `brand/spelling.json` | | danh sách |

- [ ] **Step 1: Viết test** (thư mục tạm có `template/` giống bản đang dùng)

```python
# test_desk_settings.py
def test_set_check_changes_lint(self):       # đặt 2.0 -> lint_edit trên edit mẫu báo SFX_GAP ở mức đã chọn
def test_set_caption_size_reaches_build(self):  # caption.size 100 -> props của build_edit là 100
def test_one_kind_keeps_the_others(self):    # đổi thud -> kick, bass còn nguyên giới hạn
def test_zoom_at_limit_is_silent(self):      # zoom_max 1.5, mức Chặn, zoom 1.4 -> không báo
def test_css_changes_only_that_token(self):  # đổi --focus -> đúng một dòng khác; "red;}" -> StoreError
def test_value_out_of_range_refused(self):   # 9 giây -> StoreError, file không đổi một byte
def test_range_low_above_high_refused(self): # scene_sec [7, 4]
def test_stale_sha_refused(self):            # file đổi sau khi đọc -> StoreError "đã đổi ở nơi khác"
def test_locks_not_in_catalog(self):         # không mục nào trỏ tới FLICKER_MAX, CLAIM_ID_TRACE
def test_catalog_matches_sources(self):      # mọi target có thật, giá trị mẫu nằm trong khoảng, mọi khoá settings.json có mặt
# test_desk_store.py
def test_reset_then_undo(self):              # về mẫu, undo trả lại bản riêng
def test_three_undos_walk_back(self):
def test_path_escape_refused(self):          # "../x", "C:/x", "core/rules/medical-release.md"
# test_run_tests.py
def test_nested_module_reaches_its_test(self):  # related(["desk/settings/values.py"]) có test_desk_settings
```

- [ ] **Step 2: Chạy** → FAIL · **Step 3: Viết code** · **Step 4: Chạy** → PASS. Commit.

### Task 6: Lưu quy tắc và skill

**Files:** Create `desk/rules/{__init__,texts,skills}.py` · Test `desk/tests/test_desk_rules.py`

**Interfaces:**
- Consumes: `store.*` (việc 5); `settings.fill`, `resolve` (việc 3); `tools.sync_skills.broken_links`, `MAX_CHARS`, `main`.
- Produces:
  - `texts.list_texts(root, style) -> list[dict]`: nhóm `{name, items}`; item `{id, title, body, shown, off, locked, changed, sha}` (`shown` là `body` đã điền số)
  - `texts.save_text(root, text_id, body, sha)`, `add_text(root, title, body) -> str`, `set_off(root, text_id, off: bool)`, `reset(root, text_id)`
  - `skills.list_skills(root) -> list[dict]` (`{id, title, about, body, changed, sha}`), `save_skill(root, skill_id, body, sha)`, `reset(root, skill_id)`
  - lệnh cho trợ lý: `python -B -m desk.rules.texts save <đường dẫn> --from <file>`, `python -B -m desk.rules.skills save <tên> --from <file>`

Quyết định:
- Mỗi mục `## ` trong `brand/STYLE.md`, `brand/rules/*.md`, `brand/styles/*.md` là một quy tắc. `privacy.md` hiện ra nhưng khoá. Quy tắc tự thêm nằm ở `brand/rules/rieng.md`.
- Trang hiện chữ đã điền số; số là liên kết sang đúng ô ở mục Cấu hình. Khi sửa chữ thì thấy `{tên}`; tên không tra ra được thì không cho lưu.
- **Tắt** một quy tắc: cất mục đó sang `local/off.json`, bật lại thì trả về đúng chỗ. Trợ lý không đọc file đó.

- [ ] **Step 1: Viết test**

```python
def test_off_then_on_restores_bytes(self):
def test_added_rule_listed_and_removable(self):
def test_privacy_is_locked(self):            # save_text, set_off, reset với privacy.md -> StoreError
def test_shown_has_numbers(self):            # đổi caption.min_sec -> shown đổi, body giữ {caption.min_sec}
def test_unknown_token_refused(self):        # "{caption.sizee}" -> StoreError nêu tên
def test_broken_skill_not_saved(self):       # 12.001 ký tự; liên kết tới file không có -> file và bản sao không đổi
def test_saved_skill_is_synced(self):        # có mặt ở .claude/skills
```

- [ ] **Step 2: Chạy** → FAIL · **Step 3: Viết code** · **Step 4: Chạy** → PASS. Commit.

### Task 7: Thư viện

**Files:** Create `desk/library/{__init__,items}.py` · Test `desk/tests/test_desk_library.py`

**Interfaces:**
- Consumes: `store.write`, `StoreError`; `effects` trong file style; `brand/assets/sfx/sfx.csv`.
- Produces: `list_library(root, style) -> dict` khoá `sfx, effects, images, fonts`, mỗi món `{id, title, use, author, license, source_url, file, hidden}`; `add_item(root, kind: "sfx"|"images", name: str, data: bytes, meta: dict) -> str` (meta bắt buộc `use, author, license, source_url`; tự làm thì `license="tự làm"`, được bỏ trống `source_url`); `set_hidden(root, style, kind, item_id, hidden: bool) -> None`.

Quyết định:
- Ẩn âm thanh hoặc hình: chuyển dòng sang `sfx-an.csv` / `images-an.csv` cạnh file gốc, nên trợ lý không thấy nữa mà không cần sửa skill. File thật để nguyên, video cũ không ảnh hưởng.
- Ẩn hiệu ứng: bỏ tên khỏi `effects` của style; lint sẵn có sẽ chặn dùng. Bật lại lấy theo thứ tự của bản mẫu.
- Hình của người dùng: `brand/assets/images/` + `images.csv` cùng cột với `sfx.csv`.
- Kiểu chữ: xem và chọn cho phụ đề (ghi `caption.font`). Thêm file chữ mới để sau.

- [ ] **Step 1: Viết test**

```python
def test_add_sfx_needs_source_and_rights(self):  # thiếu license hoặc source_url -> StoreError, không có file mới
def test_added_sfx_is_48k_wav_with_sha(self):    # đưa mp3 vào, ra wav 48000 Hz, sha256 trong csv khớp file
def test_not_audio_refused(self):                # b"abc" tên a.wav; file trên 20 MB
def test_same_name_does_not_overwrite(self):
def test_hidden_sfx_leaves_csv_and_returns(self):
def test_hidden_effect_blocked_by_lint(self):    # STYLE_EFFECT khi edit còn dùng
def test_csv_keeps_bom_and_columns(self):
```

- [ ] **Step 2: Chạy** → FAIL · **Step 3: Viết code.** `ffmpeg` cắt lặng đầu, giới hạn đỉnh 0,89, xuất WAV 48 kHz; ảnh kiểm bằng Pillow · **Step 4: Chạy** → PASS. Commit.

### Task 8: Xuất bản cuối

**Files:** Create `desk/export/{__init__,videos,release,flicker,backup,guard}.py` · Test `desk/tests/test_desk_release.py`

**Interfaces:**
- Consumes: `harness.context.sections`, `approved_gate`; `lint_edit`, `lint_scene`; `machine.load()["user"|"backup_dir"]`.
- Produces:
  - `flicker.worst_second(video: Path) -> tuple[int, float]`: số lần nháy nhiều nhất trong một giây bất kỳ, và giây bắt đầu
  - `videos.list_videos(root) -> list[dict]`: `{id, title, step, draft, final, backed_up}`; `step` là một trong `Đang viết kịch bản`, `Đang làm hình mẫu`, `Đang dựng`, `Chờ bạn xem bản nháp`, `Đã xuất`
  - `videos.review(root, episode_id) -> dict`: `{draft, sha, sentences, unsourced, problems}`; `sentences` là `{said, claim, source_url, source_locator}`; `unsourced` là các câu trợ lý ghi "không cần nguồn" kèm lý do, để người xem soát
  - `release.export(root, episode_id, sha, ticks: list[str]) -> dict`; `TICKS = ("medical", "rights", "consent", "privacy", "watched")`
  - `backup.backup(root, episode_id) -> Path`
  - `guard.decide(tool_name: str, tool_input: dict) -> str | None`: lý do chặn

Quyết định:
- **Lint chạy ở tiến trình riêng** (`python -B -m tools.lint_edit …`), vì hằng số chỉ đọc cấu hình lúc khởi động; gọi thẳng trong trang đang mở sẽ kiểm theo số cũ.
- **Bản nháp** là `output/draft-g4.mp4` cho cả hai loại video. Video giải thích: bản nháp phải là đầu ra của `master_audio`, có đủ tiếng; `review` kiểm bằng `ffprobe` (1080×1920, 30 fps, có hình và tiếng, lệch nhau dưới 0,1 giây). Nhờ vậy cũng chép thẳng được.
- **`export`** kiểm theo thứ tự: đủ 5 ô; `sha` đúng file hiện tại; `edit.json` hoặc cảnh không mới hơn bản nháp; khoá 1 (không còn `CLAIM_ID_TRACE`, mọi claim đang dùng có `source_url`); khoá 3 đo trên chính file. Sau đó chép sang `output/final.mp4` qua file tạm, so sha256, bản cuối cũ chuyển vào `build/history/`.
- **Nhật ký** `episodes/<id>/release.jsonl`: `at, who, file, sha256, ticks`.
- **Đo nháy:** `ffmpeg` thu nhỏ còn 18×32 xám đủ khung. Một lần nháy ở một ô là một cặp sáng–tối ngược chiều, mỗi chiều đổi từ 10% trở lên và phía tối dưới 80%; tính khi từ 25% số ô nháy cùng lúc. Trên 3 lần mỗi giây thì khoá. Đây là cách đo gần đúng theo WCAG 2.3.1, không phải máy đo chuyên dụng.
- **Hook** chặn lệnh hoặc đường dẫn chứa `final.mp4`, `desk.export`, `release.jsonl`, `local/`, địa chỉ trang; chặn sửa `desk/`, `template/`, `tools/`, `videocreator_harness/`, `core/rules/`, `brand/rules/privacy.md`. Trợ lý xem và kiểm trên bản nháp.
- **Sao lưu** chép `source/`, `edit.json`, `decisions.md`, `episode.json`, `release.jsonl`, `output/final.mp4` sang `backup_dir/<user>/<id>/`. Chưa đặt thư mục thì trang hỏi chỗ.

- [ ] **Step 1: Viết test** (video thử tạo bằng `ffmpeg`, không dùng tập thật)

```python
def test_flicker_counts(self):               # nháy trắng đen 5 lần/giây -> > 3; 2 lần/giây -> 2; góc nhỏ nháy -> 0
def test_export_needs_five_ticks(self):      # bỏ từng ô một -> StoreError, không có final.mp4
def test_export_copies_viewed_bytes(self):   # sha256 final == sha đã xem; có dòng nhật ký với tên người
def test_rebuilt_draft_refused(self):        # đổi một byte sau review -> "xem lại bản nháp mới"
def test_edit_newer_than_draft_refused(self):
def test_claim_without_source_refused(self): # source_url rỗng, và claim không có trong claims.csv
def test_second_export_keeps_first(self):
def test_guard(self):
    self.assertTrue(decide("Bash", {"command": "cp output/draft-g4.mp4 output/final.mp4"}))
    self.assertTrue(decide("Edit", {"file_path": r"C:\x\brand\rules\privacy.md"}))
    self.assertIsNone(decide("Bash", {"command": "python -B -m tools.render_edit --episode a"}))
def test_backup_without_folder_asks(self):
def test_check_uses_setting_just_saved(self):  # đổi thông số khi trang đang mở -> review kiểm theo số mới
```

- [ ] **Step 2: Chạy** → FAIL · **Step 3: Viết code** · **Step 4: Chạy** → PASS
- [ ] **Step 5: Đo trên các `final.mp4` đã có** (chỉ đọc). Kỳ vọng không bản nào bị khoá; bản nào bị thì xem lại đoạn đó và báo Owner trước khi đổi ngưỡng. Commit.

### Task 9: Trang web năm mục

**Files:** Create `desk/__main__.py`, `desk/web/{__init__,server,api}.py`, `desk/web/{index.html, app.js, style.css}`, `desk/web/pages/{videos,settings,rules,skills,library,machine}.js` · Test `desk/tests/test_desk_server.py`, `desk/tests/test_desk_page.py`

**Interfaces:**
- Consumes: mọi hàm Produces ở việc 5, 6, 7, 8; `QuietRangeHandler`.
- Produces: `make_server(root: Path, port: int = 8770) -> ThreadingHTTPServer` (thuộc tính `token`); `python -B -m desk` mở trang; `GET /ping` → `{"app": "videocreator-desk", "root": …}`; `POST /open` mở lại trang trên trình duyệt.

| Đường dẫn | Việc |
| --- | --- |
| `GET /api/videos`, `/api/review?id=`, `/api/settings?style=`, `/api/rules?style=`, `/api/skills`, `/api/library?style=`, `/api/machine` | Đọc |
| `POST /api/settings`, `/api/text`, `/api/text/add`, `/api/text/off`, `/api/skill`, `/api/reset`, `/api/undo`, `/api/library/add`, `/api/library/hide`, `/api/export`, `/api/backup`, `/api/open-folder`, `/api/machine` | Ghi |
| `GET /file?path=` | Chỉ `episodes/*/output/*.mp4`, `brand/assets/**`, `brand/fonts/**`, `desk/library/previews/**`, `desk/onboard/previews/**` |

Quyết định:
- Mã phiên tạo mới mỗi lần chạy, chỉ nằm trong bộ nhớ và địa chỉ trang, không ghi ra file hay màn hình. Mọi đường dẫn trừ `/ping` và `/open` đòi mã. `Host` phải là `127.0.0.1:<cổng>`; `POST` đòi `Origin` cùng địa chỉ. Thân yêu cầu tối đa 30 MB.
- Cổng 8770. Đang có trang của đúng thư mục này → gọi `/open` rồi thoát. Cổng bị chương trình khác chiếm → thử 8771–8779.
- Năm mục: **Video của tôi, Cấu hình, Quy tắc, Skill, Thư viện**; "Máy này" nằm ở góc. `app.js` chỉ lo chuyển mục, gọi API, báo lỗi và Hoàn tác; mỗi mục một file trong `pages/`. Chữ người dùng chỉ hiện qua `textContent`.
- Mục Cấu hình: chọn loại video ở trên, 10 nhóm bên trái, mỗi dòng gồm tên, nút chỉnh, nhãn Máy làm / Máy kiểm / Trợ lý theo, "Đã sửa", "Về lại bản mẫu"; có ô tìm. Nút "Hoàn tác" luôn thấy. Ba khoá hiện cố định trên đầu mục Quy tắc.
- `/api/open-folder` nhận mã tập, mở `episodes/<id>` bằng Explorer; không nhận đường dẫn.
- Màn hình xuất: video bên trái, câu nói và nguồn cạnh nhau bên phải, 5 ô tích, một nút. Nút mờ khi thiếu ô hoặc còn lỗi, có lời giải thích.
- Phần "Máy này": tên người dùng, mức máy, thư mục sao lưu.

- [ ] **Step 1: Viết test máy chủ:** thiếu mã → 403; `Host` lạ → 403; `Origin` lạ → 403; `/file?path=episodes/a/source/claims.csv` và `../` → 404; video trả 206; `StoreError` → 400 kèm lời tiếng Việt; thư mục gốc tên `Nguyễn Văn A\Video của tôi` chạy được; mở lần hai khi trang đang chạy không tạo máy chủ mới; cổng bị chiếm → cổng kế.
- [ ] **Step 2: Viết test trang** (Playwright): kéo số rồi tải lại vẫn còn; gõ `1,5` được hiểu là 1,5; sửa rồi "Về lại bản mẫu" rồi "Hoàn tác"; tên quy tắc chứa `<img onerror>` hiện thành chữ; nút xuất chỉ sáng khi đủ 5 ô; không có yêu cầu nào ra ngoài `127.0.0.1`; dùng được bằng bàn phím; rộng 390 và 1280 không tràn ngang.
- [ ] **Step 3: Chạy** → FAIL · **Step 4: Viết code** · **Step 5: Chạy** → PASS
- [ ] **Step 6: Mở trang trong trình duyệt**, chụp năm mục và màn hình xuất gửi Owner xem. Commit.

### Task 10: Trợ lý nói lời thường

**Files:** Create `staff/text/replace.json`, `staff/text/files/{AGENTS.md, core/rules/workflow.md, core/rules/medical-release.md, core/skills/video-episode/SKILL.md, core/skills/video-release/SKILL.md, brand/rules/rieng.md, .claude/settings.json}` · Modify `tools/edit.py` (lệnh `undo`) · Test `staff/tests/test_staff_text.py`, `tests/test_edit.py`

**Interfaces:**
- Produces: `replace.json` = `[{"file", "old", "new"}]`, mỗi `old` phải khớp đúng một lần, nếu không việc 12 dừng (biết ngay khi Owner đổi câu gốc); `python -B -m tools.edit --episode <id> undo` trả `edit.json` về bản gần nhất trong `build/history/`, bản hiện tại cất thành `undone-<giờ>.json`.

Quyết định:
- Trong bản nhân viên, **"Owner" là người đang dùng máy** (ghi ở `AGENTS.md`). Nhờ vậy các câu "Owner duyệt" giữ nguyên, chỉ sửa câu đòi bác sĩ hoặc pháp lý ở những chỗ phụ lục A của spec đã liệt kê.
- `AGENTS.md` bản nhân viên có: bốn câu lệnh ("làm video mới", "làm tiếp", "sửa: …", "quay lại bản trước") và việc phải làm; ba lần dừng **kịch bản → vài hình mẫu → bản nháp**, theo `work.stops`, nên chọn được "làm luôn tới bản nháp"; mỗi lần dừng đưa hai lựa chọn kèm đề xuất; không nói mã, tên file hay tên cổng với người dùng; sửa cấu hình, quy tắc hoặc skill qua lệnh của `desk` (việc 5, 6), nói trước sẽ đổi gì; không xuất thay người, chỉ mời mở trang.
- `workflow.md` giữ nguyên dạng bảng "Đọc theo cổng" và mã G1–G4 bên trong, vì `harness.context` đọc bảng này; thêm `brand/rules/rieng.md` vào dòng "Mọi cổng"; G3 gộp vào đường tới bản nháp.
- Claim không còn cột duyệt: `rules.json` của gói đặt `CLAIM_PENDING: off`. Trợ lý vẫn phải ghi nguồn và vị trí trong nguồn.
- `privacy.md` ghi: footage bác sĩ gửi vào thư mục chung là đã đồng ý.
- Đưa phần gu chung đang nằm trong bộ nhớ Claude của Owner vào `brand/`, chỉ điều chưa có trong file nào, viết lại thành quy tắc, không trích lời.
- `.claude/settings.json`: `PYTHONUTF8`, hook `desk/export/guard.py` cho mọi công cụ chạy lệnh, sửa file và trình duyệt, hook `harness.context` khi mở phiên.

- [ ] **Step 1: Viết test:** áp `staff/text/` lên bản sao rồi quét `AGENTS.md`, `core/`, `brand/`: không còn `bác sĩ (hoặc|và) pháp lý`, `duyệt y khoa`, `duyệt pháp lý`, `medical_status`, `legal_status`; mọi file dưới 12.000 ký tự; `sync_skills --check` sạch; `harness.context` in được bước kế cho một tập mẫu. `undo`: hai lần lùi hai bước, hết lịch sử thì báo và không đổi file.
- [ ] **Step 2: Chạy** → FAIL · **Step 3: Viết chữ và lệnh** · **Step 4: Chạy** → PASS
- [ ] **Step 5: Thử lời thoại:** mở một phiên Claude mới trong bản sao, gõ "làm video mới" với tập mẫu `tai-kham`; đọc lại xem có từ kỹ thuật hoặc đòi duyệt không. Commit.

### Task 11: Hình xem thử và 8 cặp A/B

**Files:** Create `staff/previews/make.py` (chỉ chạy ở máy Owner), `desk/library/previews/<tên>.mp4`, `desk/onboard/{__init__,taste}.py`, `desk/onboard/taste.json`, `desk/onboard/previews/<số>-{a,b}.mp4`, `desk/web/pages/onboard.js` · Modify `desk/web/api.py` (`GET /api/taste`, `POST /api/taste`) · Test `desk/tests/test_desk_taste.py`

**Interfaces:**
- Consumes: `values.set_values` (việc 5); `PUNCHY_DEMO_STARTS`, `MOOD_DEMO_STILLS`.
- Produces: `taste.json` = `[{"id", "question", "setting", "a", "b"}]`.

Nền xem thử là bản render của `FigureDemo` (hình vẽ), đặt vào `public/demo/V1.mp4` để `PunchyDemo` chạy mà không cần footage thật.

| Câu hỏi | Thông số (`lint:`) | A | B |
| --- | --- | --- | --- |
| Âm thanh dày hay thưa | `sfx_min_gap_sec` | 0,8 | 2 |
| Tiếng trống đấm | `sfx_kind_max.thud` | 2 | 0 |
| Phóng to mạnh hay nhẹ | `zoom_max` | 1,5 | 1,2 |
| Chữ nhấn dày hay thưa | `text_overlay_min_gap_sec` | 1 | 4 |
| Chữ nhấn dài hay ngắn | `text_overlay_max_chars` | 32 | 18 |
| Hình chèn đổi nhanh hay chậm | `broll_hold_min_sec` | 1 | 2 |
| Khoảng nghỉ giữa hai hình chèn | `broll_footage_gap_min_sec` | 2,5 | 5 |
| Hiệu ứng sát hay xa hình chèn | `fx_broll_gap_min_sec` | 1,5 | 3 |

- [ ] **Step 1: Viết test:** mọi hiệu ứng trong style có file xem thử; mỗi cặp trỏ tới thông số có thật và nằm trong khoảng cho phép; chọn B cả 8 → 8 giá trị đổi trong một lần lưu, một lần "Hoàn tác" trả lại hết; bỏ qua giữa chừng → không đổi gì.
- [ ] **Step 2: Chạy** → FAIL · **Step 3: Dựng đoạn xem thử** (cao 640, dưới 4 giây, tổng dưới 40 MB) và viết phần trang: hiện ở lần mở đầu, bỏ qua được, làm lại được ở mục Cấu hình.
- [ ] **Step 4: Chạy** → PASS; xem ảnh tổng của mọi đoạn để chắc không có hình thật. Commit code; MP4 nằm ngoài git như media khác.

### Task 12: Đóng gói

**Files:** Create `staff/__init__.py`, `staff/build/{__init__,pack}.py`, `staff/build/{allow.txt, requirements.txt, requirements-voice.txt}` · Test `staff/tests/test_staff_pack.py`

**Interfaces:**
- Consumes: `staff/text/` (việc 10), các đoạn xem thử (việc 11).
- Produces: `build(out: Path, version: str, bebas: bool = False) -> Path` (zip); `leaks(folder: Path, words: list[str]) -> list[str]`; trong gói có `template/` và `manifest.json` (`{"version", "files": {đường dẫn: sha256}}`). Lệnh: `python -B -m staff.build.pack --out <thư mục> --version 1.0.0 [--bebas]`.

Quyết định:
- `allow.txt` là danh sách được chép; ngoài danh sách thì không chép. Không có `episodes/`, `engines/remotion/public/`, `node_modules/`, `.venv/`, `brand/refs/`, `docs/superpowers/`, `core/archive/`, `harness/episodes/`, công cụ nội bộ và test của chúng, `staff/` (trừ bộ cài và hướng dẫn, đặt ở gốc gói), `local/`.
- `leaks` chặn khi gói có: tên bất kỳ thư mục nào trong `episodes/` trừ `tai-kham` (đọc lúc đóng gói, không ghi sẵn trong code); file hình, video, âm thanh ngoài `brand/assets/`, `brand/fonts/`, `desk/library/previews/`, `desk/onboard/previews/`, `engines/remotion/src/demo/sfx/`; đường dẫn `D:\` hoặc `C:\Users\` ngoài `tools/machine.py` và `remotion.config.ts`; các từ trong `build/staff-words.txt` (nằm ngoài git, Owner tự giữ).
- Kiểu chữ: gói đặt `caption.font` là `barlow` (**Barlow Bold**, OFL, đủ dấu tiếng Việt), bỏ dòng `bebas` khỏi `fonts.json`, bỏ file font. `--bebas` chỉ dùng khi đã kiểm giấy phép.
- `requirements.txt`: `numpy==2.2.6 pillow==13.0.0 playwright==1.65.2`. `requirements-voice.txt` cho `.venv`: `faster-whisper==1.2.1 ctranslate2==4.9.1 torch==2.11.0 torchaudio==2.11.0 transformers==5.27.0`.

- [ ] **Step 1: Viết test:** gói từ một repo giả có tên tập trong một chú thích → dừng và chỉ đúng file, dòng; ảnh lạc trong `brand/` → dừng; `old` không khớp → dừng; `template/` giống hệt các file sửa được; không có `--bebas` thì gói không chứa file Bebas, và một khung có phụ đề vẫn dựng được; đích có dấu và khoảng trắng.
- [ ] **Step 2: Chạy** → FAIL · **Step 3: Viết code** · **Step 4: Chạy** → PASS
- [ ] **Step 5: Đóng gói thật**, kiểm `brand/settings.json` trong gói đúng bản mẫu, giải nén ra thư mục mới, chạy cả bộ test bên trong gói, liệt kê mọi file media và mở xem từng loại. Commit.

### Task 13: Bộ cài, cập nhật, chạy thử thật

**Files:** Create `staff/install/{Cai-dat.cmd, install.ps1, update.py}`, `staff/guide/HUONG-DAN.md` (một trang) · Test `staff/tests/test_staff_update.py`

**Interfaces:**
- Consumes: `machine.measure`, `choose`; `manifest.json`.
- Produces: `update.apply(package: Path, root: Path) -> dict` (`{"replaced", "kept", "backup"}`); `update.rollback(root: Path) -> None`.

Quyết định:
- **Cài:** đo máy (RAM, ổ trống, card) bằng PowerShell trước khi tải gì; không đạt thì nói lý do và dừng. Hỏi thư mục cài, tên người dùng. Cài thiếu gì thì `winget` cái đó: Git, Python 3.12, Node LTS, FFmpeg, Chrome (Windows tự hỏi quyền). Sau đó thư viện Python, `.venv` cho phần nghe (bản CUDA khi có card NVIDIA), `npm ci`, kiểm font, tạo biểu tượng "Video của tôi" trên màn hình. Mỗi bước xong ghi dấu; chạy lại thì làm tiếp từ bước dở.
- **Python:** bỏ qua `python.exe` giả của Microsoft Store; chỉ nhận đúng 3.12.
- **Cập nhật** là chạy bộ cài mới lên thư mục cũ: hỏi trước, chép bản cũ vào `backup/<phiên bản>/`, thay code, **không đụng** quy tắc, skill, thư viện, `template/`, `episodes/`, `local/`; `brand/settings.json` giữ số cũ, chỉ thêm khoá mới. Bản mẫu mới cất ở `template-moi/` cho đợt 3. Lỗi giữa chừng thì tự lùi.
- **HUONG-DAN.md:** cài, mở trang, mở thư mục trong ứng dụng Claude, bốn câu lệnh, hỏng thì gọi ai.

- [ ] **Step 1: Viết test cập nhật:** quy tắc đã sửa, âm thanh đã thêm, video còn nguyên từng byte; cấu hình đã đổi giữ nguyên, khoá mới được thêm; file code mới vào; lỗi ở file thứ ba → thư mục trở lại như cũ; chạy lại sau khi bị ngắt → xong; `rollback` về bản trước.
- [ ] **Step 2: Chạy** → FAIL · **Step 3: Viết code** · **Step 4: Chạy** → PASS
- [ ] **Step 5: Chạy thử trên máy Owner** ở thư mục có dấu và khoảng trắng: cài từ zip, mở trang bằng biểu tượng, làm một video ngắn từ hình vẽ, đổi cỡ và màu phụ đề, khoảng cách âm thanh thành 2 giây rồi dựng lại và thấy hình, lint đổi theo, xuất bằng nút, so sha256. Làm lại cho một video giải thích.
- [ ] **Step 6: Cài trên máy nhân viên đầu tiên**, có Owner hoặc người kỹ thuật bên cạnh. Ghi từng chỗ phải trợ giúp. Đây là lần đầu chạy ngoài máy Owner, nên coi là một phép thử. Commit.

---

## Cần từ Owner

| Việc | Cần trước | Chưa có thì |
| --- | --- | --- |
| Đường dẫn thư mục chung của công ty | Việc 13, Step 6 | Trang hỏi lúc bấm Sao lưu |
| Giấy phép Bebas Neue Pro cho nhiều máy | Việc 12 | Dùng Barlow Bold |
| Giấy phép Remotion nếu công ty trên 3 người | Trước khi giao cho nhân viên | Dừng ở máy Owner |
| Tài khoản Claude của 2 người thử | Việc 13, Step 6 | Dừng ở máy Owner |
| Âm thanh Pixabay, Mixkit: chép cho nhiều máy trong công ty có được không | Trước khi giao cho nhân viên | Gói chỉ kèm 3 tiếng tự làm |

## Đối chiếu với spec

| Spec | Việc |
| --- | --- |
| 2 Trang, hai loại quy tắc, về mẫu, hoàn tác | 1, 3–7, 9 |
| 3 Lời thường, ba lần dừng, 8 cặp A/B | 10, 11 |
| 4 Năm ô tích, ba khoá, nhật ký, chặn trợ lý | 8, 9 |
| 5 Bộ cài, cập nhật, sao lưu | 2, 12, 13 |
| 7 Đợt thử | 13 chuẩn bị; đợt thử chạy sau kế hoạch này |
| Phụ lục A, B, C | 2, 8, 10, 12 |
| Góp ý sau duyệt: thư mục theo nghiệp vụ, cấu hình trên trang | 3, 4, 5, 9 |
| Bàn dựng, hỏi lưu gu, Xưởng, so bản mẫu mới | Đợt 2 và 3 |
