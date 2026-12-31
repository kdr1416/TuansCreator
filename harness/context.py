"""State of an episode, read from its files: gate, live edit, last feedback, open points, draft, lint, next step.

    python -B -m harness.context [--episode <id>] [--json]      (no --episode: the one edited last)

--json prints the full layered context (rules, versions, hashes). Nothing is written.
"""

import argparse
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

from videocreator_harness import settings
from videocreator_harness.episode import file_fingerprint, local_path, read_object


def _relative(root: Path, base: Path, path: str) -> Path:
    if not isinstance(path, str) or not path or Path(path).is_absolute() or Path(path).drive:
        raise ValueError("expected a relative path")
    result = local_path(root, (base.relative_to(root) / path).as_posix())
    if not result.is_relative_to(base):
        raise ValueError(f"path escapes its layer: {path}")
    return result


def load_episode(root: Path, config: dict, episode_id: str) -> tuple[Path, dict]:
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", episode_id):
        raise ValueError("invalid episode ID")
    episodes = _relative(root, root, config["episodes_root"])
    directory = _relative(root, episodes, episode_id)
    record = read_object(directory / "episode.json")
    if record.get("id") != episode_id:
        raise ValueError("episode ID does not match its record")
    return directory, record


def read_context(root: Path, episode_id: str) -> dict:
    root = root.resolve()
    config = read_object(root / "harness" / "config.json")
    core = _relative(root, root, config["core_root"])
    brand = _relative(root, root, config["brand_root"])
    directory, episode = load_episode(root, config, episode_id)
    brand_record = read_object(brand / "brand.json")
    warnings = []
    versions = {}
    for name, layer in (("core", core), ("brand", brand)):
        version_path = layer / "VERSION"
        actual = version_path.read_text(encoding="utf-8-sig").strip()
        pinned = episode[name]["version"]
        versions[name] = {
            "pinned": pinned, "observed": actual,
            "version_file": version_path.relative_to(root).as_posix(),
            "version_sha256": file_fingerprint(version_path),
        }
        if pinned != actual:
            warnings.append(f"{name} version differs: pinned {pinned}, observed {actual}")
    if brand_record.get("id") != episode["brand"]["id"]:
        warnings.append("brand ID differs from the episode pin")
    if brand_record.get("version") != versions["brand"]["observed"]:
        warnings.append("brand.json version differs from brand/VERSION")

    entries = []

    def add(layer, path, *, level=None, status=None):
        observed = versions[layer]["observed"] if layer in versions else episode["version"]
        path = path.resolve()
        if not path.is_relative_to(root):
            raise ValueError("context entry resolves outside the workspace")
        relative = path.relative_to(root).as_posix()
        if not path.is_file():
            warnings.append(f"context entry missing: {relative}")
        entries.append({
            "layer": layer, "path": relative, "version": observed,
            "level": level, "status": status,
            "sha256": file_fingerprint(path) if path.is_file() else None,
        })

    for entry in sorted((core / "rules").glob("*.md")):
        path = _relative(root, core, entry.relative_to(core).as_posix())
        lines = path.read_text(encoding="utf-8-sig").splitlines()
        header = lines[1] if lines and lines[0] == "---" and len(lines) > 1 else ""
        match = re.fullmatch(r"level:\s*(hard|default)", header)
        if not match:
            warnings.append(f"core rule has no valid level: {path.relative_to(root).as_posix()}")
        add("core", path, level=match[1] if match else None)
    add("brand", brand / "AGENTS.md")
    for name in ("style", "tokens"):
        item = brand_record[name]
        add("brand", _relative(root, brand, item["path"]), status=item.get("status"))
    style = episode.get("style")
    if style is not None:  # optional style variant: core/profiles/<profile>/styles/<style>.json + brand doc
        if not isinstance(style, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", style):
            raise ValueError("invalid episode style")
        profile = episode.get("profile", "explainer")
        record_path = _relative(root, core, f"profiles/{profile}/styles/{style}.json")
        try:
            record = read_object(record_path) if record_path.is_file() else {}
        except ValueError:  # shared_numbers names the broken file
            record = {"extends": profile}
        if not record:
            warnings.append(f"style record missing: {record_path.relative_to(root).as_posix()}")
        elif record.get("extends") != profile:
            warnings.append(f"style {style} does not extend profile {profile}")
        add("brand", _relative(root, brand, f"styles/{style}.md"), status=record.get("status"))
    add("episode", directory / "AGENTS.md")
    return {
        "episode": episode_id, "brand_id": brand_record.get("id"),
        "distribution_platform": episode.get("distribution_platform"), "audience": episode.get("audience"),
        "versions": versions, "entries": entries, "overrides": episode.get("overrides", []),
        "warnings": warnings,
    }


NEXT = {"": "G1 · video-script (không thấy mục duyệt nào, đọc decisions.md)", "G1": "G2 · video-look + video-voice", "G2": "G3 · video-build",
        "G3": "G4 · video-review", "G4": "bản cuối · video-release (Owner xác nhận)", "FINAL": "xong; sửa thì mở lại cổng"}


def gate_docs(root: Path, approved: str, profile: str) -> list[str]:
    """Files the next gate needs, from the table in core/rules/workflow.md."""
    workflow = root / "core" / "rules" / "workflow.md"
    if not workflow.is_file():
        return ["core/rules/*.md"]
    found = []
    for line in workflow.read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) == 3 and cells[0] in ("Mọi cổng", NEXT[approved].split(" ")[0]):
            found += re.findall(r"`([^`]+)`", cells[2 if profile == "footage-edit" else 1])
    return found


def shared_numbers(root: Path, docs: list[str], style: str | None, profile: str | None = None) -> list[str]:
    """The value of every {name} these files use for this kind of video, how the work is run (group "work") and the effects turned off."""
    texts = [(root / doc).read_text(encoding="utf-8") for doc in docs if (root / doc).is_file()]
    found = [name for text in texts for name in settings.names(text)]
    try:
        if (root / "brand" / "settings.json").is_file():
            found += [f"work.{key}" for key in settings.load(root, profile, style)["work"]]
        values = [f"{name} {settings.show(settings.resolve(name, root, style, profile))}" for name in dict.fromkeys(found)]
        off = settings.explainer_effects(root, on=False) if profile == "explainer" else []
    except ValueError as error:
        return [f"! {error}"]
    return ([f"Thông số: {' · '.join(values)}"] if values else []) + ([f"Hiệu ứng đang tắt: {', '.join(off)}"] if off else [])


def active_episode(root: Path) -> str | None:
    """The episode whose decisions or edit changed last; None on a computer that has none yet."""
    files = [*root.glob("episodes/*/decisions.md"), *root.glob("episodes/*/edit.json")]
    if not files:
        return None
    return max(files, key=lambda path: path.stat().st_mtime).parent.name


def sections(text: str) -> list[tuple[str, int, list[str]]]:
    """decisions.md as (heading, line, body), oldest first; an undated heading keeps the date above it."""
    found, date = [], ""
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("## "):
            day = re.search(r"(\d{4})-(\d\d)-(\d\d)", line)
            other = re.search(r"(\d\d)/(\d\d)/(\d{4})", line)
            date = "-".join(day.groups() if day else reversed(other.groups())) if day or other else date
            found.append((date, line[3:].strip(), number, []))
        elif found and line.strip():
            found[-1][3].append(line.strip())
    return [item[1:] for item in sorted(found, key=lambda item: item[0])]


def approved_gate(heading: str) -> str:
    """G1..G4 or FINAL when the heading records an approval; "chờ Owner duyệt" does not."""
    said = re.sub(r"\([^)]*chờ[^)]*\)|chờ\s.*?duyệt|vào G[1-4]", "", heading, flags=re.I)
    if not re.search("duyệt", said, re.I):
        return ""
    gate = re.search(r"\bG([1-4])\b", said)
    return "FINAL" if re.search(r"duyệt cuối", said, re.I) else gate[0] if gate else ""


def _cut(text: str, limit: int = 260) -> str:
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def summary(root: Path, episode_id: str) -> list[str]:
    context = read_context(root, episode_id)
    directory, record = load_episode(root, read_object(root / "harness" / "config.json"), episode_id)
    here = directory.relative_to(root).as_posix()
    kind = " / ".join(filter(None, (record.get("profile", "explainer"), record.get("style"))))
    lines = [f"{episode_id} · {kind}"]

    path = directory / "decisions.md"
    parts = sections(path.read_text(encoding="utf-8-sig")) if path.is_file() else []
    log = [part for part in parts if part[0] != "Mở"]
    done = next(((approved_gate(h), h, n) for h, n, _ in reversed(log) if approved_gate(h)), ("", "chưa có mục duyệt", 1))
    lines.append(f"Duyệt gần nhất: {done[1]} (decisions.md:{done[2]})")
    if log and log[-1][1] != done[2]:
        lines.append(f"Mục mới nhất: {log[-1][0]} (decisions.md:{log[-1][1]})")
    lines.append(f"Bước kế: {NEXT[done[0]]}")

    edit_path, edit = directory / "edit.json", None
    if edit_path.is_file():
        edit = read_object(edit_path)
        sha = file_fingerprint(edit_path)
        registration = root / "harness" / "episodes" / f"{episode_id}.json"
        held = (read_object(registration).get("edit_decision") or {}) if registration.is_file() else {}
        state = "đã duyệt" if held.get("sha256") == sha and held.get("status") == "approved" else "chưa đăng ký duyệt đúng bản này"
        lines.append(f"edit.json: {edit.get('revision')} · {len(edit.get('segments', []))} đoạn · {state}")
        stray = sorted(f.name for f in directory.glob("edit*.json") if f != edit_path)
        if stray:
            lines.append(f"  Bản edit khác ở gốc tập, KHÔNG dùng: {', '.join(stray)} (cất vào build/history/)")
        report = directory / "build" / "log" / "lint-edit.json"
        lint = read_object(report) if report.is_file() else {}
        if lint.get("editSha256") == sha:
            codes = [", ".join(f"{code} ×{n}" for code, n in Counter(x["code"] for x in lint[level]).items()) or "0"
                     for level in ("blockers", "warnings")]
            lines.append(f"Lint: chặn {codes[0]} · cảnh báo {codes[1]}")
        else:
            lines.append(f"Lint: chưa chạy trên bản này (python -B -m tools.lint_edit --episode {episode_id})")

    videos = [f for f in (directory / "output").glob("*.mp4") if not f.name.startswith("render-")]
    if videos:
        video = max(videos, key=lambda f: f.stat().st_mtime)
        made = time.strftime("%d/%m %H:%M", time.localtime(video.stat().st_mtime))
        note = " · edit.json đổi SAU file này" if edit and edit_path.stat().st_mtime > video.stat().st_mtime else ""
        report = directory / "build" / "log" / "check-render.json"
        check = read_object(report) if report.is_file() else {}
        if Path(check.get("video", "")) == video and report.stat().st_mtime > video.stat().st_mtime:
            note += f" · check_render: chặn {len(check['blockers'])}, cảnh báo {len(check['warnings'])}"
        else:
            note += " · chưa check_render"
        lines.append(f"MP4 mới nhất: output/{video.name} ({made}){note}")

    for heading, number, body in reversed(log):
        said = [line for line in body if re.match(r"-?\s*(\*\*)?Owner\b[^:]*:", line)]
        if said:
            lines.append(f"Owner nói gần nhất · {heading} (decisions.md:{number}):")
            lines += ["  " + _cut(line) for line in said[:4]]
            break
    for heading, number, body in parts:
        if heading == "Mở" and body:
            rows = [line for line in body if not re.match(r"\|\s*(-|Điểm)", line)]
            lines.append(f"Mở (decisions.md:{number}):")
            lines += ["  " + _cut(line) for line in rows[:8]]
            lines += [f"  … và {len(rows) - 8} dòng nữa"] if len(rows) > 8 else []

    docs = [e["path"] for e in context["entries"] if e["layer"] == "brand" and e["path"].endswith(".md")]
    docs += [own for own in ["brand/rules/rieng.md"] if (root / own).is_file()]  # rules added on the page
    profile = record.get("profile", "explainer")
    docs = list(dict.fromkeys([f"{here}/AGENTS.md", *gate_docs(root, done[0], profile), *docs]))
    lines.append("Đọc: " + ", ".join(docs))
    lines += shared_numbers(root, docs, record.get("style"), profile)
    lines += [f"! {warning}" for warning in context["warnings"]]
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--episode", help="Default: the episode edited last")
    parser.add_argument("--json", action="store_true", help="Full layered context")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        root = Path.cwd().resolve()
        episode_id = args.episode or active_episode(root)
        if not episode_id:
            print("\n".join(["Chưa có video nào.", *shared_numbers(root, [], None)]))
        elif args.json:
            print(json.dumps(read_context(root, episode_id), ensure_ascii=True, indent=2))
        else:
            print("\n".join(summary(root, episode_id)))
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
        print(f"context: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
