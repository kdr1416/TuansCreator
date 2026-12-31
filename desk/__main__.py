"""Open the page: python -B -m desk"""

from __future__ import annotations

import contextlib
import http.client
import json
import sys
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from desk.common.store import StoreError
from desk.web.server import APP, Server, make_server

ROOT = Path(__file__).resolve().parents[1]
PORTS = range(8770, 8780)


def _ask(port: int, method: str, path: str, timeout: float) -> dict | None:
    """The answer of the page on this port; None when something else, or nothing, is there."""
    with contextlib.closing(http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)) as line:
        try:
            line.request(method, path)
            answer = json.loads(line.getresponse().read(4096))
        except (OSError, http.client.HTTPException, ValueError):
            return None
    return answer if isinstance(answer, dict) and answer.get("app") == APP else None


def launch(root: Path = ROOT, ports=PORTS, open_page=webbrowser.open) -> Server | None:
    """Show this copy's page. Returns the server to run, or None when the page was already running."""
    root = Path(root).resolve()

    def running(port: int, timeout: float) -> bool:
        found = _ask(port, "GET", "/ping", timeout)
        return bool(found and found.get("root") == str(root) and _ask(port, "POST", "/open", 5))

    with ThreadPoolExecutor(len(ports)) as pool:
        here = [port for port, found in zip(ports, pool.map(lambda p: _ask(p, "GET", "/ping", 0.5), ports)) if found and found.get("root") == str(root)]
    if any(running(port, 2) for port in here):
        return None
    for port in ports:
        try:
            server = make_server(root, port)
        except OSError:  # taken, perhaps by a second click a moment ago
            if running(port, 2):
                return None
            continue
        server.open_page = open_page
        open_page(server.address)
        return server
    raise StoreError("Chưa mở được trang vì máy đang bận hết chỗ. Khởi động lại máy rồi mở lại.")


def main() -> int:
    try:
        server = launch()
    except StoreError as error:
        print(error)
        return 1
    if server:
        print("Trang đang chạy. Đóng cửa sổ này là tắt trang.")
        with contextlib.suppress(KeyboardInterrupt):
            server.serve_forever()
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    sys.exit(main())
