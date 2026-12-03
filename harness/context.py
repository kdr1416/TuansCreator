"""Read the layered migration context without changing episode or review records."""

import argparse
import json
import re
import sys
from pathlib import Path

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
    add("episode", directory / "AGENTS.md")
    return {
        "episode": episode_id, "brand_id": brand_record.get("id"),
        "distribution_platform": episode.get("distribution_platform"), "audience": episode.get("audience"),
        "versions": versions, "entries": entries, "overrides": episode.get("overrides", []),
        "warnings": warnings,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episode", required=True)
    args = parser.parse_args(argv)
    try:
        result = read_context(Path.cwd(), args.episode)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
        print(f"context: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
