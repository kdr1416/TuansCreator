"""PreToolUse hook: Higgsfield MCP chỉ dùng Video Face Swap, mỗi lần gọi Owner duyệt.

Tool `mcp__higgsfield__*` có tên không chứa "face swap" bị chặn; tool face swap luôn hỏi Owner.
Xem core/rules/medical-release.md.
"""
import json
import re
import sys

# MCP tự thêm (higgsfield) và connector claude.ai "Higgsfield AI".
PREFIX = re.compile(r"^mcp__(higgsfield|2af7ea31-cc3d-46e0-9418-5e95d1dc69da)__")
FACE_SWAP = re.compile(r"face[_\-\s]?swap", re.I)


def decide(tool_name: str) -> dict | None:
    m = PREFIX.match(tool_name)
    if not m:
        return None
    if FACE_SWAP.search(tool_name[m.end():]):
        decision, reason = "ask", "Upload footage người bệnh lên Higgsfield: Owner duyệt từng lần, ghi decisions.md."
    else:
        decision, reason = "deny", "Higgsfield chỉ được dùng Video Face Swap (core/rules/medical-release.md)."
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                   "permissionDecision": decision,
                                   "permissionDecisionReason": reason}}


def main() -> None:
    try:
        data = json.load(sys.stdin)
        out = decide(data.get("tool_name", ""))
    except Exception:  # fail closed: hook chỉ chạy cho mcp__higgsfield__*
        out = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                      "permissionDecisionReason": "higgsfield_guard lỗi đọc input; chặn để an toàn."}}
    if out:
        print(json.dumps(out))


if __name__ == "__main__":
    main()
