"""Sinh thẻ tra trường edit.json (docs/edit-fields.md) từ hằng số trong code.

    python -B -m tools.edit_fields          # ghi lại thẻ
    python -B -m tools.edit_fields --check  # lỗi khi thẻ cũ hơn code
"""
import json
import sys
from pathlib import Path

from tools import build_edit as B
from tools import lint_punchy as L
from tools import plan_edit as P
from tools.edit import REFS
from videocreator_harness.profile import data_root

ROOT = Path(__file__).resolve().parents[1]
CARD = ROOT / "docs" / "edit-fields.md"
STYLES = data_root(ROOT) / "core" / "profiles" / "footage-edit" / "styles"


def names(values):
    return " ".join(f"`{v}`" for v in values)


def render() -> str:
    styles = []
    for path in sorted(STYLES.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        styles.append(f"- `{path.stem}`: {names(data.get('effects', []))}. Cần ghi `overrides`: {names(data.get('opt_in', [])) or 'không'}.")
    return f"""<!-- Sinh từ code bằng `python -B -m tools.edit_fields`. Không sửa tay. -->

# Trường của edit.json (footage-edit)

Sửa bằng `python -B -m tools.edit`. Giây tính từ đầu đoạn (`segment`), trừ `in`/`out` là giây của clip gốc. Lý do dùng hay không dùng nằm ở `brand/rules/` và style.

## Gốc

`revision` `status` `transcript` `note` `segments` `overlays` `sfx` · `fps` (30) · `media` {{assetId: đường dẫn thay}} · `aroll`: `"audio"` khi tập chỉ có tiếng · `captionStyle`: `"settings"` (cấu hình chung, dùng cho tập mới) hoặc {{`size` `shadow` `top` `phrase` `yieldTo` `calmUnderAccent` `dodge`}} · `grade` {{`saturation` `red` `blue` `gamma` `contrast` `soften`}} · `cine` {{`rack` `drift` `grain` `leak`: [id đoạn]}}

## segments

- Bắt buộc: `id` `clip` `in` `out` `text`, và `claimIds` hoặc `noClaimReason`.
- Hình: `zoom` `zoomOrigin` · `transIn`: {names(B.CUT_FX)} · `picture` {{`clip` `in` `zoom`}} (tiếng đoạn này, hình chỗ khác) · `tailFrames` 1–8.
- Phụ đề: `captions` ["dòng 1 | dòng 2", "{P.PATIENT} lời người bệnh"] · `captionTop`.
- Chỉ ghi chú: `beat` `speaker` `broll`.

## overlays

Chung: `id` `type` `segment` `start` `end` `claimIds` `note` (hiện thành dòng nhỏ dưới `text` và `lower-third`; loại khác chỉ là ghi chú). Trỏ tới mục khác: {names(REFS)}.
`say`: chữ đúng như lời; bộ xếp tự tính `start` `end` `beats` `leadAt` `wordAt`. Chữ trong `(…)` chỉ để tìm đúng chỗ, không hiện. Mỗi thẻ hiện ≥ {{accent.min_sec}} s.

| `type` | Trường riêng |
| --- | --- |
| `text` | `text` (`*đỏ*`), `lead`, `motion`, `say`, `pairWith`, `holdUntil`, `top` 120–1100 (260), `size` 60–160, `variant`: `"number"`, `mark`: {names(B.MARKS)}, `split`: `"word"`, `list` (cần `\\n`; kèm `mark: "implant"` = túi ngực có dấu ? cạnh đúng 3 dòng thể tích, độ nhô, đường kính; bỏ qua `size`), `oneLine`, `keepCaptions`, `hotAt` (cũ, dùng `say`) |
| `broll` | `assetId`, `zoom`, `sourceIn`, `fadeIn`, `fadeOut`, `enter`: {names(B.BROLL_ENTER)} (`float` cho PNG nền trong), `tone` 0.5–1, `box`, `fill`: `"blur"`, `holdSec` |
| `fx` | `fx`, `say` hoặc `start`/`end`, `box` [x, y, w, h] % (`spotlight`), `top` (`stars`) |
| `annotation` | `shape`: {names(B.ANNOTATION_SHAPES)}, `box` hoặc `path` |
| `anim` | `scene`: {names(B.ANIM_SCENES)}; `keys` [{{`t` `dur` + {names(B.ANIM_KEY_FIELDS)}}}]; `notes` [{{`t` `end` `text` `at`}}]; `icons` [{{`t` `end` `kind`: {names(B.ANIM_ICONS)}}}]; `blinks`, `fadeIn`, `box`, `label`: false |
| `icon` | `assetId`, `anchor`: `"caption"` |
| `review` | `text`, `name` |
| `lower-third` | `text`, `note` (dòng chuyên khoa) |

### motion của chữ

- Mọi tập: {names(B.ACCENT_MOTION)}. `stack` ≤ 3 từ, không có số.
- Cần style bật: {names(B.STYLE_MOTION)}.
- {names(P.MEANING_MOTION)}: cần `say`, một cụm `*đỏ*` ở cuối, không `lead`/`mark`. `highlight` cần `*…*`. `stamp` ≤ 3 từ. `countup`: `text` = số + đơn vị.
- `split` và `hotAt` chỉ chạy với {names(B.PUNCHY_LINE)}.

### fx

{names(B.FRAME_FX)}

- Động vào khung quay, mỗi lúc một cái: {names(L.CAMERA)}. Ánh sáng nền, mỗi lúc một cái: {names(L.AMBIENT)}.
- Tối đa một lần mỗi video: {names(L.ONCE)}. Độ dài: `mono` ≤ {{effects.mono_max_sec}} s, `spam` ≤ {L.MAX_LEN['spam']} s, `speedlines` {{effects.speedlines_sec}} s. Nháy ≤ {L.FLICKER_MAX} lần/giây.
- Không đặt trên B-roll: {names(L.OFF_BROLL)}.

### Style được bật

{chr(10).join(styles)}

## sfx

`id` `assetId` `volume` `trimStart` `length` và một trong hai: `on` (id overlay) + `beat` + `start` (lệch), hoặc `segment` + `start`.
"""


def main(argv=None) -> int:
    text = render()
    if "--check" in (sys.argv[1:] if argv is None else argv):
        if not CARD.is_file() or CARD.read_text(encoding="utf-8") != text:
            print("docs/edit-fields.md cũ hơn code: chạy python -B -m tools.edit_fields")
            return 1
        print("docs/edit-fields.md khớp code")
        return 0
    CARD.write_text(text, encoding="utf-8", newline="\n")
    print(f"docs/edit-fields.md: {len(text.encode('utf-8'))} byte")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
