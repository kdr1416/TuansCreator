# VideoCreatorAI

Bộ công cụ làm video ngắn y khoa (dọc 1080×1920) cùng AI agent (Claude Code, Codex, Gemini), theo quy trình có cổng duyệt.

Repo này chỉ chứa code, quy tắc và skill. Dữ liệu từng tập (footage, giọng, transcript, claim) và media không được đưa lên.

## Hai kiểu video

- **explainer**: cảnh HTML dựng bằng Motion Kit của brand, lồng giọng đọc.
- **footage-edit**: dựng từ footage bác sĩ quay, thêm phụ đề, chữ nhấn, B-roll và SFX, render bằng Remotion.

## Quy trình 4 cổng

G1 kịch bản → G2 hướng hình và giọng → G3 dựng → G4 bản nháp. Bản cuối chỉ render khi Owner xác nhận. Chi tiết ở [core/rules/workflow.md](core/rules/workflow.md).

## Cấu trúc

| Thư mục | Nội dung |
| --- | --- |
| `core/` | Quy trình, quy tắc, profile, skill gốc (`core/skills/`) |
| `brand/` | Nhận diện, token màu/chữ, Motion Kit, style theo profile |
| `engines/remotion/` | Engine Remotion cho footage-edit |
| `tools/` | Lint, build, căn giọng, render cảnh, master âm |
| `videocreator_harness/`, `harness/` | Kiểm tra trạng thái và điều kiện duyệt của tập |
| `tests/` | Test Python |
| `docs/` | Tài liệu harness, [bảng trường edit.json](docs/edit-fields.md), thiết kế và kế hoạch |
| `episodes/<id>/` | Dữ liệu từng tập, không đưa lên git; file tạm của agent ở `build/tmp/` |
| `_archive/` | Đồ cũ không dùng nữa, không đưa lên git |

## Cài đặt

Cần Python 3.12, Node.js, ffmpeg và Chrome.

```powershell
cd engines/remotion
npm install
```

## Lệnh thường dùng

Chạy từ gốc repo:

```powershell
python -B -m harness.context --episode <id>
python -B -m videocreator_harness status --episode <id>
python -B -m tools.lint_edit --episode <id>
python -B -m tools.build_edit --episode <id>
```

Render bản nháp footage-edit (trong `engines/remotion`):

```powershell
npm run sync -- --episode <id>
npx remotion render src/index.ts Episode ../../episodes/<id>/output/draft.mp4 --props=../../episodes/<id>/build/props.json
```

Skill chỉ sửa ở `core/skills/`, rồi sao sang thư mục của từng agent:

```powershell
python -B -m tools.sync_skills
```

Chạy test:

```powershell
python -B -m tools.run_tests
```

## Cho AI agent

Đọc [AGENTS.md](AGENTS.md) trước (`CLAUDE.md` và `GEMINI.md` trỏ về file này).
