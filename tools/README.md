# Công cụ theo nghiệp vụ

Các file nằm chung một thư mục vì nhiều tập cũ gọi thẳng tên ở đây; dời đi là không dựng lại được tập đó. Chạy từ thư mục gốc: `python -B -m tools.<tên>`.

## Tiếng nói và lời

| Công cụ | Việc |
| --- | --- |
| `transcribe` | Chép lời theo từng từ (footage) |
| `align_words` | Chỉnh lại mốc từng từ theo âm thanh |
| `align_voice` | So lời đọc với kịch bản (explainer) |
| `build_cues` | Sinh `cues.js` của cảnh từ `cues.json` |
| `cut_breath` | Tìm chỗ cắt phạm vào hơi thở |
| `listen_cuts` | Nghe lại chỗ nối sau khi cắt, in chỗ khác với lời |
| `retime_clip` | Chỉnh mốc khi video phát khác bản dùng để chép lời |

## Dựng

| Công cụ | Việc |
| --- | --- |
| `plan_edit` | Xếp phụ đề và chữ nhấn |
| `edit` | Xem và sửa `edit.json` theo mã, có soát trước khi ghi |
| `edit_fields` | Sinh bảng tra trường `docs/edit-fields.md` |
| `build_edit` | Dựng `build/props.json` cho Remotion |
| `still_sheet` | Bảng ảnh các khung, không cần dựng video |
| `frame_kit/` | Vẽ hình minh hoạ theo từng khung |
| `illustration_steps` | Cho hình đã duyệt hiện dần từng bước |
| `harvest_press` | Lấy hình báo chí, xoá thông tin ẩn trong ảnh |

## Soát lỗi

| Công cụ | Việc |
| --- | --- |
| `lint_edit` | Soát `edit.json` với lời, nguồn y khoa và tư liệu; gọi `lint_accent`, `lint_punchy`, `lint_media` |
| `lint_scene` | Soát cảnh explainer; gọi `scene_runtime` để chạy thử trong trình duyệt |
| `check_seek` | Cảnh có ra cùng một hình khi tua tới lui không (dùng `_check_seek_runner.mjs`) |

## Xuất video

| Công cụ | Việc |
| --- | --- |
| `render_edit` | Dựng MP4 của tập footage rồi tự kiểm |
| `render_scenes` | Dựng MP4 của tập explainer |
| `range_http` | Phục vụ video cho trình duyệt lúc dựng |
| `master_edit`, `master_audio` | Cân âm lượng bản dựng |
| `check_render` | So MP4 với nguồn từng khung |
| `clean_episode` | Liệt kê rồi xoá file dựng thừa của tập |

## Bảo trì hệ thống

| Công cụ | Việc |
| --- | --- |
| `machine` | Cấu hình máy này: số luồng dựng, mô hình nghe, thư mục tạm |
| `run_tests` | Chạy bộ kiểm thử |
| `sync_skills` | Chép skill từ `core/skills/` sang thư mục của từng công cụ AI |
| `session_cost` | Quota đã dùng theo tập |

Cấu hình, luật và thư viện chỉnh trên trang web: xem `desk/`.
