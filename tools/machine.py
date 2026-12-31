#!/usr/bin/env python3
"""How this computer runs the heavy steps: render lanes, speech model, temp folder, Chrome.

    python -B -m tools.machine [--write]

Prints what was measured and the settings that fit. --write saves them to local/machine.json; keys the user changed
since the last write, plus "user" and "backup_dir", stay as they are.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILE = "local/machine.json"
RAM_MIN, DISK_MIN, SLACK = 16, 40, 1  # GB; Windows reports up to 1 GB less RAM than is installed


def find_chrome() -> str:
    roots = [os.environ.get(k) for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
    paths = [Path(r) / "Google/Chrome/Application/chrome.exe" for r in roots if r]
    return str(next((p for p in paths if p.is_file()), r"C:\Program Files\Google\Chrome\Application\chrome.exe"))


def temp_folder() -> str:
    return "D:/Temp/remotion" if Path("D:/").exists() else (Path(tempfile.gettempdir()) / "remotion").as_posix()


def _saved(root: Path) -> dict:
    try:
        data = json.loads((root / FILE).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def load(root: Path = ROOT) -> dict:
    base = {"lanes": 3, "whisper_model": "large-v3", "device": "auto", "compute_type": "auto",
            "temp": temp_folder(), "chrome": find_chrome(), "user": "", "backup_dir": ""}
    return {**base, **{k: v for k, v in _saved(root).items() if k in base}}


class _Memory(ctypes.Structure):
    _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong), *((n, ctypes.c_ulonglong) for n in (
        "total", "free", "page_total", "page_free", "virtual_total", "virtual_free", "extended"))]


def measure() -> dict:
    memory = _Memory(length=ctypes.sizeof(_Memory))
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory))
    gpu, vram = "", 0.0
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=20, check=True).stdout
        cards = [line.rsplit(",", 1) for line in out.strip().splitlines()]
        gpu, mib = max(cards, key=lambda c: float(c[1]))
        vram = float(mib) / 1024
    except (OSError, ValueError, subprocess.SubprocessError):
        pass  # no NVIDIA card or driver
    return {"ram_gb": round(memory.total / 2**30, 1), "free_gb": round(shutil.disk_usage(ROOT).free / 2**30, 1),
            "vram_gb": round(vram, 1), "gpu": gpu.strip()}


def choose(m: dict) -> dict:
    ram, vram = m["ram_gb"] + SLACK, m["vram_gb"]
    if vram >= 7.5:
        tier, speech = "Đủ" if ram >= 24 else "Vừa", ("large-v3", "auto", "auto")
    elif vram >= 3.5:
        tier, speech = "Vừa", ("large-v3", "cuda", "int8_float16")
    else:
        tier, speech = "Nhẹ", ("medium", "cpu", "int8")
    lanes = 1 if ram < 24 or tier == "Nhẹ" else 3 if tier == "Đủ" else 2
    refuse = None
    if ram < RAM_MIN:
        refuse = f"RAM {m['ram_gb']:g} GB, cần từ {RAM_MIN} GB."
    elif m["free_gb"] < DISK_MIN:
        refuse = f"Còn {m['free_gb']:g} GB trống trên ổ này, cần từ {DISK_MIN} GB."
    return {"tier": tier, "lanes": lanes, "whisper_model": speech[0], "device": speech[1], "compute_type": speech[2],
            "refuse": refuse}


def write(root: Path = ROOT) -> dict:
    saved, fit = _saved(root), choose(measure())
    auto = {k: fit[k] for k in ("lanes", "whisper_model", "device", "compute_type")}
    auto |= {"temp": temp_folder(), "chrome": find_chrome()}
    before = saved.get("auto", {})
    mine = {k: v for k, v in saved.items() if k != "auto" and v != before.get(k)}
    data = {"user": "", "backup_dir": "", **auto, **mine, "auto": auto}
    path = root / FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    fresh = path.with_suffix(".tmp")
    fresh.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(fresh, path)
    return data


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--write", action="store_true", help=f"Save to {FILE}")
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    measured = measure()
    fit = choose(measured)
    print(f"RAM {measured['ram_gb']:g} GB · ổ trống {measured['free_gb']:g} GB · "
          f"{measured['gpu'] or 'không có NVIDIA'} {measured['vram_gb']:g} GB")
    if fit["refuse"]:
        print(f"Máy này không đủ: {fit['refuse']}")
        if not a.write:  # the installer has already let this computer in, and has used up some of the space itself
            return 1
    print(f"Mức {fit['tier']}: {fit['lanes']} luồng dựng, nhận lời {fit['whisper_model']} / {fit['device']} / {fit['compute_type']}")
    if a.write:
        write()
        print(f"Đã ghi {FILE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
