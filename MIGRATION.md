# Chuyển workspace sang ba lớp

Ngày 20/11/2026. Bản ZIP trước khi chuyển chứa 8.972 file và 1.204 thư mục, gồm cả dữ liệu cục bộ và `.git`. ZIP đã được kiểm tra và từng file trong ZIP đã được đối chiếu với manifest SHA-256.

- [ZIP toàn workspace](C:/Users/LENOVO/.codex/visualizations/2026/11/18/01a1ef40-7200-7491-bc99-875e85aa78ce/VideoCreatorAI-backup-20261120-120945/VideoCreatorAI.zip)
- [Manifest SHA-256 trước khi chuyển](C:/Users/LENOVO/.codex/visualizations/2026/11/18/01a1ef40-7200-7491-bc99-875e85aa78ce/VideoCreatorAI-backup-20261120-120945/manifest-sha256.json)
- [Bản đồ theo từng file](C:/Users/LENOVO/.codex/visualizations/2026/11/18/01a1ef40-7200-7491-bc99-875e85aa78ce/VideoCreatorAI-backup-20261120-120945/migration-copy-map.json)
- [Nhật ký đưa bản gốc vào archive](C:/Users/LENOVO/.codex/visualizations/2026/11/18/01a1ef40-7200-7491-bc99-875e85aa78ce/VideoCreatorAI-backup-20261120-120945/migration-layout.json)

## Bản đồ cũ → mới

| Đường dẫn cũ | Đường dẫn hiện hành | Bản gốc |
| --- | --- | --- |
| `skills/` | `core/skills/` | `core/archive/pre-layer-layout/skills/` |
| 15 ghi chú Markdown ở cấp gốc `docs/` | `core/references/notes/` | `core/archive/pre-layer-layout/references/` |
| `WORKFLOW.md` | `core/WORKFLOW.md` | `core/archive/pre-layer-layout/root/WORKFLOW.md` |
| `STYLES.md` | `brand/STYLE.md` | `core/archive/pre-layer-layout/root/STYLES.md` |
| `review/resources/barlow/` | `brand/fonts/barlow/` | `episodes/tai-kham/archive/pre-layer-layout/review/resources/barlow/` |
| `review/{claims.csv,assets.csv,scenes.json}` | `episodes/tai-kham/source/{claims.csv,assets.csv,scenes.json}` | `episodes/tai-kham/archive/pre-layer-layout/review/` |
| `harness/episodes/tai-kham.json` | `episodes/tai-kham/source/legacy-registration.json` | `episodes/tai-kham/archive/pre-layer-layout/harness/episodes/tai-kham.json` |
| `review/voicestudio/`, `review/loi-thoai-tao-voice.txt` | `episodes/tai-kham/voice/` | `episodes/tai-kham/archive/pre-layer-layout/review/` |
| `review/archive/`, `review/draft-film/` | `episodes/tai-kham/archive/` và `episodes/tai-kham/archive/draft-film/` | `episodes/tai-kham/archive/pre-layer-layout/review/{archive,draft-film}/` |
| Phần còn lại của `review/`, gồm hero S03, MP4 v5 và trial | `episodes/tai-kham/review/` | `episodes/tai-kham/archive/pre-layer-layout/review/` |
| `AGENTS.md`, `.gitignore`, kế hoạch harness ngày 20/11 | Cập nhật tại chỗ | `core/archive/pre-layer-layout/root/{AGENTS.md,.gitignore,harness-plan.md}` |

8.889 mục trong bản đồ đã được sao chép và đối chiếu SHA-256 trước khi lưu bản gốc. Các đường dẫn cũ mà M1 và tài liệu đang tham chiếu dùng liên kết cục bộ Windows. `review/` và `review/prototypes/` giữ điểm truy cập cũ vì Windows từ chối đổi tên cả thư mục. Nội dung bên dưới đã được đưa vào archive theo từng mục và đường dẫn cũ trỏ đến các bản ở vị trí mới. `docs/harness/`, các mô-đun M1 và bộ test tiếp tục dùng vị trí hiện tại.

## Phiên bản và ngữ cảnh

Core và brand cùng bắt đầu ở `0.0.1`. Tập `tai-kham` ghim hai phiên bản này. Nền tảng và đối tượng là `null`, danh sách overrides rỗng. Brand đăng ký `STYLE.md` và `tokens.json` là `candidate`. Các quy tắc đã có được ghi nhận với `level: hard`, không có mục quy tắc nào được gán `approved`.

Chạy từ gốc workspace để đọc các lớp, phiên bản đã ghim, SHA-256 của file và cảnh báo nếu phiên bản quan sát khác bản ghim.

```powershell
python -B -m harness.context --episode tai-kham
```

Context dùng các root trong `harness/config.json`. Lệnh đọc riêng này giữ nguyên hành vi của M1. Changelog và bản ghim của đợt chuyển thư mục không thay cho tokens/components v0.1 trong điều kiện mở Tasks 3–5.

## Kiểm tra sau khi chuyển

- Cả 8.889 mục trong bản đồ khớp SHA-256 với manifest ở vị trí hiện hành và archive. Kiểm lại 324 file CSV/JSON đã có, tính cả file của dependencies. Hero S03, MP4 v5 và dữ liệu tập giữ nguyên hash.
- Cả 24 test M1 đạt với `python -B -m unittest discover -s tests -v`.
- Hai phiên Codex mới, `01a1f765-f89a-7191-9824-ac8d97dc9804` và `01a1f765-f88e-79b0-bee3-a03a8e56d7ef`, đều tự chạy lệnh context ở chế độ chỉ đọc. JSON của cả hai khớp với kết quả CLI cục bộ, gồm thứ tự các lớp, phiên bản, hash và danh sách cảnh báo rỗng.

## Git cục bộ

`.gitignore` chừa lại các file văn bản đã chọn. Dữ liệu trong `source/`, `voice/`, media trong `review/`, `build/`, `output/`, archive và các đường dẫn tương thích thuộc dữ liệu cục bộ. Đề xuất hai repo Git cục bộ riêng cho văn bản trong `core/` và `brand/`, chờ owner duyệt trước khi chạy `git init`.
