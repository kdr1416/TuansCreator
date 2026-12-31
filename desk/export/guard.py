"""PreToolUse hook of the staff copy: a person exports the final on the page, the assistant never does it for them.

It stops an assistant that takes a shortcut, not a program that hides what it does.
"""

from __future__ import annotations

import json
import re
import sys

EXPORT = "Bản cuối do người dùng bấm xuất trên trang. Xem và kiểm trên output/draft-g4.mp4."
TOOLS = "Phần này của máy không sửa ở đây. Đổi cấu hình, quy tắc hay thư viện bằng lệnh của desk."
START = r"(?:^|[\s\"'=(;:/])"  # paths are compared with "/" and in lower case
LOCAL = re.compile(rf"(?<!appdata){START}local/")
FINAL = re.compile(r"final\.mp4|release\.jsonl|desk[./]+export|(?:127\.0\.0\.1|localhost|\[::1\]):877\d")
PROTECTED = re.compile(rf"{START}(?:(?:desk|template|tools|videocreator_harness|core/rules)/|brand/rules/privacy\.md|\.claude/settings)")
WRITES = re.compile(r"(?:>{1,2}|\btee\b|\bsed\b[^|;&]*\s-i\S*|\b(?:cp|mv|rm|del|copy|move|copy-item|move-item|remove-item|set-content|add-content"
                    r"|out-file|new-item|git\s+(?:checkout|restore|apply|reset))\b)([^|;&\n]*)")


def _strings(value) -> list[str]:
    if isinstance(value, dict):
        value = list(value.values())
    return [s for item in value for s in _strings(item)] if isinstance(value, list) else [value] if isinstance(value, str) else []


def decide(tool_name: str, tool_input: dict) -> str | None:
    """Why the call is refused, or None."""
    path = tool_input.get("file_path") or tool_input.get("notebook_path") or tool_input.get("path")
    changes = tool_name in {"Edit", "Write", "MultiEdit", "NotebookEdit"}
    if changes or tool_name in {"Read", "Grep", "Glob"}:
        name = str(path or "").replace("\\", "/").lower()
        if LOCAL.search(name) or changes and FINAL.search(name):
            return EXPORT
        return TOOLS if changes and PROTECTED.search(name) else None
    for text in _strings(tool_input):
        text = text.replace("\\", "/").lower()
        if FINAL.search(text) or LOCAL.search(text):
            return EXPORT
        if any(PROTECTED.search(target) for target in WRITES.findall(text)):
            return TOOLS
    return None


def main() -> None:
    try:
        data = json.loads(sys.stdin.buffer.read())
        reason = decide(data.get("tool_name", ""), data.get("tool_input") or {})
    except Exception:  # fail closed
        reason = "Không đọc được yêu cầu nên chặn cho an toàn."
    if reason:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}))


if __name__ == "__main__":
    main()
