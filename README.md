# VideoCreatorAI

Bộ công cụ làm video ngắn y khoa (dọc 1080×1920) cùng AI agent (Claude Code, Codex, Gemini), theo quy trình có cổng duyệt.

Repo này chỉ chứa code, quy tắc và skill. Dữ liệu từng tập (footage, giọng, transcript, claim), media, font và thư viện SFX không được đưa lên, nên clone xong cần cài thêm theo hướng dẫn dưới đây.

**Mục lục:** [Tổng quan](#tổng-quan) · [Cần cài gì](#cần-cài-gì) · [Cài đặt từng bước](#cài-đặt-từng-bước) · [Phần tuỳ chọn](#phần-tuỳ-chọn) · [Chạy thử](#chạy-thử-trong-vài-phút) · [Làm một tập](#làm-một-tập) · [Kiểm thử](#kiểm-thử) · [Không có trong repo](#những-thứ-không-có-trong-repo) · [Lỗi hay gặp](#lỗi-hay-gặp)

## Tổng quan

Hai kiểu video:

- **explainer**: cảnh HTML dựng bằng Motion Kit của brand, lồng giọng đọc, chụp từng frame bằng Chromium.
- **footage-edit**: dựng từ footage bác sĩ quay, thêm phụ đề, chữ nhấn, B-roll và SFX, render bằng Remotion.

Quy trình 4 cổng: G1 kịch bản → G2 hướng hình và giọng → G3 dựng → G4 bản nháp. Bản cuối chỉ render khi Owner (người duyệt) xác nhận. Chi tiết ở [core/rules/workflow.md](core/rules/workflow.md).

| Thư mục | Nội dung |
| --- | --- |
| `core/` | Quy trình, quy tắc, profile, skill gốc (`core/skills/`) |
| `brand/` | Nhận diện, token màu/chữ, Motion Kit, style theo profile |
| `engines/remotion/` | Engine Remotion cho footage-edit |
| `tools/` | Lint, build, nhận dạng và căn giọng, render, master âm |
| `videocreator_harness/`, `harness/` | Kiểm tra trạng thái và điều kiện duyệt của tập |
| `tests/` | Test Python |
| `docs/` | [Hướng dẫn harness](docs/harness/README.md), [bảng trường edit.json](docs/edit-fields.md) |
| `episodes/<id>/` | Dữ liệu từng tập, không đưa lên git |

## Cần cài gì

Dự án được dùng trên Windows 11. Các lệnh dưới đây viết cho PowerShell và chạy từ gốc repo, trừ khi ghi khác.

| Thành phần | Dùng cho | Bắt buộc? |
| --- | --- | --- |
| Git | Tải mã nguồn | Có |
| Python 3.12 | Mọi tool trong `tools/` và harness | Có |
| Node.js (LTS, đã chạy với bản 24) | Remotion, các adapter của Motion Kit | Có |
| FFmpeg (gồm `ffprobe`) | Đọc, cắt, ghép video; đo và master âm | Có |
| numpy, Pillow, Playwright + Chromium | Lint, xử lý ảnh, chụp cảnh HTML | Có |
| Font Barlow, Be Vietnam Pro, Montserrat, Bebas Neue Pro | Phụ đề và chữ trong hình | Có |
| faster-whisper, PyTorch, transformers | Nhận dạng giọng, căn thời gian từng từ | Khi làm footage-edit từ video thật |
| GPU NVIDIA | Chạy phần giọng nhanh hơn | Không |
| Google Chrome | `tools.illustration_steps` | Không |

Bộ bắt buộc cần vài GB. Phần giọng nói cần thêm khoảng 12 GB (thư viện CUDA và model).

## Cài đặt từng bước

### 1. Công cụ hệ thống

```powershell
winget install -e --id Git.Git
```

```powershell
winget install -e --id Python.Python.3.12
```

```powershell
winget install -e --id OpenJS.NodeJS.LTS
```

```powershell
winget install -e --id Gyan.FFmpeg
```

```powershell
winget install -e --id Google.Chrome
```

Mở lại PowerShell để nhận `PATH` mới, rồi kiểm tra. Cả bốn lệnh phải in ra số phiên bản:

```powershell
py -3.12 --version; node --version; ffmpeg -version | Select-Object -First 1; ffprobe -version | Select-Object -First 1
```

### 2. Tải mã nguồn

```powershell
git clone https://github.com/kdr1416/TuansCreator.git VideoCreatorAI
```

```powershell
cd VideoCreatorAI
```

### 3. Thư viện Python

Dùng một môi trường ảo `.venv` cho cả dự án:

```powershell
py -3.12 -m venv .venv
```

```powershell
.\.venv\Scripts\Activate.ps1
```

```powershell
python -m pip install numpy==2.2.6 pillow==13.0.0 playwright==1.65.2
```

```powershell
python -m playwright install chromium
```

Mỗi lần mở PowerShell mới phải kích hoạt lại `.venv`, và bật UTF-8 để tiếng Việt in đúng:

```powershell
$env:PYTHONUTF8 = "1"
```

### 4. Thư viện Node

Gốc repo (GSAP, PixiJS, Three.js, p5, Paper.js cho cảnh explainer):

```powershell
npm ci
```

Engine Remotion (Remotion 4.0.242, React 18, TypeScript):

```powershell
npm ci --prefix engines/remotion
```

Lần render đầu, Remotion tự tải thêm một bản Chrome headless riêng.

Remotion có giấy phép riêng: cá nhân và công ty nhỏ dùng miễn phí, công ty lớn hơn cần mua. Xem [điều khoản của Remotion](https://www.remotion.dev/license).

### 5. Font

Ba bộ font mã nguồn mở (giấy phép OFL) tải từ kho Google Fonts:

```powershell
$base = "https://raw.githubusercontent.com/google/fonts/main/ofl"
$fonts = [ordered]@{
  "barlow/Barlow-Regular.ttf"             = "barlow/Barlow-Regular.ttf"
  "barlow/Barlow-Bold.ttf"                = "barlow/Barlow-Bold.ttf"
  "be-vietnam-pro/ttf/BeVietnamPro-Bold.ttf"      = "bevietnampro/BeVietnamPro-Bold.ttf"
  "be-vietnam-pro/ttf/BeVietnamPro-ExtraBold.ttf" = "bevietnampro/BeVietnamPro-ExtraBold.ttf"
  "montserrat/Montserrat-wght.ttf"        = "montserrat/Montserrat%5Bwght%5D.ttf"
}
foreach ($f in $fonts.GetEnumerator()) {
  $out = "brand/fonts/$($f.Key)"
  New-Item -ItemType Directory -Force (Split-Path $out) | Out-Null
  curl.exe -fsSL -o $out "$base/$($f.Value)"
}
```

**Bebas Neue Pro** là font thương mại nên không có trong repo. Bạn tự mua bản quyền rồi đặt vào `brand/fonts/bebas_neue/BebasNeuePro-Bold.otf`. Thiếu file này thì render Remotion treo rồi báo hết giờ. Nếu chỉ muốn chạy thử, dùng tạm một font khác dưới đúng tên đó (bề rộng phụ đề sẽ lệch so với thiết kế):

```powershell
New-Item -ItemType Directory -Force brand/fonts/bebas_neue | Out-Null
if (-not (Test-Path brand/fonts/bebas_neue/BebasNeuePro-Bold.otf)) {
  Copy-Item brand/fonts/be-vietnam-pro/ttf/BeVietnamPro-ExtraBold.ttf brand/fonts/bebas_neue/BebasNeuePro-Bold.otf
}
```

### 6. File âm thanh của bản demo

Mã demo của Remotion trỏ tới 9 file WAV không có trong repo. Thiếu chúng thì Remotion không đóng gói được, kể cả khi render tập thật. Tạo file im lặng thay thế (đoạn này không ghi đè file đã có):

```powershell
$dir = "engines/remotion/src/demo/sfx"
New-Item -ItemType Directory -Force $dir | Out-Null
foreach ($n in "alert-bass","kick","reveal","reveal-bass","shimmer","swoosh-short","pop","chime","glimmer") {
  $wav = "$dir/sfx-$n.wav"
  if (-not (Test-Path $wav)) { ffmpeg -v error -f lavfi -i anullsrc=r=48000:cl=mono -t 0.5 $wav }
}
```

### 7. Skill cho AI agent

Sao skill từ `core/skills/` sang thư mục riêng của Claude Code, Codex, Gemini:

```powershell
python -B -m tools.sync_skills
```

### 8. Kiểm tra đã cài đủ

```powershell
python -B -m unittest tests.test_check_seek tests.test_frame_kit tests.test_skills_sync
```

```powershell
npx --prefix engines/remotion tsc --noEmit -p engines/remotion
```

Test báo `OK` và lệnh thứ hai không in lỗi là dùng được. Tiếp theo nên [chạy thử một video](#chạy-thử-trong-vài-phút).

## Phần tuỳ chọn

### Nhận dạng giọng và căn từng từ

Cần cho `tools.transcribe`, `tools.align_words` và `tools.listen_cuts`. Cài khi `.venv` đang bật; tải nhiều GB:

```powershell
python -m pip install torch==2.11.0 torchaudio==2.11.0 --index-url https://download.pytorch.org/whl/cu128
```

```powershell
python -m pip install faster-whisper==1.2.1 transformers==5.27.0 nvidia-cublas-cu12==12.9.2.10 nvidia-cudnn-cu12==9.28.1.4
```

- **Có GPU NVIDIA:** chỉ cần driver mới, thư viện CUDA đã nằm trong các gói trên.
- **Không có GPU:** bỏ hai gói `nvidia-*`, cài `torch` và `torchaudio` không kèm `--index-url`, rồi chạy `tools.transcribe` với `--device cpu --compute-type int8`. Chậm hơn nhiều.
- **Model tự tải ở lần chạy đầu**, không cần tài khoản: Whisper `large-v3` cho nhận dạng (đổi bằng `--model`), `dragonSwing/wav2vec2-base-vietnamese` cho căn từ tiếng Việt, hoặc MMS của torchaudio khi dùng `align_words --model mms`.

### AI agent

Mở repo bằng Claude Code, Codex hoặc Gemini CLI. Agent đọc [AGENTS.md](AGENTS.md) (`CLAUDE.md` và `GEMINI.md` trỏ về file này) rồi gọi skill theo việc.

- `AGENTS.md` có nhắc skill `codebase-memory` để khảo sát code. Đây là công cụ ngoài, cài từ [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp). Không có thì agent vẫn tìm bằng grep.
- `.claude/settings.json` là cấu hình từng máy nên không có trong repo. Nếu dùng Claude Code, nên đặt `PYTHONUTF8=1` trong mục `env` của file này.

## Chạy thử trong vài phút

Ví dụ này dựng một video footage-edit 3 giây từ hình thử của FFmpeg, không cần phần nhận dạng giọng. Cần làm xong bước 1–6.

Tạo thư mục và footage giả:

```powershell
New-Item -ItemType Directory -Force episodes/chay-thu/source/media | Out-Null
```

```powershell
ffmpeg -y -v error -f lavfi -i testsrc2=s=1080x1920:r=30:d=4 -f lavfi -i sine=300:d=4 -pix_fmt yuv420p -c:a aac episodes/chay-thu/source/media/V1.mp4
```

Tạo năm file sau bằng trình soạn thảo, lưu dạng **UTF-8 không BOM**.

`episodes/chay-thu/episode.json` (số phiên bản lấy từ `brand/VERSION` và `core/VERSION`):

```json
{
  "id": "chay-thu",
  "version": "0.0.1",
  "profile": "footage-edit",
  "brand": {"id": "edopi-health", "version": "0.1.0"},
  "core": {"version": "0.1.0"},
  "overrides": []
}
```

`episodes/chay-thu/edit.json`:

```json
{
  "revision": "r1",
  "transcript": "source/transcript.json",
  "media": {"V1": "source/media/V1.mp4"},
  "segments": [
    {"id": "E01", "clip": "V1", "in": 0.4, "out": 3.6, "text": "Xin chào, đây là bản chạy thử.", "noClaimReason": "lời chào"}
  ],
  "overlays": []
}
```

`episodes/chay-thu/source/transcript.json`:

```json
{"clips": {"V1": {"duration": 4.0, "words": [
  {"word": " Xin", "start": 0.5, "end": 0.8},
  {"word": " chào,", "start": 0.8, "end": 1.2},
  {"word": " đây", "start": 1.5, "end": 1.8},
  {"word": " là", "start": 1.8, "end": 2.0},
  {"word": " bản", "start": 2.0, "end": 2.3},
  {"word": " chạy", "start": 2.3, "end": 2.7},
  {"word": " thử.", "start": 2.7, "end": 3.2}
]}}}
```

`episodes/chay-thu/source/assets.csv`:

```csv
asset_id,parent_asset_id,asset,scene_ids,role,owner,license,rights_status,privacy_status,fallback_id,note,source_url,rights_evidence,use_scope
V1,,source/media/V1.mp4,E01,footage,,,cleared,cleared,,,,,
```

`episodes/chay-thu/source/claims.csv`:

```csv
claim_id,scene_ids,claim,source_url,source_locator,review_note,medical_status,legal_status
```

Kiểm tra rồi render:

```powershell
python -B -m tools.lint_edit --episode chay-thu
```

```powershell
python -B -m tools.render_edit --episode chay-thu
```

Kết quả ở `episodes/chay-thu/output/draft-g4.mp4`. Với hình thử này, `check_render` có thể báo cảnh báo `WRONG_FRAME`; cảnh báo không chặn việc xuất file.

## Làm một tập

Cách thường dùng là giao cho agent: "làm tập mới về …". Agent gọi skill `video-episode`, dừng ở từng cổng để Owner duyệt. Phần dưới là các lệnh đứng sau, để tự chạy hoặc gỡ lỗi.

### Dữ liệu của tập

`<id>` chỉ gồm chữ thường không dấu, số và gạch nối.

| File trong `episodes/<id>/` | Nội dung |
| --- | --- |
| `episode.json` | Profile, phiên bản brand/core, ngoại lệ (`overrides`) |
| `AGENTS.md`, `decisions.md` | Ghi chú riêng của tập, nhật ký duyệt |
| `source/claims.csv`, `source/assets.csv` | Nhận định y khoa kèm nguồn; tư liệu kèm quyền sử dụng |
| `source/transcript.json`, `edit.json` | Lời thoại và bản dựng (footage-edit) |
| `voice/`, `review/` | Giọng đọc, tài liệu duyệt |
| `build/`, `output/` | File sinh ra và video |

Harness đọc thêm file đăng ký `harness/episodes/<id>.json`, cách ghi ở [docs/harness/README.md](docs/harness/README.md).

Xem tập đang ở đâu và cần đọc gì:

```powershell
python -B -m harness.context --episode <id>
```

```powershell
python -B -m videocreator_harness status --episode <id>
```

### footage-edit

| Bước | Lệnh |
| --- | --- |
| 1. Nhận dạng lời | `python -B -m tools.transcribe --episode <id> --clip V1=source/media/V1.mp4` |
| 2. Sửa lỗi transcript, rồi căn lại từng từ | `python -B -m tools.align_words --episode <id>` |
| 3. Viết `edit.json` theo [bảng trường](docs/edit-fields.md), rồi lint | `python -B -m tools.lint_edit --episode <id>` |
| 4. Nghe lại các chỗ cắt | `python -B -m tools.listen_cuts --episode <id>` |
| 5. Sinh `build/props.json` | `python -B -m tools.build_edit --episode <id>` |
| 6. Render nháp, master âm, tự kiểm tra | `python -B -m tools.render_edit --episode <id>` |

Đường dẫn trong `--clip` tính từ thư mục của tập. Xem trước trong Remotion Studio sau bước 5:

```powershell
cd engines/remotion
```

```powershell
npm run sync -- --episode <id>
```

```powershell
npx remotion studio src/index.ts --props=../../episodes/<id>/build/props.json
```

### explainer

| Bước | Lệnh |
| --- | --- |
| Sinh cue từ timeline của cảnh | `python -B -m tools.build_cues --scene-dir <thư mục cảnh>` |
| Lint một cảnh | `python -B -m tools.lint_scene --episode <id> --scene-dir <thư mục cảnh>` |
| Render mọi cảnh, hoặc một cảnh | `python -B -m tools.render_scenes --episode <id> --jobs 4` (thêm `--only S05`) |

### Dọn dẹp

Xem file tạm nào xoá được. Lệnh chỉ liệt kê, thêm `--apply` mới xoá:

```powershell
python -B -m tools.clean_episode --episode <id>
```

Mọi tool đều có `--help` hoặc hướng dẫn ở đầu file.

## Kiểm thử

Chạy theo file vừa sửa, và cả bộ trước khi giao:

```powershell
python -B -m tools.run_tests tools/lint_edit.py
```

```powershell
python -B -m tools.run_tests
```

Trên bản clone mới, một phần test sẽ lỗi vì cần dữ liệu không có trong repo: tập mẫu `tai-kham`, file giọng mẫu và font Bebas Neue Pro. Các file bị ảnh hưởng: `test_align_voice`, `test_build_edit`, `test_cli`, `test_episode`, `test_footage_timing`, `test_harvest_press`, `test_lint_scene`, `test_motion_kit_files`, `test_plan_edit`, `test_policy`, `test_profile`. Khi sửa code trên bản clone, chạy bộ test trước và sau khi sửa rồi so hai kết quả.

Skill chỉ sửa ở `core/skills/`, sau đó chạy lại `python -B -m tools.sync_skills` (`--check` để kiểm tra).

## Những thứ không có trong repo

`.gitignore` chặn mọi file không được cho phép rõ ràng, nên file mới ở thư mục lạ sẽ không tự lên git.

| Không có | Cách có lại |
| --- | --- |
| `episodes/`, `harness/episodes/` | Dữ liệu riêng của từng tập, tự tạo |
| MP4, MOV, WAV, MP3, ảnh | Tự cung cấp tư liệu có quyền sử dụng |
| `brand/fonts/` | [Bước 5](#5-font) |
| `brand/assets/sfx/` | Tự chọn SFX có giấy phép, khai trong `assets.csv` của tập |
| `node_modules/`, `.venv/`, model AI | [Bước 3](#3-thư-viện-python), [bước 4](#4-thư-viện-node), [phần giọng nói](#nhận-dạng-giọng-và-căn-từng-từ) |
| `.claude/skills/`, `.agents/`, `.codex/`, `.gemini/` | [Bước 7](#7-skill-cho-ai-agent) |

## Lỗi hay gặp

| Hiện tượng | Cách xử lý |
| --- | --- |
| `Activate.ps1 cannot be loaded` | Chạy `Set-ExecutionPolicy -Scope Process Bypass` rồi kích hoạt lại `.venv` |
| `ffmpeg` hoặc `ffprobe` không tìm thấy | Mở lại PowerShell sau khi cài; kiểm tra bằng `where.exe ffmpeg` |
| `Executable doesn't exist` từ Playwright | `python -m playwright install chromium` |
| Remotion báo `Module not found ... sfx-*.wav` | Làm [bước 6](#6-file-âm-thanh-của-bản-demo) |
| Render treo, báo `delayRender` hoặc timeout | Thiếu font, làm [bước 5](#5-font), rồi render lại |
| `UnicodeEncodeError` hoặc chữ Việt bị vỡ | `$env:PYTHONUTF8 = "1"` |
| `Unexpected UTF-8 BOM` khi đọc JSON | Lưu lại file dạng UTF-8 không BOM |
| Whisper báo thiếu `cublas` / `cudnn`, hoặc hết VRAM | Cài hai gói `nvidia-*`, hoặc dùng `--device cpu --compute-type int8` |
| Báo hết dung lượng khi render | File tạm của Remotion nằm ở `D:\Temp\remotion` nếu máy có ổ D, nếu không thì ở thư mục Temp của Windows; dọn ổ đó |
| `illustration_steps` không thấy Chrome | Truyền đường dẫn bằng `--chrome` |
| `test_check_seek` thỉnh thoảng lỗi lệch hash | Máy đang tải nặng, chạy riêng lại file test đó |
