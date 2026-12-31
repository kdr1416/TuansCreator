# Profile cùng một khuôn Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Mỗi loại video chỉ ghi chỗ khác bản chung, công cụ hỏi "tập này dùng số bao nhiêu" ở một cửa, và trang cấu hình chỉnh được riêng từng loại.

**Architecture:** `videocreator_harness/settings.py` là nơi duy nhất xếp lớp: `brand/settings.json` → `core/profiles/<loại>/rules.json` → `core/profiles/<loại>/styles/<tên>.json`. Công cụ, `harness.context` và `desk/settings/values.py` đều gọi vào đó. Danh sách loại video đọc từ các file, không viết trong code.

**Tech Stack:** Python thư viện chuẩn, ES modules thuần trong `desk/web`, `unittest` qua `tools.run_tests`. Không thêm thư viện.

**Spec:** `docs/superpowers/specs/2026-12-31-profile-cung-khuon-design.md` (chỉ có trên máy này, git bỏ qua)

## Global Constraints

- Lúc giao, `settings` của cả ba file rỗng (`{}`). Không số hay kết quả kiểm nào của 19 tập cũ đổi, trừ khoảng cách âm thanh của `explainer` cố định 0,8.
- Các file ở nguyên chỗ, mục cũ giữ tên cũ. Code cũ phải đọc được file mới (nó bỏ qua phần lạ).
- Luôn chung, không nhận bản riêng: cả nhóm `words`, mục `caption.font`, `brand/spelling.json`, màu.
- `HARD_LINT_RULES` không tắt, không hạ được ở bất kỳ lớp nào.
- Tên trên trang: "Bản chung", "Video giải thích", "Footage cơ bản", "Footage nhịp nhanh". Chữ trên trang là tiếng Việt thường ngày, không lộ tên file hay mã, trừ thông báo file hỏng.
- File chỉ dẫn, luật, skill dưới 12.000 **ký tự** (đếm bằng Python, `wc -m` ở Git Bash đếm byte).
- Làm ngay trong thư mục này, trên nhánh `profile-cung-khuon` tách từ `ban-nhan-vien`: worktree mới không có `episodes/` để so. Commit theo đường dẫn cụ thể, không push. Không commit id tập.
- Chạy kiểm: `python -B -m tools.run_tests <file đã sửa>`; cả bộ mất khoảng 2 phút 20 giây.

## Review Focus

1. **File của một loại bị sửa tay hỏng** (sai JSON, mục lạ, sai kiểu): báo đúng file và mục; loại khác vẫn dựng được. → Việc 2, 6.
2. **Hai tab cùng mở**: tab A sửa Bản chung, tab B lưu Footage nhịp nhanh từ dữ liệu cũ: bị từ chối, không ghi đè. → Việc 5.
3. **Bản mẫu lúc cài cũ hơn mục mới** (nhân viên từ 1.0.1): mục vẫn chỉnh được, không có nút "Về lại bản mẫu" cho mục mà bản mẫu không có. → Việc 5.
4. **Phong cách tự thêm thiếu `name`, `uses` hoặc file mô tả**: vẫn hiện bằng tên file, dùng `uses` của loại, trang không sập. → Việc 2, 6.
5. **Tắt hết hiệu ứng của một nhóm, hoặc tắt `pop` (nằm ở hai nhóm)**: chỗ AI đọc ghi "không dùng"; hai ô `pop` luôn cùng trạng thái. → Việc 4, 7.

## Trước khi bắt đầu: Owner chốt số

`core/profiles/footage-edit/rules.json` đang có số Owner sửa dở, chưa commit. Khuôn mới ghi thêm vào đúng file này, nên **không làm việc nào** trước khi Owner chốt. Đề xuất: giữ số mới, thêm `"levels": {"SFX_GAP": "warn", "SFX_KIND_MAX": "warn"}`. Chốt xong, commit riêng file đó, rồi tạo nhánh.

Các số này cũng đang làm hỏng 12 bài kiểm ở 4 file (`test_settings`, `test_lint_edit`, `test_desk_settings`, `test_desk_page`), vì bài kiểm so với số lúc giao. Việc 1 sửa tận gốc.

---

### Task 1: Bài kiểm không phụ thuộc số người dùng chỉnh, và mốc so 19 tập

**Files:**
- Create: `tests/fixtures/repo/brand/settings.json` (chuyển từ `tests/fixtures/settings.json`), `tests/fixtures/repo/core/profiles/{explainer/rules.json,footage-edit/rules.json,footage-edit/styles/footage-edit-punchy.json}` (nội dung ở commit `b704f9b`)
- Create (git bỏ qua, xoá ở Việc 10): `build/profile-snapshot/snapshot.py`
- Modify: `.gitignore:153` (thêm `!/tests/fixtures/repo/`, vì `/tests/fixtures/*` đang bị bỏ qua), `videocreator_harness/{profile,settings}.py`, `tools/run_tests.py:70`, `desk/settings/values.py:287`, `staff/build/pack.py:138`
- Test: `tests/test_settings.py`, `desk/tests/test_desk_{settings,page,server}.py`, `staff/tests/test_staff_pack.py:42`

**Interfaces:**
- Produces: biến môi trường `VIDEO_SETTINGS_ROOT=<thư mục xếp như repo>` thay `VIDEO_SETTINGS`; `profile.data_root(root: Path) -> Path` trả thư mục đó khi `root` là repo và biến có giá trị, ngược lại trả `root`. Mọi hàm đọc `brand/settings.json` và `core/profiles/**.json` đi qua nó.
- Produces: `python -B build/profile-snapshot/snapshot.py save|compare`.

- [ ] **Step 1: Viết test hỏng** trong `tests/test_settings.py`

```python
def test_env_replaces_every_layer(self):
    # copy tests/fixtures/repo to self.dir, set lint_edit.zoom_max = 9 in its footage rules.json
    with mock.patch.dict(os.environ, VIDEO_SETTINGS_ROOT=str(self.dir)):
        self.assertEqual(settings.lint_thresholds()["zoom_max"], 9)
        self.assertEqual(settings.lint_thresholds(root=OTHER)["zoom_max"], 1.5)  # OTHER: another copy, never redirected
```

- [ ] **Step 2: Chạy, thấy hỏng.** `python -B -m tools.run_tests tests/test_settings.py`
- [ ] **Step 3: Thêm `data_root`,** đổi năm chỗ dùng `VIDEO_SETTINGS`. Các test của `desk` chép ba file profile và `brand/settings.json` từ `tests/fixtures/repo`, không từ bản thật.
- [ ] **Step 4: Chạy cả bộ.** Expected: `0 failed`, kể cả khi số trong bản thật khác bản mẫu.
- [ ] **Step 5: Viết `snapshot.py`.** Với mỗi tập trong `episodes/`, ghi một JSON vào `build/profile-snapshot/<tập>.json`; `compare` chạy lại rồi in từng chỗ khác, thoát mã 1 nếu có. Bốn tập cùng lúc, không giải mã video. Nội dung:
  - mọi tên `{nhóm.mục}` xuất hiện trong `brand/**/*.md` và `core/**/*.md`, giá trị lấy qua lệnh `python -B -m videocreator_harness.settings`, và dòng "Thông số" của `harness.context`;
  - tập footage: `build_edit.build_props(<id>)` và danh sách blockers, warnings của `lint_edit`; tập nào dựng lỗi thì ghi nguyên lời lỗi;
  - tập giải thích: kết quả `lint_scene` từng cảnh.
- [ ] **Step 6: Chạy `save` rồi `compare` ngay.** Expected: không khác chỗ nào, dưới khoảng một phút. Nếu `compare` khác khi chưa sửa gì thì bỏ phần không ổn định đó (giờ, đường dẫn tạm) khỏi mốc.
- [ ] **Step 7: Commit** `Read every layer of numbers from a fixture in tests, not what the person tunes`

---

### Task 2: Khuôn và một cửa lấy số

**Files:**
- Modify: `videocreator_harness/settings.py`, `videocreator_harness/profile.py`, ba file số trong `core/profiles/` và bản mẫu của chúng trong `tests/fixtures/repo/`
- Test: `tests/test_settings.py`, `tests/test_profile.py`, `tests/test_lint_levels.py`

**Interfaces — Produces** (`videocreator_harness/settings.py`):

```python
def load(root=ROOT, profile=None, style=None) -> dict       # profile=None and style=None: shared numbers only
def layers(root, profile, style) -> list[tuple[str, dict]]  # [(path, its "settings")] low to high, shared first
def episode_kind(directory) -> tuple[str, str | None]       # profile, style; no episode.json: ("explainer", None)
def for_episode(directory, root=ROOT) -> dict               # load(root, *episode_kind(directory))
def lint_thresholds(root=ROOT, style=None, profile=PROFILE) -> dict
def resolve(name, root=ROOT, style=None, profile=None)
def fill(text, root=ROOT, style=None, profile=None) -> str
def kinds(root=ROOT) -> list[dict]                          # {"id","profile","style","name","about","engine","uses"}
```

- `style` có mà `profile` là None thì hiểu là `footage-edit`, như mọi nơi đang gọi. Lệnh nhận thêm `--profile`.
- `id` là tên phong cách, hoặc tên loại khi không có phong cách. Tên `shared` để dành cho Bản chung. Hai file trùng `id`, hoặc `id` là `shared`: `ValueError` nêu hai file.
- `kinds` xếp loại theo tên thư mục, mỗi loại rồi tới các phong cách của nó. Thiếu `name` thì dùng `id`; thiếu `about` thì `""`; phong cách lấy `engine` và `uses` của loại.
- `profile.check_levels(data, profile)`: với `explainer` chỉ nhận `HOLD_DURATION_CHECK`, `CAPTION_MIN_DURATION`, `MULTI_LAYER_CHOREOGRAPHY`.

**Phần thêm vào các file số** (`settings: {}` ở cả ba):

| File | `name` | `about` | `engine` | `uses` |
| --- | --- | --- | --- | --- |
| explainer | Video giải thích | Cảnh vẽ minh hoạ kèm giọng đọc, không dùng footage. | `html` | explainer, master, drawing, work, words |
| footage-edit | Footage cơ bản | Cắt gọn footage, phụ đề, hình chèn, chuyển cảnh và chữ nhấn đơn giản. | `remotion` | caption, accent, broll, effects, sfx, master, drawing, work, words |
| footage-edit-punchy | Footage nhịp nhanh | Như loại cơ bản, thêm hiệu ứng ống kính, ánh sáng, cảm xúc; chữ nhấn dày hơn. | (theo loại) | (theo loại) |

`explainer` thêm `lint_edit`, `levels`, `effects` đúng như ví dụ ở mục 4 của thiết kế. Sửa `note` của nó, bỏ tên tập cũ.

- [ ] **Step 1: Viết test hỏng**

```python
def test_later_layer_wins_per_leaf(self):
    self.put("footage-edit/rules.json", settings={"caption": {"size": 80}, "effects": {"sound": {"whip": "whoosh"}}})
    self.put("footage-edit/styles/footage-edit-punchy.json", settings={"caption": {"size": 78}})
    self.assertEqual(settings.load(self.dir, "footage-edit", "footage-edit-punchy")["caption"]["size"], 78)
    self.assertEqual(settings.load(self.dir, "footage-edit")["caption"]["size"], 80)
    self.assertEqual(settings.load(self.dir)["caption"]["size"], SHARED["caption"]["size"])
    sound = settings.load(self.dir, "footage-edit")["effects"]["sound"]
    self.assertEqual(sound, {**SHARED["effects"]["sound"], "whip": "whoosh"})

def test_wrong_layer_names_the_file_and_the_key(self):
    for bad in ({"capton": {"size": 80}}, {"caption": {"siz": 80}}, {"caption": {"size": "to"}}, {"caption": {"font": "barlow"}},
                {"words": {}}, {"explainer": {"ring_max": 1}}, {"effects": {"sound": {"khong-co": "pop"}}}):
        with self.subTest(bad=bad):
            self.put("footage-edit/rules.json", settings=bad)
            with self.assertRaisesRegex(ValueError, r"core/profiles/footage-edit/rules\.json.*" + key_of(bad)):
                settings.load(self.dir, "footage-edit")
            settings.load(self.dir, "explainer")  # the other kind still works

def test_new_style_file_is_found_without_code(self):
    self.put("footage-edit/styles/thu.json", style="thu", extends="footage-edit")  # no name, about, uses, .md
    found = next(k for k in settings.kinds(self.dir) if k["id"] == "thu")
    self.assertEqual((found["name"], found["engine"], "caption" in found["uses"]), ("thu", "remotion", True))

def test_fact_rules_cannot_be_turned_off_by_hand(self):   # every kind, every code in HARD_LINT_RULES, "off" and "warn"
def test_explainer_takes_only_its_three_levels(self):      # CLAIM_PENDING and ASSET_RIGHTS_PENDING refused
def test_shipped_files_have_empty_settings(self):          # all three
def test_no_episode_json_is_explainer(self):
```

`self.put` ghi file trên bản chép của `tests/fixtures/repo`. `key_of` trả mục sâu nhất. `test_shipped_files…` đọc bản mẫu, và đọc bản thật chỉ để chắc `load` không lỗi.

- [ ] **Step 2: Chạy, thấy hỏng.**
- [ ] **Step 3: Viết code.** Kiểm lớp bằng bảng `KEYS` sẵn có; riêng `effects.sec` và `effects.sound` thì tên phải có trong bản chung. Thiếu `uses` = mọi nhóm (file cũ của nhân viên). Các mục luôn chung khai một chỗ: `SHARED_ONLY = {"words", "caption.font"}`.
- [ ] **Step 4: Chạy lại, đạt;** `snapshot.py compare` không khác.
- [ ] **Step 5: Commit** `Give every kind of video the same mold and one reader for its numbers`

---

### Task 3: Công cụ đọc số theo tập

**Files:**
- Modify: `tools/{plan_edit,build_edit,lint_punchy,lint_edit,lint_scene,check_render,cut_breath,master_edit,master_audio,edit_fields}.py`, `tools/frame_kit/__init__.py`, `core/skills/video-review/SKILL.md:14`, `docs/edit-fields.md` (sinh lại)
- Test: `tests/test_{plan_edit,build_edit,lint_edit,lint_scene,cut_breath,master_edit,frame_kit,edit_fields,text_look}.py`, `staff/tests/test_staff_text.py:56`

**Interfaces:**
- Consumes: `settings.for_episode`, `settings.episode_kind`, `settings.lint_thresholds` (Việc 2).
- Produces: `plan_edit.plan(edit, transcript, fps, numbers=None)`; `numbers` là kết quả `for_episode`, `None` = bản chung. Các hàm con dùng `CARD_MIN_SEC`, `ACCENT_MIN_SEC`, `ACCENT_TOP`, `CAPTION_MAX_CHARS`, `SPEEDLINES_SEC`, `MAX_LEN` nhận số qua tham số; bỏ các hằng này. Số chỉ có ở bản chung (`CAPTION_FONT`, từ đệm, cách viết lại) giữ như cũ.
- Produces: `master_audio --episode <id>`: không ghi `--max-tp` thì lấy `master.peak_db` của tập. Không có `--episode` vẫn chạy với bản chung, vì skill trên máy nhân viên còn lệnh cũ.

| Công cụ | Đổi |
| --- | --- |
| `build_edit.build_props` | đọc một lần đầu hàm, truyền xuống `plan`, `chunk_captions`, `caption_style`, `accent_box` |
| `lint_edit`, `check_render` | ngưỡng, mức kiểm, `MAX_LEN` theo tập; `ValueError` của khuôn thành blocker `PROFILE_RULES_INVALID` |
| `lint_scene` | `explainer.hold_sec` và mức kiểm theo tập |
| `cut_breath` | thêm `profile` để tập giải thích lấy ngưỡng của chính nó |
| `master_edit` | `--target` mặc định None rồi lấy `master.lufs` của tập; truyền `--max-tp` cho `master_audio` |
| `frame_kit` | `Frames(directory).page` lấy cỡ phụ đề theo thư mục tập chứa nó; `CSS` lúc import giữ nguyên cho `motion.py` |
| `edit_fields` | số nhúng duy nhất `ACCENT_MIN_SEC` thành chữ `{accent.min_sec}`, thẻ không còn phụ thuộc số |

- [ ] **Step 1: Viết test hỏng.** Mỗi công cụ một bài: đặt số riêng trong file phong cách của bản chép, chạy trên tập mẫu của phong cách đó và của loại cơ bản.

```python
def test_two_styles_two_captions(self):       # build_props: captionStyle size 78 for punchy, shared size for footage-edit
def test_accent_min_sec_follows_the_style(self):
def test_card_and_line_limits_follow_the_style(self):   # broll/card seconds, caption max chars, speedlines, spam length
def test_explainer_cut_uses_its_own_tail(self):          # footage tail 0.5, explainer 0.15 -> cut_breath uses 0.15
def test_master_takes_the_episodes_loudness(self):       # style lufs -14, peak -2 -> argv of ffmpeg holds both
def test_master_audio_without_episode_uses_shared(self):
def test_broken_kind_file_blocks_with_its_name(self):    # PROFILE_RULES_INVALID, message has the path, no traceback
def test_card_has_no_number_from_settings(self):         # "{accent.min_sec}" in docs/edit-fields.md
```

- [ ] **Step 2: Chạy, thấy hỏng.**
- [ ] **Step 3: Sửa từng công cụ theo bảng.** Test cũ nhắc tên hằng (`test_build_edit.py:285`, `test_plan_edit.py:66`, `test_settings.py:39–60`) đổi sang đọc `settings.load`. Xong thì `grep -n "settings.load()" tools` chỉ còn các chỗ đọc mục luôn chung và mặc định không có tập.
- [ ] **Step 4: Sinh lại thẻ** `python -B -m tools.edit_fields`; sửa lệnh trong skill thành `… tools.master_audio … --episode <id>`; `python -B -m tools.sync_skills`.
- [ ] **Step 5: Chạy cả bộ và `snapshot.py compare`.** Expected: đạt; chỗ khác duy nhất được phép là ngưỡng cắt giọng và khoảng cách âm thanh của tập giải thích, về đúng 0,15 · 0,2 · 1 · 0,8.
- [ ] **Step 6: Commit** `Ask for an episode's numbers instead of reading them when a tool starts`

---

### Task 4: Chỗ AI đọc lấy số đúng loại

**Files:**
- Modify: `harness/context.py`, `desk/rules/texts.py:86–110`, `videocreator_harness/settings.py`, `brand/styles/explainer.md` (§10, `EX-AUD-2`, `EX-AUD-4`)
- Test: `tests/test_context.py`, `tests/test_settings.py`, `desk/tests/test_desk_rules.py`

**Interfaces:**
- Produces: hằng `settings.EXPLAINER_EFFECTS = {"cut": ("punch","whip","flash"), "enter": ("iris","push","pop","split","fade"), "accent": ("slam","pop","mask","marker","underline","stack"), "point": ("circle","arrow")}`; tên `{fx.cut}`, `{fx.enter}`, `{fx.accent}`, `{fx.point}` trả các tên đang bật theo thứ tự này, cách nhau dấu phẩy, hoặc `không dùng`.
- Produces: `shared_numbers(root, docs, style, profile)`. `_Numbers` thử loại đang chọn, bản chung, rồi mọi loại trong `kinds(root)`.

- [ ] **Step 1: Viết test hỏng**

```python
def test_effect_names_follow_the_switches(self):   # effects without whip, pop -> "punch, flash"; pop gone from enter and accent
def test_empty_group_says_not_used(self):          # {fx.point} -> "không dùng"
def test_context_shows_the_kinds_numbers(self):    # punchy episode: caption.size 78; explainer: lint.sfx_min_gap_sec 0,8
def test_context_lists_effects_turned_off(self):   # "Hiệu ứng đang tắt: whip, pop"; no line when all fifteen are on
def test_broken_kind_file_does_not_stop_context(self):  # one line "! core/profiles/…: …", rest still printed
```

- [ ] **Step 2: Chạy, thấy hỏng.**
- [ ] **Step 3: Viết code.** Dòng "Hiệu ứng đang tắt" in cho tập giải thích ở mọi cổng: file luật trên máy nhân viên là của họ, cập nhật không thay, nên không thể chỉ dựa vào tên `{fx.*}` trong luật.
- [ ] **Step 4: Sửa `EX-MOT`:** bốn dòng đầu của bảng dùng `{fx.*}`; dòng "Chỉ điểm" giữ "(theo §9)"; dòng "Hình phức tạp" giữ nguyên.
- [ ] **Step 5: Chạy test và `compare`, đạt. Commit** `Show the assistant the numbers and effects of the video it works on`

---

### Task 5: Lưu và đọc theo lớp cho trang cấu hình

**Files:**
- Modify: `desk/settings/values.py`, `desk/settings/catalog.json` (bỏ `card`), `staff/text/files/AGENTS.md:52`
- Test: `desk/tests/test_desk_settings.py`, `staff/tests/test_staff_pack.py`

**Interfaces:**
- `target: str | None` thay `style` ở `list_settings`, `sha`, `set_values`, `reset`: `None` hoặc `"shared"` là Bản chung, còn lại là `id` của `kinds`. Lệnh giữ tên `--style`; `staff/build/pack.py:145` không có `--style` nên vẫn sửa bản chung.
- Produces: `drop(root: Path, target: str, ids: list[str], seen: str) -> None`, bỏ số riêng.
- Mỗi mục của `list_settings` thêm `"from": {"own": bool, "label": str | None, "back": str | None, "kept": [str]}`.

| Đang xem | Số đến từ | `label` | `back` |
| --- | --- | --- | --- |
| một loại | chính nó | Riêng loại này | Về bản chung, hoặc "Về Footage cơ bản" khi loại đó đang giữ số riêng |
| một loại | bản chung | Theo bản chung | None |
| phong cách | loại cha | Theo Footage cơ bản | None |
| Bản chung | — | None | None; `kept` là tên các loại giữ số riêng |
| mục css, mục luôn chung | — | None | None |

- Ngưỡng, mức kiểm và hiệu ứng không có bản chung: ở loại thì `label` "Riêng loại này", `back` None; ở phong cách thì theo hoặc rời loại cha như trên.
- Bản chung hiện mọi mục của `brand/settings.json`, màu và chính tả. Một loại chỉ hiện nhóm trong `uses`. Ba mục css cỡ tiêu đề, cỡ phụ đề, vị trí phụ đề chỉ hiện ở Video giải thích. Mục luôn chung vẫn hiện ở từng loại, kèm lời "Đổi ở đây là đổi cho mọi loại video", và ghi vào bản chung.
- `set` một ngưỡng khi không ghi `--style`: lỗi "Mục này riêng từng loại. Thêm --style và một trong: …" kèm các `id`.

- [ ] **Step 1: Viết test hỏng**

```python
def test_own_number_stays_in_its_kind(self):         # punchy size 78: only the style file changes; footage-edit and shared as before
def test_same_as_the_layer_below_drops_the_own_number(self):   # and leaves "settings": {} — no empty group
def test_drop_goes_back_one_layer(self):             # footage 80, punchy 78 -> drop -> 80, label "Theo Footage cơ bản"
def test_shared_change_reaches_kinds_without_own(self):        # kept == ["Footage nhịp nhanh"]
def test_shared_sha_guards_a_kind(self):             # shared saved after the page read punchy -> StoreError ELSEWHERE, no file changed
def test_item_newer_than_the_template(self):         # template explainer file without lint_edit: listed, savable, changed is False
def test_font_and_fillers_always_shared(self):       # saved from punchy -> brand/settings.json
def test_threshold_needs_a_kind_on_the_command_line(self):
def test_refused_value_changes_no_file(self):        # one good, one bad id in one save
```

- [ ] **Step 2: Chạy, thấy hỏng.**
- [ ] **Step 3: Viết code.** Dò tên file qua `kinds`, bỏ `_style_file` viết cứng. `sha` tính trên mọi lớp của đích và css, chính tả. Xoá `_card`, `CARD_CODE` và tiến trình con: thẻ `edit-fields` không còn chứa số (Việc 3); `test_field_card_follows` đổi thành "lưu số không đụng `docs/edit-fields.md`".
- [ ] **Step 4:** Dòng lệnh trong `staff/text/files/AGENTS.md`: `… set <id>=<giá trị> --style <loại video>`; không ghi `--style` là sửa cho mọi loại.
- [ ] **Step 5: Chạy test, đạt. Commit** `Save a number for one kind of video or for all of them`

---

### Task 6: Trang cấu hình chọn loại và thấy số từ đâu

**Files:**
- Modify: `desk/web/api.py`, `desk/web/pages/settings.js`, `desk/web/parts.js`, CSS hiện có của trang, `desk/onboard/taste.py`
- Test: `desk/tests/test_desk_{server,page,taste}.py`

**Interfaces:**
- Consumes: `settings.kinds`, `values.list_settings/set_values/drop/reset` (Việc 5).
- Produces: `_styles(root)` lấy từ `kinds`; mục `settings` trong bảng `GET` nhận thêm `style=shared` và trả `styles` là các `{"id","name","about"}` của `kinds`; thêm `"settings/lower"` vào bảng `POST`, nhận `{"style","sha","ids"}` rồi gọi `drop`.

- [ ] **Step 1: Viết test hỏng**

```python
def test_kinds_come_from_the_files(self):          # add styles/thu.json with name "Thử" -> in "styles" of settings, rules, library and taste
def test_lower_drops_the_own_number(self):
def test_lower_is_guarded(self):                   # old sha -> 409 like a save; unknown id, "shared", missing token -> refused as the other POSTs
def test_broken_kind_file_is_named(self):          # its own page: message with the path; the other kinds still 200
def test_first_answers_stay_in_their_kind(self):   # answers for punchy: brand/settings.json and explainer unchanged
```

  `test_save_and_undo` đổi: lưu `caption.size` cho punchy là đổi file phong cách.
- [ ] **Step 2: Chạy, thấy hỏng.**
- [ ] **Step 3: Viết code phía máy chủ.** Bỏ `STYLES`, `EXPLAINER` viết cứng. Trang hiệu ứng và câu hỏi lần đầu lọc theo `engine == "remotion"` thay cho so tên.
- [ ] **Step 4: Trang.** Hàng nút "Đang chỉnh:" là radio nhóm dùng được bằng bàn phím, "Bản chung" đứng đầu, mở ra ở loại mặc định như hiện nay. Mỗi mục hiện `● Riêng loại này` / `○ Theo …` bằng cả dấu và chữ, nút `↺ Về …` khi có `back`. Ở Bản chung, mục có `kept`: "Giữ số riêng: Footage nhịp nhanh". Đang sửa dở mà đổi loại thì dùng lời hỏi sẵn có của trang. Lời đầu trang:
  - Bản chung: "Đổi ở đây là đổi cho mọi loại video chưa có số riêng."
  - Một loại: "Đổi ở đây chỉ đổi cho “<tên>”. Mục ghi “Theo …” đang dùng số của nơi đó."
- [ ] **Step 5: Chạy test, đạt. Commit** `Let the settings page tune one kind of video and show where a number comes from`

---

### Task 7: Các mục mới của Video giải thích

**Files:**
- Modify: `desk/settings/catalog.json`, `desk/settings/values.py`
- Test: `desk/tests/test_desk_settings.py`

**Interfaces:**
- Consumes: `settings.EXPLAINER_EFFECTS`; tên và mô tả hiệu ứng ở `desk/library/shared.json` (`pop` ở nhóm "hình vào" lấy mục `enter-pop`).
- Produces: bốn mục kiểu `list`, id `effects.cut`, `effects.enter`, `effects.accent`, `effects.point`, ghi vào `effects` của `core/profiles/explainer/rules.json`.

- [ ] **Step 1: Viết test hỏng**

```python
def test_explainer_sees_what_it_uses(self):
    # has: lint.sfx_min_gap_sec, lint.cut_tail_breath_sec, lint.cut_tail_max_sec, lint.min_segment_sec, master.*, drawing.*,
    #      effects.cut|enter|accent|point, levels of the three codes; has not: caption.*, accent.*, broll.*, sfx.*, ASSET_RIGHTS_PENDING
def test_sfx_gap_is_read_by_the_assistant_here(self):   # by == "assistant" for explainer, "check" for footage
def test_pop_is_one_switch(self):                       # off in accent -> off in enter, saved list has no pop, others keep order
def test_all_off_in_a_group_is_allowed(self):
def test_unknown_effect_name_refused(self):
def test_hold_level_reaches_the_scene_check(self):      # level off -> lint_scene gives no HOLD_DURATION_CHECK
```

- [ ] **Step 2: Chạy, thấy hỏng.**
- [ ] **Step 3: Thêm mục.** Nhóm "Hiệu ứng" của loại này có dòng: "AI đọc danh sách này khi dựng cảnh. Máy chưa tự chặn hiệu ứng đã tắt." Bốn nhãn: "Ranh giới cảnh", "Hình vào", "Chữ nhấn", "Chỉ điểm". Mức kiểm: "Giữ hình cuối cảnh" gắn vào `explainer.hold_sec`; "Phụ đề hiện quá ngắn" và "Cảnh nhiều lớp" là mục chỉ có mức. Ba mục `explainer.pop_rate`, `explainer.kick_db`, `explainer.sfx_db` chuyển lên tiêu đề "Âm thanh".
- [ ] **Step 4: Chạy test, đạt. Commit** `Show the explainer its sounds, cuts, drawings, effects and checks`

---

### Task 8: Tài liệu của profile

**Files:**
- Create: `core/archive/profiles-2026-12-31/explainer-PROFILE.md` (bản cũ nguyên văn)
- Modify: `core/profiles/{explainer,footage-edit}/PROFILE.md`, `core/rules/workflow.md` và bản riêng của nhân viên `staff/text/files/core/rules/workflow.md` (bảng "Đọc theo cổng", cột explainer), `staff/text/replace.json`, `brand/AGENTS.md` nếu còn nói số chỉ nằm ở một file
- Test: `tests/test_context.py`, `tests/test_profile.py`, `staff/tests/test_staff_text.py`

- [ ] **Step 1: Viết test hỏng**

```python
def test_profiles_share_five_headings(self):
    # "## " headings of every core/profiles/*/PROFILE.md == ["Dùng khi nào", "Quy trình theo cổng", "Công cụ dựng", "Kiểm tra", "Trạng thái"]
def test_explainer_gates_read_the_picture_rules(self):  # brand/styles/explainer.md in gate_docs for G1, G2, G3; every listed file < 12000 characters
```

- [ ] **Step 2: Chạy, thấy hỏng.**
- [ ] **Step 3: Viết lại hai PROFILE.md** theo năm phần. Của explainer: bỏ phần theo tập cũ, phần so sánh công cụ dựng và phần dạy nghề chung. Của footage-edit: chỉ xếp lại, giữ mọi quy định, nhất là đoạn quyền riêng tư và ẩn danh. Không chép số, trỏ sang file số và `brand/styles/`.
- [ ] **Step 4: Thêm `brand/styles/explainer.md`** vào cột explainer của G1, G2, G3 ở cả hai file `workflow.md`. Cập nhật từng câu `old` trong `staff/text/replace.json` cho khớp chữ mới, giữ nghĩa phần `new`.
- [ ] **Step 5: Chạy test trên, rồi dựng thử bản nhân viên** bằng `staff/tests/test_staff_pack.py`. Expected: đạt, không câu `old` nào không tìm thấy. **Commit** `Write every profile to one outline and let the explainer read its picture rules`

---

### Task 9: Cập nhật máy nhân viên

**Files:**
- Modify: `staff/install/update.py`, `staff/guide/HUONG-DAN.md`
- Test: `staff/tests/test_staff_update.py`

**Interfaces:**
- Produces: `_kind(path: str, mine: dict, new: dict, root: Path, package: Path) -> dict` cho `core/profiles/**.json`, gọi trong `_changes` thay `_gain` trần. `brand/settings.json` vẫn dùng `_gain`.

Luật của `_kind`, theo thứ tự:

1. `name`, `about`, `engine`, `uses` lấy của bản mới, khi bản mới có file đó. Phong cách nhân viên tự thêm không có trong gói nên không bị đụng.
2. Mục trong `settings` của bản mới mà người đó chưa có: chỉ thêm khi số của họ ở `brand/settings.json` bằng số trong `template/brand/settings.json`. Không có bản mẫu để so thì coi như họ đã chỉnh, không thêm.
3. Bốn ngưỡng `sfx_min_gap_sec`, `cut_tail_breath_sec`, `cut_tail_max_sec`, `min_segment_sec` của `explainer` mà người đó chưa có: lấy từ `lint_edit` trong `core/profiles/footage-edit/rules.json` **của họ**, đọc trước khi cập nhật; thiếu mới lấy trong gói.
4. Còn lại như `_gain`.

- [ ] **Step 1: Viết test hỏng**

```python
def test_first_update_keeps_the_borrowed_thresholds(self):   # theirs: footage gap 2 -> explainer gap 2; untouched tail 0.15
def test_second_update_leaves_the_explainers_own(self):      # explainer gap 1.2, footage 2 -> stays 1.2
def test_new_difference_never_covers_a_tuned_number(self):   # shared caption.size tuned 70, package adds kind size 78 -> not added
def test_new_difference_comes_when_untouched(self):
def test_names_come_from_the_new_version(self):
def test_a_style_of_their_own_is_left_alone(self):
def test_turned_off_effects_stay_off(self):
def test_rollback_from_the_new_mold(self):                   # 1.0.1 -> new -> tune caption.size -> back: 1.0.1 code reads the files, tuned shared number kept
```

- [ ] **Step 2: Chạy, thấy hỏng.**
- [ ] **Step 3: Viết code.** Số riêng từng loại đặt sau khi cập nhật sẽ mất khi lùi về 1.0.1, vì bản đó không có chỗ chứa. Ghi một câu này vào chỗ nói về lùi bản trong `HUONG-DAN.md`, vẫn vừa một trang.
- [ ] **Step 4: Thử trên gói thật.** Cài `staff/dist/Video-cua-toi-1.0.1.zip` vào thư mục tạm, dựng gói mới cạnh đó; chỉnh số, cập nhật, dựng một tập mẫu, lùi lại, mở trang cũ. Expected: số đã chỉnh còn nguyên ở cả hai chiều.
- [ ] **Step 5: Chạy test, đạt. Commit** `Keep a person's numbers when kinds of video get their own`

---

### Task 10: Nghiệm thu

**Files:**
- Modify: `docs/superpowers/plans/2026-12-31-trang-lam-video-dot-1.md` (Việc 1 và 11), `core/CHANGELOG.md`, `videocreator_harness/settings.py` (lời đầu file)
- Delete: `build/profile-snapshot/`

- [ ] **Step 1: `snapshot.py compare`.** Expected: chỉ khác bốn ngưỡng của tập giải thích như đã nêu ở Việc 3. Khác chỗ nào nữa là lỗi, sửa trước khi đi tiếp.
- [ ] **Step 2: Cả bộ kiểm.** `python -B -m tools.run_tests`. Expected: `0 failed`. Thêm `python -B -m tools.sync_skills --check` và `python -B -m tools.edit_fields --check`.
- [ ] **Step 3: Mở trang thật trong trình duyệt** trên một bản chép của repo, không phải bản đang dùng. Làm lần lượt: đổi cỡ phụ đề ở Footage nhịp nhanh → Footage cơ bản và Bản chung giữ số cũ → bấm "Về bản chung" → đổi ở Bản chung, hai loại footage đổi theo → tắt `pop` ở Video giải thích, cả hai ô cùng tắt → thêm một file phong cách thử, tải lại, thấy tên. Xem cả bề ngang điện thoại, đi hết bằng phím Tab, bảng lỗi của trình duyệt trống.
- [ ] **Step 4: Sửa kế hoạch "Trang làm video":** Việc 1, `inputs_sha` tính thêm `core/profiles/<loại>/rules.json` và phong cách của đúng loại; Việc 11, lời đầu trang theo Việc 6 ở đây, thêm câu "Bản nháp đã có không đổi."
- [ ] **Step 5: Xoá mốc so, commit** `Record the shared mold and adjust the next plan`
