# Trang làm video, đợt 1: kế hoạch triển khai

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Nhân viên mở một video trên trang là thấy nó đang ở bước nào, xem được ngay, bấm vào chữ, hiệu ứng, hình, tiếng để sửa, ghi góp ý theo giây và bấm dựng nháp, không cần terminal.

**Architecture:** Giữ `desk/` (server Python thư viện chuẩn, trang JS không framework). Trình phát là một khung `player.html` chạy đúng `Episode` của bản dựng qua `@remotion/player`, đóng gói sẵn thành `player.js`. Mọi lần sửa đi qua `tools.edit` ở tiến trình riêng; server chỉ gọi và dịch kết quả ra tiếng Việt thường ngày.

**Tech Stack:** Python 3.12, HTML/CSS/JS thuần, Remotion và `@remotion/player` 4.0.242, React 18.3.1, esbuild 0.24.0 (đã có theo Remotion, chỉ máy Owner dùng), Playwright để kiểm.

**Spec:** [`docs/superpowers/specs/2026-12-31-trang-lam-video-design.md`](../specs/2026-12-31-trang-lam-video-design.md) (chỉ có trên máy Owner). **Trạng thái: chờ Owner duyệt cả hai file.**

# Phần 1. Cho Owner đọc

| # | Làm gì | Xong thì có |
| --- | --- | --- |
| 1 | Sửa lỗi từ chối nhầm khi đổi số trong quy tắc | Đổi quy tắc xong, sửa video không bị báo lỗi cũ |
| 2 | Dựng an toàn: mỗi máy một lượt, sửa giữa chừng không lẫn tiếng và hình | Bấm dựng nhiều video không treo máy |
| 3 | **Bước 0:** trình phát thật trong trang, đo độ mượt | **Dừng 1:** bạn xem thử và nhận số đo |
| 4 | Diện mạo OpenMotion cho cả trang | **Dừng 2:** bạn xem ảnh 3 màn hình |
| 5 | Tiến độ năm bước | Biết đang ở đâu, chờ ai, bước kế |
| 6 | Timeline chạy cùng trình phát (chỉ xem) | Thấy câu nói, chữ, hình, hiệu ứng, tiếng |
| 7 | Bấm để sửa, lưu, kiểm quy tắc, hoàn tác | Sửa không cần nhờ Claude |
| 8 | Lấy hiệu ứng và tiếng từ Thư viện | Thêm ngay tại giây đang xem |
| 9 | Góp ý theo giây | Claude thấy góp ý mỗi lần mở video |
| 10 | Nút Dựng bản nháp và hàng chờ | Xem được "đang dựng 3/8 phần" |
| 11 | Ghi rõ phạm vi cấu hình, đóng gói, thử thật | **Dừng 3:** sẵn sàng đưa đồng nghiệp thử |

- Việc 1 và 2 đứng trước bước 0 vì là lỗi thật, trình phát đạt hay không vẫn phải sửa.
- Bước 0 không đạt thì chỉ thêm bản xem nhẹ, các việc sau giữ nguyên.
- Kéo thả và cắt câu là đợt 2, có plan riêng sau khi đợt này chạy ổn.

```
desk/studio/        MỚI: tiến độ, timeline, tiếng, góp ý, hàng chờ
desk/web/           giao diện mới; player.html + player.js là trình phát
engines/remotion/page/   MỚI: mã nguồn của trình phát
tools/render_turn.py     MỚI: giữ lượt dựng
tools/build_page.py      MỚI: đóng gói trình phát (chỉ máy Owner)
```

# Phần 2. Cho người triển khai

## Global Constraints

- Server chỉ ở `127.0.0.1`; mọi địa chỉ mới đều qua `_allowed()`. Trang không gọi mạng ngoài.
- Remotion và `@remotion/player` đúng `4.0.242`, React `18.3.1`. Máy nhân viên không biên dịch gì.
- `edit.json` chỉ được ghi bởi `tools.edit`. Bộ kiểm và `tools.edit` chạy ở **tiến trình riêng**, `cwd=root` (một tập hỏng không làm sập trang), theo mẫu `desk/export/videos.py::_lint`.
- Chữ trên trang: tiếng Việt thường ngày, không mã lỗi trần, không tên file, không thuật ngữ. Lỗi người dùng đọc là `StoreError`.
- Dữ liệu người dùng gõ chỉ vào trang bằng `h()` (text), không `innerHTML`.
- Không logo, không tên OpenMotion trên giao diện; giữ thông báo Apache-2.0. Không chép mã Backlot (AGPL).
- Repo public: không ghi mã tập thật vào file lên git, test dùng tập `a`.
- Số của `core/profiles/footage-edit/rules.json` đã chốt và commit. Vẫn commit theo đường dẫn cụ thể.
- Mọi số lấy qua `videocreator_harness/settings.py`: theo tập dùng `settings.for_episode`, hỏi lúc cần, không đọc sẵn khi mở tiến trình (plan [profile cùng khuôn](2026-12-31-profile-cung-khuon.md)).
- Chạy test: `python -B -m tools.run_tests <file>`. Bước commit chỉ chạy khi Owner đã duyệt cho commit.

## Review Focus

1. **Claude sửa `edit.json` khi trang đang mở:** bấm Lưu không ghi đè, báo tải lại và giữ chữ đang gõ (Task 1, 7).
2. **Sửa trong lúc video đó đang dựng:** bản nháp dùng trọn bản lúc bắt đầu, hình và tiếng khớp nhau, xong thì hiện là cũ (Task 2).
3. **Video đã có lỗi chặn từ trước:** vẫn mở, xem và sửa được; chỉ lỗi do lần sửa này mới cản lưu (Task 1, 6, 7).
4. **Địa chỉ `/play` bị dò sang file khác hoặc video khác:** trả 404 (Task 3).
5. **Thiếu file nguồn, video chưa có `edit.json`, phim vẽ:** trang nói rõ thiếu gì, không treo và không trắng trang (Task 3, 6).

---

### Task 1: `tools.edit` nói chuyện được với trang

**Files:** Modify `tools/edit.py`, `tools/lint_edit.py` (`save_log`). Test `tests/test_edit.py`

**Interfaces — Produces:**
- `lint_edit.inputs_sha(edit: Path) -> str`: sha256 trên nội dung mọi thứ bộ kiểm đọc ngoài `edit.json`: `core/profiles/<loại>/rules.json` và `styles/<phong cách>.json` của đúng loại và phong cách tập đó khai (qua `settings.for_episode`), `brand/{settings,spelling}.json`, `episode.json`, `source/{claims,assets}.csv`, file transcript mà `edit.json` trỏ tới, `tools/lint_*.py`. File thiếu tính là rỗng.
- `save_log` ghi thêm `inputsSha256`; `last_lint` chỉ tin log khi cả hai mã khớp.
- `python -B -m tools.edit --episode <id> --json [--sha <sha>] show|apply|undo`: chữ cho người ra stderr, stdout đúng một JSON
  `{code, error, sha, edit, props, blockers, warnings, new, changed}`. `sha` = `file_fingerprint(edit.json)` sau lệnh; `props` = `{}` khi không tính được; `new` = lỗi chặn mới; mỗi lỗi giữ dạng `{code, file, detail}`.
- `--sha` không khớp: không ghi, `code` 3, `error` `"changed"`. So ngay trước khi thay file.

- [ ] **Test (viết trước, chạy thấy lỗi)**, trong `ApplyTest`:

```python
def test_rules_changed_since_the_last_check_are_checked_again(self):
    self.run_tool({"set": {"O1": {"size": 100}}})                 # leaves a log with no blocker
    self.findings = lambda edit: [{"code": "SFX_GAP", "file": "edit.json", "detail": "x"}]
    with mock.patch.object(lint_edit, "inputs_sha", lambda edit: "new rules"):
        code, out = self.run_tool({"set": {"O1": {"size": 110}}})
    self.assertEqual(code, 0, out)                                # an old fault, not one of this change
    self.assertIn("BLOCKER có sẵn", out)

def test_a_file_changed_meanwhile_is_not_overwritten(self):
    code, answer = self.run_json({"set": {"O1": {"size": 140}}}, "--sha", "0" * 64)
    self.assertEqual((code, answer["error"]), (3, "changed"))
    self.assert_untouched()

def test_json_carries_the_new_blockers(self):
    self.findings = lambda edit: [{"code": "TEXT_SIZE", "file": "edit.json", "detail": "x"}] if edit["overlays"][0]["size"] == 140 else []
    code, answer = self.run_json({"set": {"O1": {"size": 140}}})
    self.assertEqual((code, [i["code"] for i in answer["new"]]), (2, ["TEXT_SIZE"]))
    self.assert_untouched()
```

  `run_json(change, *options) -> (code, dict)` là hàm phụ của test: như `run_tool` nhưng thêm `--json` và đọc stdout bằng `json.loads`. Thêm một test `inputs_sha` đổi khi `rules.json` đổi và giữ nguyên khi chỉ `edit.json` đổi.
- [ ] **Viết code** theo Interfaces. Lệnh không có `--json` in y như cũ.
- [ ] **Chạy** `python -B -m tools.run_tests tools/edit.py tools/lint_edit.py`: đạt hết.
- [ ] **Commit** `Check the edit again when the rules changed, and answer the page in JSON`

### Task 2: Mỗi máy một lượt dựng, hình và tiếng cùng một bản

**Files:** Create `tools/render_turn.py`, `tests/test_render_turn.py`. Modify `tools/render_edit.py`, `tools/master_edit.py`, `tools/check_render.py`, `tools/render_scenes.py`, `staff/build/allow.txt`, `tools/README.md`. Test `tests/test_render_edit.py`

**Interfaces — Produces:**
- `render_turn.turn(root: Path, episode_id: str)`: context manager. Khoá `local/render.lock` bằng `msvcrt.locking` (tắt ngang thì Windows tự nhả); chưa tới lượt thì thử lại mỗi giây và in một lần `Đang chờ video <id> dựng xong`. Có lượt thì ghi `local/render.json` `{episode, done, total, began}`.
- `render_turn.progress(root, done: int, total: int) -> None`
- `render_turn.now(root) -> dict | None`: nội dung `local/render.json` khi có người giữ khoá, ngược lại `None`.
- `--props <file>` cho `master_edit` và `check_render` (mặc định `build/props.json`).

- [ ] **Test:**

```python
def test_second_render_waits_for_the_first(self):
    order = []
    def other():
        with render_turn.turn(self.root, "b"):
            order.append("b")
    with render_turn.turn(self.root, "a"):
        waiting = threading.Thread(target=other); waiting.start()
        time.sleep(0.3)
        order.append("a")
        self.assertEqual(render_turn.now(self.root)["episode"], "a")
    waiting.join(5)
    self.assertEqual(order, ["a", "b"])
    self.assertIsNone(render_turn.now(self.root))

def test_a_killed_render_frees_the_turn(self):  # child process takes the turn, then os._exit(1)
    subprocess.run([sys.executable, "-c", HOLD_THEN_DIE, str(self.root)])
    with render_turn.turn(self.root, "b"):
        self.assertEqual(render_turn.now(self.root)["episode"], "b")
```

  Trong `test_render_edit.py`: `test_an_edit_during_the_render_does_not_reach_the_sound`: giả `render_chunk` ghi đè `build/props.json`, rồi kiểm `--props` mà `master_edit.main` và `check_render.main` nhận được là file trong `build/render/` và có nội dung cũ.
- [ ] **Viết code:** `render_edit.main` bọc toàn bộ phần sau `parse_args` trong `turn`; chép `build/props.json` thành `build/render/props.json` rồi mọi bước dùng bản chép; mỗi phần xong gọi `progress`. `render_scenes.main` bọc `turn` khi không có `--only` (xem nhanh một cảnh không phải chờ). `keep_stale` giữ nguyên: nó đã đánh dấu bản nháp là cũ.
- [ ] **Chạy** `python -B -m tools.run_tests tools/render_turn.py tools/render_edit.py tools/master_edit.py tools/check_render.py tools/render_scenes.py`: đạt hết.
- [ ] **Commit** `Render one video at a time and keep the sound on the same edit as the picture`

### Task 3: Bước 0, trình phát trong trang

**Files:** Create `engines/remotion/page/player.tsx`, `desk/web/player.html`, `desk/web/player.js` (sinh ra), `tools/build_page.py`, `desk/studio/__init__.py`, `desk/studio/timeline.py`, `desk/tests/test_desk_studio.py`, `desk/tests/measure_player.py`. Modify `engines/remotion/package.json` + lock, `engines/remotion/tsconfig.json` (`include` thêm `page`), `desk/web/server.py`

**Interfaces:**
- Consumes: `tools.edit --json` (Task 1).
- Produces:
  - `timeline.ask(root: Path, episode_id: str, *args: str, change: dict | None = None) -> dict`: chạy `tools.edit --json`; tiến trình không trả JSON → `StoreError`. Nhớ `props["media"]` lần cuối của từng video.
  - `timeline.media(root, episode_id, name: str) -> Path | None`: `media/…` chỉ khi có trong map vừa nhớ và nằm trong thư mục video (cùng cách đổi đường dẫn với `render_edit.put_media`); `brand/…` chỉ trong `server.FOLDERS` hoặc đúng `brand/components/edopi-tokens.css`.
  - `GET /play/<id>/<name>`: file đó, có Range, 404 khi `media` trả `None`.
  - Trong khung: `window.player = {load(props, base), seek(frame), play(), pause(), watch(callback), missing()}`; `callback({frame, playing, waiting})`; `missing()` trả các file tải lỗi. `load` đặt `window.remotion_staticBase = base` trước khi gắn `Episode`.
  - `build_page.inputs_sha() -> str` trên `engines/remotion/{src,page}/**` (trừ `src/demo`) và `package-lock.json`; dòng đầu `player.js` là `/* <sha> */`.

- [ ] **Test server** trong `test_desk_studio.py` (kế thừa `Running`; `timeline.ask` giả trả `props.media = {"media/V1.mp4": "source/V1.mp4"}`):

```python
def test_only_the_files_of_this_video_play(self):
    self.assertEqual(self.call("GET", "/play/a/media/V1.mp4").status, 200)
    for path in ("/play/a/media/V2.mp4", "/play/a/source/claims.csv", "/play/a/media/../../b/source/V1.mp4",
                 "/play/a/media/%2e%2e/edit.json", "/play/b/media/V1.mp4", "/play/a/brand/settings.json", "/play/../a/media/V1.mp4"):
        self.assertEqual(self.call("GET", path).status, 404, path)

def test_a_large_file_comes_in_pieces(self): ...   # Range bytes=100- → 206, Content-Range đúng, thân ≤ PIECE
def test_play_needs_the_code_of_this_run(self): ... # bỏ Cookie → 403
def test_only_the_player_may_sit_in_a_frame(self):
    self.assertIn("frame-ancestors 'self'", self.call("GET", "/player.html").headers["Content-Security-Policy"])
    self.assertIn("frame-ancestors 'none'", self.call("GET", "/").headers["Content-Security-Policy"])
def test_the_packed_player_is_current(self):
    first = (ROOT / "desk/web/player.js").open(encoding="utf-8").readline()
    self.assertIn(build_page.inputs_sha(), first, "chạy python -B -m tools.build_page")
```

- [ ] **Viết server:** chính sách riêng cho `player.html`: `POLICY` với `frame-ancestors 'self'`, thêm `style-src 'self' 'unsafe-inline'` (Remotion chèn thẻ `<style>`), `media-src 'self' data:` (tiếng rỗng của Remotion), `font-src 'self'`. Chính sách trang chính giữ nguyên.
- [ ] **Viết `player.tsx`, `tools/build_page.py`** (esbuild `--bundle --minify --format=iife --jsx=automatic`, `process.env.NODE_ENV="production"`), chạy `npx tsc --noEmit` trong `engines/remotion` không lỗi, đóng gói. Test trên đạt.
- [ ] **Kiểm chữ riêng tư:** chạy `staff.build.pack.leaks` trên bản đóng gói thử, không có đường dẫn máy này trong `player.js`.
- [ ] **Đo** bằng `desk/tests/measure_player.py --episode <id>` trên 3 video có nguồn nặng nhất (tên ở spec, phần Bước 0). Dùng Edge thật (`channel="msedge"`, có cửa sổ): Chromium của Playwright không có bộ giải mã H.264. CPU chậm bằng CDP `Emulation.setCPUThrottlingRate` 4. In bảng:

| Đo | Đạt khi |
| --- | --- |
| Khung rớt trong 30 giây (`getVideoPlaybackQuality`) | ≤ 5% |
| Tổng thời gian `waiting` trong 30 giây | ≤ 0,5 giây |
| Nhảy tới 10 giây ngẫu nhiên, tới lúc có hình | mỗi lần ≤ 0,7 giây |
| 6 mốc so với `tools.edit show --sheet --at` | không khác chữ, vị trí, màu |

- [ ] **Chỉ khi không đạt:** `timeline.light(root, id) -> None` tạo `build/preview/<tên>.mp4` 540×960, H.264, GOP 15, giữ nguyên fps và thời lượng, chạy nền khi mở video; `/play` ưu tiên file nhẹ mới hơn file gốc. Test: `render_edit` không đọc gì trong `build/preview/`. Đo lại.
- [ ] **Commit** `Play the real edit inside the page`
- [ ] **DỪNG 1:** đưa Owner bảng số đo và mở trang cho xem. Vẫn không đạt với bản nhẹ: dừng plan, bàn lại cách xem.

### Task 4: Diện mạo mới

**Files:** Create `desk/web/tokens.css`, `desk/web/controls.css`, `desk/web/icons.svg`, `desk/web/THIRD-PARTY.md`. Modify `desk/web/style.css`, `index.html`, `parts.js`, `server.py` (`.svg` trong `PAGE` và biểu thức đường dẫn). Test `desk/tests/test_desk_page.py`

**Interfaces — Produces:** `icon(name: string) -> SVGElement` trong `parts.js`; tên biến `--motion-*` giữ như bản gốc.

Nguồn: `packages/design-system/{tokens,controls,studio-shell,studio-editor}.css`, `icons.svg` của `github.com/nexu-io/openmotion` (Apache-2.0), tải vào thư mục ngoài repo. Chỉ chép biến và biểu tượng thật sự dùng (bản gốc 27 KB biến và 145 KB biểu tượng, phần lớn cho banner và logo hãng). `THIRD-PARTY.md` ghi giấy phép của OpenMotion, Remix Icon, Remotion, React và phần đã sửa.

- [ ] **Test:** mọi `var(--motion-…)` đang dùng đều có định nghĩa; mọi `icon("x")` có trong `icons.svg`; không chữ `openmotion` trong text hiển thị của trang; tương phản chữ/nền ≥ 4,5 ở cả sáng và tối cho chữ thường, chữ phụ, nút chính, báo lỗi; `document.fonts.check('16px "Be Vietnam Pro"', "ơưảạế")` đúng.
- [ ] **Viết CSS:** sáng/tối theo máy, không nút đổi. Font Be Vietnam Pro qua `/file?path=brand/fonts/be-vietnam-pro/ttf/…`. Không đổi việc, chữ hay thứ tự của bảy mục đang có.
- [ ] **Chạy** `python -B -m tools.run_tests desk/web/server.py`: toàn bộ `PageTest` cũ đạt mà không phải sửa test (trừ test nào kiểm đúng màu cũ).
- [ ] **Commit** `Give the page the OpenMotion look`
- [ ] **DỪNG 2:** Owner xem ảnh Video của tôi, Cấu hình, Thư viện (sáng và tối).

### Task 5: Tiến độ từng bước

**Files:** Create `desk/studio/progress.py`, `desk/tests/test_desk_progress.py`. Modify `desk/export/videos.py`, `desk/web/api.py`, `desk/web/pages/videos.js`, `style.css`

**Interfaces — Produces:** `progress.progress(root, id) -> {"steps": [{"name", "state"}], "next": str, "waits": str}`, `state` ∈ `done|now|later`; `GET progress?id=`. Dùng `harness.context.sections`, `approved_gate`, `videos._stale`; không lưu trạng thái riêng.

- [ ] **Test**, mỗi dòng một `subTest`:

| Tập có | Bước đang làm | `waits` |
| --- | --- | --- |
| chưa có `decisions.md` | Kịch bản | rỗng |
| mục cuối `G1 candidate (chờ Owner duyệt)` | Kịch bản | `duyệt kịch bản` |
| đã duyệt G1 | Hình mẫu và giọng | rỗng |
| đã duyệt G2, chưa có nháp | Dựng | rỗng |
| có nháp mới | Bản nháp | `xem bản nháp` |
| nháp cũ hơn `edit.json` | Dựng | rỗng, `next` = `Dựng lại bản nháp` |
| bản cuối mới hơn nháp | cả năm `done` | rỗng |

- [ ] **Viết code và dải năm bước** (chữ kèm biểu tượng, không chỉ màu; `aria-current="step"`). Danh sách video hiện cùng tên bước với `progress`: `videos._step` gọi chung một chỗ quyết định.
- [ ] **Chạy** test của hai file và `test_desk_page`; **Commit** `Show the five steps of a video`

### Task 6: Timeline chạy cùng trình phát

**Files:** Modify `desk/studio/timeline.py`, `desk/web/api.py`, `desk/web/pages/videos.js`. Create `desk/studio/faults.json`, `desk/web/pages/studio.js`, CSS trong `style.css`. Test `test_desk_studio.py`, `test_desk_page.py`

**Interfaces — Produces:**
- `timeline.view(root, id) -> dict`, `GET timeline?id=`:
  `{kind: "edit"|"draft"|"empty", title, sha, props, error, draft, tracks: [{name, items: [Item]}], faults: [Fault], pictures: [{id, label}]}`
- `Item = {id, type, label, start, frames, fields: {tên trường: giá trị}, medical: bool}`; `start`, `frames` lấy từ `props`; `fields` từ `edit.json`.
- `Fault = {text, rule, setting, item, detail}`. `text`: câu trong `desk/studio/faults.json` (`{mã: câu}`), không có thì `title` của hàng mang mã đó trong `desk/settings/catalog.json`. `rule` = `texts.rule_of(code, texts.sections(...))`, `setting` = id hàng cấu hình; rỗng khi không có, cả hai rỗng thì trang không hiện đường dẫn. `detail` là câu tiếng Anh của bộ kiểm, trang chỉ hiện khi mở "Chi tiết để đưa Claude".
- `faults.json` cần viết: 25 trong 43 mã của bộ kiểm hiện không có tên trong Cấu hình lẫn trong quy tắc (ví dụ `TEXT_SPEECH_SYNC` → `Chữ hiện lệch với lời nói`).
- `studio.js` xuất `draw(id)`. `#videos/<id>` mở trang làm; `#videos/<id>/xuat` mở phần xem lại và xuất đang có.

- [ ] **Test Python:** mọi mã trong `tools/lint_{edit,accent,punchy}.py` có câu tiếng Việt (test đọc mã từ file nguồn); đủ năm dải Câu nói, Chữ, Hình, Hiệu ứng, Tiếng đúng thứ tự; phim vẽ và tập chưa có `edit.json` nhưng có nháp → `draft`, không có gì → `empty`; tập có lỗi chặn sẵn vẫn trả `tracks` và `props`; `build/props.json` cũ không được dùng; transcript hỏng → `error` là câu tiếng Việt, `tracks` rỗng.
- [ ] **Test trang** (tập có video H.264 nhỏ tạo bằng ffmpeg; phần cần hình chạy Edge, không có Edge thì bỏ qua kèm lý do): bấm mục chữ thì khung nhảy tới đầu mục và mục đó `aria-selected`; phát thì vạch chạy; thiếu file nguồn thì hiện `Không mở được footage V1. Kiểm lại file trong thư mục video.`; mũi tên trái/phải chuyển mục, dấu cách phát/dừng; rộng 1280 không tràn ngang.
- [ ] **Viết code.** Timeline là nút xếp theo phần trăm thời lượng, cuộn ngang khi phóng to; vạch chạy theo `player.watch`. Phim vẽ và video chưa dựng: phát `output/draft-g4.mp4`, không có timeline.
- [ ] **Commit** `Show the timeline next to the player`

### Task 7: Bấm để sửa

**Files:** Modify `desk/studio/timeline.py`, `desk/web/api.py`, `desk/web/pages/studio.js`. Test `test_desk_studio.py`, `test_desk_page.py`

**Interfaces — Produces:**
- `POST timeline/change {id, sha, change}` → `timeline.change(root, body) -> {view, recheck: bool} | {refused: [Fault]}`; `sha` không khớp → `StoreError("Claude hoặc cửa sổ khác vừa sửa video này. Tải lại để thấy bản mới; chữ bạn đang gõ vẫn còn đây.")`.
- `POST timeline/undo {id, sha}` → `{view, undone: str}`; hết lịch sử → `StoreError("Không còn gì để lùi.")`.
- `recheck` đúng khi chữ của mục có `claimIds` đổi.
- `timeline.ALLOWED`, server chặn mọi trường khác (`StoreError`):

| Mục | Trường được đổi | Ô trên trang |
| --- | --- | --- |
| `text` | `text` `say` `motion` `size` 60–160 `top` 120–1100 | hai ô chữ, danh sách, hai thanh kéo |
| `fx` | `fx` | danh sách |
| `broll` | `assetId` (hình đã có trong tập) `zoom` 1–mức tối đa trong quy tắc | ảnh nhỏ để chọn, thanh kéo |
| `sfx` | `assetId` `volume` 0,05–1 | danh sách có nút nghe, thanh kéo |
| câu nói | `captions` `zoom` `transIn` | chữ từng thẻ, thanh kéo, danh sách |
| loại khác | chỉ bỏ | nút Bỏ |

Bỏ một mục thì bỏ luôn tiếng gắn vào nó (`on`), trang nói trước: `Bỏ chữ này và 1 tiếng đi kèm`.

- [ ] **Test Python:**

```python
def test_a_change_goes_through_and_comes_back(self): ...      # size 120 → 140; view mới có 140, sha mới, một file trong build/history
def test_only_a_fault_of_this_change_stops_it(self): ...      # lỗi sẵn có: vẫn lưu; lỗi mới: refused[0]["rule"] trỏ tới quy tắc có mã đó, file không đổi
def test_changed_elsewhere_is_refused(self): ...
def test_fields_outside_the_table_are_refused(self):
    for change in ({"set": {"O1": {"start": 3}}}, {"set": {"root": {"media": {}}}}, {"set": {"E1": {"in": 0}}}, {"set": {"O1": {"claimIds": []}}}):
        with self.assertRaises(StoreError): timeline.change(self.root, {"id": "a", "sha": self.sha, "change": change})
def test_medical_words_ask_for_a_new_look(self): ...          # recheck True chỉ khi đổi text của mục có claimIds
def test_removing_text_takes_its_sound_along(self): ...
def test_undo_says_what_went_back(self): ...
```

- [ ] **Test trang:** sửa chữ → Lưu → khung hiện chữ mới, tải lại trang vẫn còn; bị từ chối thì chữ đang gõ còn nguyên và `Xem quy tắc` mở đúng mục ở Quy tắc (hoặc Cấu hình khi chỉ có hàng cấu hình); file đổi ở ngoài thì báo tải lại, chữ đang gõ còn; bấm Lưu hai lần chỉ gửi một lần; rời trang khi chưa lưu thì hỏi lại (`data-dirty` đang có); Hoàn tác của video và Hoàn tác chung là hai nút khác tên.
- [ ] **Viết code.** Danh sách chuyển động và hiệu ứng lấy từ `items.list_library(root, style)`, bỏ mục `hidden`. Lưu xong nạp `props` mới vào khung và giữ nguyên giây đang xem. `recheck` → `Câu này có nội dung y khoa, bạn sẽ xem lại nguồn khi xuất.`
- [ ] **Commit** `Edit words, effects, pictures and sounds by clicking them`

### Task 8: Thêm từ Thư viện

**Files:** Create `desk/studio/sounds.py`. Modify `desk/studio/timeline.py`, `desk/web/api.py`, `studio.js`. Test `test_desk_studio.py`, `test_desk_page.py`

**Interfaces — Produces:**
- `POST timeline/add {id, sha, kind: "text"|"fx"|"sfx", pick, frame, text?, say?}` → như `timeline/change`. Mục mới gắn vào câu đang nói ở `frame`: `segment` + `start` (giây từ đầu câu); `fx` thêm `end` = `start` + 1 giây, không quá cuối câu; `text` dùng `say`. Mã mới `O-U<n>`, `FX-U<n>`, `S-U<n>`, số nhỏ nhất chưa dùng.
- `sounds.bring(root, id, sfx_id) -> str`: mã tiếng dùng trong tập. Chép wav vào `source/sfx/lib/`, thêm một dòng `source/assets.csv` (giấy phép, tác giả, nguồn từ `brand/assets/sfx/sfx.csv`), trả đường dẫn cho `edit.media`. Đã có đúng file (theo sha256) thì dùng lại mã cũ. Tiếng ẩn → `StoreError`.

- [ ] **Test:** thêm tiếng thì `ASSET_UNKNOWN` không xuất hiện; thêm hai lần chỉ một dòng `assets.csv`; lưu bị từ chối thì `assets.csv` và thư mục tiếng trở lại như trước; trùng mã với tiếng khác trong tập thì lấy mã mới, không ghi đè; hiệu ứng ẩn hoặc chưa bật cho loại video này bị từ chối; `frame` ngoài video → `StoreError`; chữ thêm với `say` không có trong câu → bị từ chối kèm câu giải thích.
- [ ] **Viết code:** nút `Thêm chữ`, `Thêm hiệu ứng`, `Thêm tiếng` trên timeline; bảng chọn dùng lại `browse` của `parts.js` với mẫu động và nút nghe của Thư viện.
- [ ] **Commit** `Add effects and sounds from the library at the moment on screen`

### Task 9: Góp ý theo giây

**Files:** Create `desk/studio/notes.py`, `desk/tests/test_desk_notes.py`. Modify `harness/context.py` (`summary`), `core/skills/video-review/SKILL.md`, `desk/web/api.py`, `studio.js`; `staff/text/replace.json` nếu câu bị sửa nằm trong đó. Test `tests/test_context.py`

**Interfaces — Produces:**
- `episodes/<id>/notes.json`: danh sách `{id: int, segment, offset, text, item, made, done}`. `notes.open_notes(root, id) -> list`, chỉ đọc file này (SessionStart gọi nên phải nhanh). `notes.place(found, props) -> list` thêm `frame` tính từ câu nói; câu đã bị cắt → `frame` `None`, góp ý vẫn hiện ở đầu dải với `câu này không còn`. `timeline.view` có thêm khoá `notes`.
- `POST notes/add {id, frame, text, item?}`, `POST notes/remove {id, note}`; chữ 1–1000 ký tự. Phim vẽ và video chỉ có nháp: `segment` rỗng, `offset` là giây của bản nháp.
- `python -B -m desk.studio.notes --episode <id> [--done N]`: in góp ý chưa xong; đánh dấu xong.
- `summary` thêm khối `Góp ý trên trang:` khi còn góp ý, mỗi dòng `#N A3 +1,2 giây "…"`, chữ nằm trong ngoặc kép vì là dữ liệu.

- [ ] **Test:** góp ý theo câu khi một câu trước ngắn đi; hai lần thêm cùng lúc không mất cái nào (`store.LOCK`, ghi qua file tạm); `--done` xong thì biến khỏi `summary`; `notes.json` hỏng thì báo, không ghi đè; tập không có góp ý thì `summary` in y như trước.
- [ ] **Skill:** một dòng trong `video-review`: sửa xong góp ý nào thì chạy `--done N`. Rồi `python -B -m tools.sync_skills`, `--check`.
- [ ] **Commit** `Leave notes at a moment for the assistant`

### Task 10: Dựng nháp từ trang

**Files:** Create `desk/studio/queue.py`, `desk/tests/test_desk_queue.py`. Modify `desk/web/api.py`, `studio.js`, `videos.js`

**Interfaces:**
- Consumes: `render_turn.now` (Task 2).
- Produces: `queue.add(root, id) -> None`, `queue.drop(root, id) -> None` (chỉ khi còn chờ), `queue.state(root) -> {"now": {id, done, total} | None, "waiting": [id], "last": {id: {"ok": bool, "at", "why"}}}`; `GET queue`, `POST render`, `POST render/drop`. Một luồng nền chạy lần lượt `python -B -m tools.render_edit --episode <id>`.

- [ ] **Test:** bấm hai lần cùng video chỉ một lượt; video thứ hai chờ video đầu; lượt do terminal chạy cũng hiện ở `now`; dựng lỗi thì `why` là câu dễ hiểu và video kế vẫn chạy; phim vẽ → `StoreError("Loại video này nhờ Claude dựng.")`; còn lỗi chặn → từ chối ngay kèm số lỗi, không vào hàng.
- [ ] **Viết code:** chép `why` theo ba trường hợp nhận ra được trong `build/log/render.log` và stdout (hết chỗ trống ổ đĩa, thiếu file nguồn, còn lỗi chặn), còn lại `Dựng chưa xong. Nói với Claude: “xem vì sao dựng lỗi”.` Trang hỏi `queue` mỗi 3 giây khi có việc; xong thì tải lại trạng thái và đổi tiêu đề thẻ trình duyệt. `# shortcut: hàng chờ nằm trong bộ nhớ, tắt trang là mất lượt đang chờ; ghi ra file nếu nhân viên hay gặp`.
- [ ] **Commit** `Queue drafts from the page`

### Task 11: Phạm vi cấu hình, đóng gói, thử thật

**Files:** Modify `desk/web/pages/settings.js`, `staff/build/allow.txt`, `staff/guide/HUONG-DAN.md`, `docs/superpowers/specs/2026-12-31-ban-nhan-vien-viec-uu-tien.md` (dòng về trang xem video trỏ sang plan này). Test `test_desk_page.py`, `staff/tests/test_staff_pack.py`

- [ ] **Cấu hình:** lời đầu trang đã theo từng loại (Bản chung: "Đổi ở đây là đổi cho mọi loại video chưa có số riêng."; một loại: "Đổi ở đây chỉ đổi cho “<tên>”."). Chỉ thêm vào cuối cả hai câu: `Bản nháp đã có không đổi.` Có test.
- [ ] **Đóng gói:** `tools/render_turn.py` có trong gói, `tools/build_page.py` và `measure_player.py` không; gói có `player.js`, `THIRD-PARTY.md`; `pack.leaks` sạch. Có test.
- [ ] **Hướng dẫn nhân viên:** thêm một mục ngắn Mở video, sửa, góp ý, dựng nháp, có 2 ảnh dùng hình mẫu, không dùng hình bệnh nhân.
- [ ] **Chạy cả bộ** `python -B -m tools.run_tests` và `python -B -m tools.sync_skills --check`: đạt hết.
- [ ] **Thử thật** trên bản sao một video footage: đổi một chữ, đổi một hiệu ứng, thêm một tiếng, ghi một góp ý, hoàn tác, sửa khi đang dựng, xếp hàng video thứ hai. Dựng xong so 6 mốc với trình phát. Ghi kết quả vào cuối file này.
- [ ] **Commit** `Say what the settings reach and pack the new page`
- [ ] **DỪNG 3:** Owner dùng thử. Chốt giấy phép Remotion trước khi phát cho nhân viên.

## Để lại

- Đợt 2: kéo giờ, kéo độ dài, cắt và tách câu.
- Plan riêng: 5 việc ưu tiên trong báo cáo của đồng nghiệp; nâng 8 skill.
- Khoảng cách tiếng và tiếng thud: Owner đã chốt mức "Nhắc" (31/12/2026).
