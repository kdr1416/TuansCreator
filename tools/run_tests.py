#!/usr/bin/env python3
"""Run the whole test suite in parallel, or only the tests that reach the files named.

    python -B -m tools.run_tests                      # everything, under a minute
    python -B -m tools.run_tests tools/edit.py        # tests that import it, directly or not

A file that is not Python (rules, tokens, tsx) runs everything. Prints failures only.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKERS = 5
SPLIT = ("test_check_seek", "test_lint_scene", "test_desk_page")  # slow browser tests: one process per test
PACKAGES = r"(?:tools|harness|videocreator_harness|desk|staff)"
TESTS = [d for d in (ROOT / "tests", ROOT / "desk" / "tests", ROOT / "staff" / "tests") if d.is_dir()]


def links(path: Path) -> set[Path]:
    """Project files a Python file mentions: imports, and `tools.x`, `desk.settings.values` or `tools/x.py` in a command."""
    text = path.read_text(encoding="utf-8")
    names = set(re.findall(rf"\b({PACKAGES}(?:[./]\w+)+)", text)) | set(re.findall(r"^\s*(?:from|import) (test_\w+)", text, re.M))
    for package, listed in re.findall(rf"^\s*from ({PACKAGES}(?:\.\w+)*) import (\([^)]*\)|[^\n]*)", text, re.M):
        names |= {f"{package}.{name}" for name in re.findall(r"\w+", listed)}
    for package in re.findall(rf"\"-m\", \"({PACKAGES})\"", text):
        names.add(f"{package}.__main__")
    files = {base / f"{re.sub('[./]', '/', n)}.py" for n in names for base in (TESTS if n.startswith("test_") else [ROOT])}
    return {f for f in files if f.is_file()}


def related(paths: list[str]) -> set[str]:
    """Test modules whose imports reach one of `paths`."""
    tests = sorted(file for folder in TESTS for file in folder.glob("test_*.py"))
    wanted = {(ROOT / p).resolve() for p in paths}
    if missing := [str(p) for p in wanted if not p.exists()]:
        raise SystemExit(f"no such file: {', '.join(missing)}")
    if any(p.suffix != ".py" for p in wanted):
        return {t.stem for t in tests}
    found, seen_links = set(), {}
    for test in tests:
        queue, seen = [test], set()
        while queue:
            if (file := queue.pop()) in seen:
                continue
            seen.add(file)
            if file not in seen_links:
                seen_links[file] = links(file)
            queue += seen_links[file]
        if seen & wanted:
            found.add(test.stem)
    return found


def cases(suite: unittest.TestSuite) -> list[unittest.TestCase]:
    return [c for item in suite for c in (cases(item) if isinstance(item, unittest.TestSuite) else [item])]


def run(names: tuple[str, ...]) -> tuple[int, int, str]:
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(map(str, [*TESTS, ROOT])), "PYTHONIOENCODING": "utf-8",
           "VIDEO_SETTINGS_ROOT": str(ROOT / "tests" / "fixtures" / "repo")}  # not what the person is tuning
    done = subprocess.run([sys.executable, "-B", "-m", "unittest", *names], cwd=ROOT, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    ran = re.search(r"^Ran (\d+) tests?", done.stderr, re.M)
    return done.returncode, int(ran.group(1)) if ran else 0, done.stdout + done.stderr


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("files", nargs="*", help="Changed files; none = every test")
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    began, only = time.time(), related(a.files) if a.files else None
    sys.path[:0] = map(str, [*TESTS, ROOT])
    found = [c.id() for folder in TESTS for c in cases(unittest.TestLoader().discover(str(folder)))]
    # a module that does not import shows up as unittest.loader._FailedTest.<module>
    found = [i.removeprefix("unittest.loader._FailedTest.") for i in found]
    found = [i for i in found if only is None or i.split(".")[0] in only]
    if not found:
        print("No test reaches these files.")
        return 1 if only is None else 0
    jobs = [(i,) for i in found if i.startswith(SPLIT)] + [(m,) for m in sorted({i.split(".")[0] for i in found}) if m not in SPLIT]
    ran, failed = 0, []
    with ThreadPoolExecutor(WORKERS) as pool:
        for names, (code, count, output) in zip(jobs, pool.map(run, jobs)):
            ran += count
            if code:
                failed.append(names[0])
                print(f"--- {names[0]}\n{output.strip()}\n")
    print(f"{ran}/{len(found)} tests, {len(failed)} failed{': ' + ', '.join(failed) if failed else ''} ({time.time() - began:.0f} s)")
    return 1 if failed or ran != len(found) else 0


if __name__ == "__main__":
    sys.exit(main())
