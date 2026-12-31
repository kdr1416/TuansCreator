<!-- Sinh từ code bằng `python -B -m tools.edit_fields`. Không sửa tay. -->

# Trường của edit.json (footage-edit)

Sửa bằng `python -B -m tools.edit`. Giây tính từ đầu đoạn (`segment`), trừ `in`/`out` là giây của clip gốc. Lý do dùng hay không dùng nằm ở `brand/rules/` và style.

## Gốc

`revision` `status` `transcript` `note` `segments` `overlays` `sfx` · `fps` (30) · `media` {assetId: đường dẫn thay} · `aroll`: `"audio"` khi tập chỉ có tiếng · `captionStyle`: `"settings"` (cấu hình chung, dùng cho tập mới) hoặc {`size` `shadow` `top` `phrase` `yieldTo` `calmUnderAccent` `dodge`} · `grade` {`saturation` `red` `blue` `gamma` `contrast` `soften`} · `cine` {`rack` `drift` `grain` `leak`: [id đoạn]}

## segments

- Bắt buộc: `id` `clip` `in` `out` `text`, và `claimIds` hoặc `noClaimReason`.
- Hình: `zoom` `zoomOrigin` · `transIn`: `punch` `whip` `flash` `glide` `sway` · `picture` {`clip` `in` `zoom`} (tiếng đoạn này, hình chỗ khác) · `tailFrames` 1–8.
- Phụ đề: `captions` ["dòng 1 | dòng 2", "BN: lời người bệnh"] · `captionTop`.
- Chỉ ghi chú: `beat` `speaker` `broll`.

## overlays

Chung: `id` `type` `segment` `start` `end` `claimIds` `note` (hiện thành dòng nhỏ dưới `text` và `lower-third`; loại khác chỉ là ghi chú). Trỏ tới mục khác: `segment` `on` `pairWith` `holdUntil`.
`say`: chữ đúng như lời; bộ xếp tự tính `start` `end` `beats` `leadAt` `wordAt`. Chữ trong `(…)` chỉ để tìm đúng chỗ, không hiện. Mỗi thẻ hiện ≥ {accent.min_sec} s.

| `type` | Trường riêng |
| --- | --- |
| `text` | `text` (`*đỏ*`), `lead`, `motion`, `say`, `pairWith`, `holdUntil`, `top` 120–1100 (260), `size` 60–160, `variant`: `"number"`, `mark`: `x` `check` `warn` `implant`, `split`: `"word"`, `list` (cần `\n`; kèm `mark: "implant"` = túi ngực có dấu ? cạnh đúng 3 dòng thể tích, độ nhô, đường kính; bỏ qua `size`), `oneLine`, `keepCaptions`, `hotAt` (cũ, dùng `say`) |
| `broll` | `assetId`, `zoom`, `sourceIn`, `fadeIn`, `fadeOut`, `enter`: `iris` `push` `pop` `split` (`float` cho PNG nền trong), `tone` 0.5–1, `box`, `fill`: `"blur"`, `holdSec` |
| `fx` | `fx`, `say` hoặc `start`/`end`, `box` [x, y, w, h] % (`spotlight`), `top` (`stars`) |
| `annotation` | `shape`: `circle` `arrow`, `box` hoặc `path` |
| `anim` | `scene`: `eyes` `breast` `implant` `torso` `pectus`; `keys` [{`t` `dur` + `ease` `left` `right` `both` `cam` `measure` `energy` `breast` `implant` `torso` `pectus`}]; `notes` [{`t` `end` `text` `at`}]; `icons` [{`t` `end` `kind`: `clock` `battery`}]; `blinks`, `fadeIn`, `box`, `label`: false |
| `icon` | `assetId`, `anchor`: `"caption"` |
| `review` | `text`, `name` |
| `lower-third` | `text`, `note` (dòng chuyên khoa) |

### motion của chữ

- Mọi tập: `slam` `pop` `mask` `marker` `underline` `stack`. `stack` ≤ 3 từ, không có số.
- Cần style bật: `sparkle` `burst` `spam` `drop` `reveal` `stamp` `snap` `highlight` `countup` `stone` `warp` `press` `swell`.
- `stone` `warp` `press` `swell`: cần `say`, một cụm `*đỏ*` ở cuối, không `lead`/`mark`. `highlight` cần `*…*`. `stamp` ≤ 3 từ. `countup`: `text` = số + đơn vị.
- `split` và `hotAt` chỉ chạy với `pop` `drop` `reveal` `stamp` `snap`.

### fx

`mono` `invert` `alert` `speedlines` `punchzoom` `shake` `glitch` `shockwave` `warmglow` `sunrays` `heartbeat` `shine` `softring` `hearts` `stars` `chroma` `cinebars` `dolly` `ghost` `focuspull` `spotlight` `lightleak`

- Động vào khung quay, mỗi lúc một cái: `punchzoom` `shake` `heartbeat` `dolly` `ghost` `focuspull` `spotlight`. Ánh sáng nền, mỗi lúc một cái: `warmglow` `sunrays` `heartbeat` `hearts` `lightleak`.
- Tối đa một lần mỗi video: `mono` `invert` `spam`. Độ dài: `mono` ≤ {effects.mono_max_sec} s, `spam` ≤ 1.5 s, `speedlines` {effects.speedlines_sec} s. Nháy ≤ 3 lần/giây.
- Không đặt trên B-roll: `burst` `spam` `stamp` `countup` `review`.

### Style được bật

- `footage-edit-punchy`: `mono` `invert` `alert` `speedlines` `punchzoom` `shake` `mark` `sparkle` `burst` `spam` `drop` `reveal` `stamp` `snap` `float` `fill-blur` `highlight` `countup` `stone` `warp` `press` `swell` `review` `glitch` `shockwave` `warmglow` `sunrays` `heartbeat` `shine` `softring` `hearts` `stars` `chroma` `cinebars` `dolly` `ghost` `focuspull` `spotlight` `lightleak`. Cần ghi `overrides`: `invert`.

## sfx

`id` `assetId` `volume` `trimStart` `length` và một trong hai: `on` (id overlay) + `beat` + `start` (lệch), hoặc `segment` + `start`.
