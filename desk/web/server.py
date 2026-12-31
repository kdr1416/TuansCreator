"""The page's server. It answers this computer only, and only a browser that carries the code made up for this run."""

from __future__ import annotations

import json
import os
import re
import secrets
import socket
import sys
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from desk.common import store
from desk.common.store import StoreError
from desk.web import api

APP = "videocreator-desk"
WEB = Path(__file__).resolve().parent
PIECE, BODY_MAX = 4 << 20, 30 << 20  # bytes of a video per answer; bytes a request may send
PAGE = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8"}
MEDIA = {".mp4": "video/mp4", ".wav": "audio/wav", ".mp3": "audio/mpeg", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
         ".webp": "image/webp", ".ttf": "font/ttf", ".otf": "font/otf", ".woff2": "font/woff2"}
FOLDERS = ("brand/assets", "brand/fonts", "desk/library/previews", "desk/onboard/previews")
POLICY = "default-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
AGAIN = "Trang này đã cũ. Mở lại trang bằng biểu tượng “Video của tôi” trên màn hình."
ODD = "Trang gặp lỗi lạ, chưa làm được việc này. Thử lại một lần; vẫn vậy thì báo người phụ trách, gửi kèm file local/desk.log."


class Handler(BaseHTTPRequestHandler):
    server: Server

    def log_message(self, *args) -> None:
        pass

    def _send(self, status: int, data: bytes = b"", kind: str = "application/json; charset=utf-8", **headers: str) -> None:
        self.send_response(status)
        for name, value in {"Content-Type": kind, "Content-Length": str(len(data)), "Cache-Control": "no-cache", "X-Content-Type-Options": "nosniff",
                            "Referrer-Policy": "no-referrer", "Content-Security-Policy": POLICY, **headers}.items():
            self.send_header(name.replace("_", "-"), value)
        self.end_headers()
        self.wfile.write(data)

    def _json(self, status: int, **answer) -> None:
        self._send(status, json.dumps(answer, ensure_ascii=False).encode())

    def _file(self, path: Path, kind: str) -> None:
        """The part asked for, read first and closed before it is sent: an open file cannot be replaced on Windows."""
        span = self.headers.get("Range")
        with path.open("rb") as stream:
            size = os.fstat(stream.fileno()).st_size
            if not span:
                return self._send(200, stream.read(), kind, Accept_Ranges="bytes")
            found = re.fullmatch(r"bytes=(\d*)-(\d*)", span.strip())
            first, last = found.groups() if found else ("", "")
            start = int(first) if first else max(0, size - int(last or 0))
            end = min(int(last) + 1 if first and last else size, size, start + PIECE)
            if start >= end:
                return self._send(416, Content_Range=f"bytes */{size}")
            stream.seek(start)
            data = stream.read(end - start)
        self._send(206, data, kind, Accept_Ranges="bytes", Content_Range=f"bytes {start}-{end - 1}/{size}")

    def _allowed(self) -> bool:
        """The code of this run, as a cookie so that pictures and videos carry it too."""
        given = dict(pair.strip().partition("=")[::2] for pair in self.headers.get("Cookie", "").split(";"))
        return secrets.compare_digest(given.get(self.server.cookie, "").encode(), self.server.token.encode())

    def do_GET(self) -> None:
        url = urlsplit(self.path)
        query = {key: values[0] for key, values in parse_qs(url.query).items()}
        if self.headers.get("Host") != self.server.name:
            return self._json(403, error=AGAIN)
        if url.path == "/ping":
            return self._json(200, app=APP, root=str(self.server.root))
        if url.path == "/" and secrets.compare_digest(query.get("ma", "").encode(), self.server.token.encode()):
            return self._send(303, Location="/", Set_Cookie=f"{self.server.cookie}={self.server.token}; HttpOnly; SameSite=Strict; Path=/")
        if not self._allowed():
            if url.path == "/":
                return self._send(403, f"<!doctype html><html lang=vi><meta charset=utf-8><title>Video của tôi</title><p>{AGAIN}".encode(), PAGE[".html"])
            return self._json(403, error=AGAIN)
        if url.path.startswith("/api/"):
            return self._answer(api.GET.get(url.path[5:]), query)
        if url.path == "/file":
            path = _media(self.server.root, query.get("path", ""))
            return self._file(path, MEDIA[path.suffix.lower()]) if path else self._json(404, error="Không thấy file này.")
        name = "/index.html" if url.path == "/" else url.path
        path = WEB / name[1:]
        if not re.fullmatch(r"/(?:pages/)?[a-z]+\.(?:html|js|css)", name) or not path.is_file():
            return self._json(404, error="Không có trang này.")
        self._send(200, path.read_bytes(), PAGE[path.suffix])

    def do_POST(self) -> None:
        origin, ours = self.headers.get("Origin"), f"http://{self.server.name}"
        size = int(self.headers.get("Content-Length") or 0)
        if size > BODY_MAX:
            return self._json(413, error="File nặng quá.")
        sent = self.rfile.read(size)  # also when the answer is no: Windows drops an answer sent with the body still unread
        if self.headers.get("Host") != self.server.name:
            return self._json(403, error=AGAIN)
        if self.path == "/open" and origin in (None, ours):  # a second click on the icon; a website would send its own Origin
            self.server.open_page(self.server.address)
            return self._json(200, app=APP)
        if origin != ours or not self._allowed():
            return self._json(403, error=AGAIN)
        try:
            body = json.loads(sent or b"{}")
        except ValueError:
            body = None
        if not isinstance(body, dict):
            return self._json(400, error=ODD)
        self._answer(api.POST.get(self.path.removeprefix("/api/")), body)

    def _answer(self, act, asked: dict) -> None:
        if act is None:
            return self._json(404, error="Không có việc này.")
        try:
            data = act(self.server.root, asked)
        except StoreError as error:
            return self._json(400, error=str(error))
        except Exception:
            with store.LOCK:
                log = self.server.root / "local/desk.log"
                log.parent.mkdir(exist_ok=True)
                with log.open("a", encoding="utf-8") as out:
                    out.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {self.path}\n{traceback.format_exc()}\n")
            return self._json(500, error=ODD)
        self._json(200, data=data, undo=store.last(self.server.root))


def _media(root: Path, name: str) -> Path | None:
    """Drafts, finals, sounds, pictures and fonts; nothing else in the folder leaves through the page."""
    if not name or "\\" in name or ":" in name or "\0" in name:
        return None
    path = (root / name).resolve()
    if not path.is_relative_to(root) or path.suffix.lower() not in MEDIA or not path.is_file():
        return None
    parts = path.relative_to(root).parts
    video = len(parts) == 4 and (parts[0], parts[2], path.suffix.lower()) == ("episodes", "output", ".mp4")
    return path if video or any(path.is_relative_to(root / folder) for folder in FOLDERS) else None


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False  # on Windows it would let two servers share the port

    def __init__(self, root: Path, port: int):
        super().__init__(("127.0.0.1", port), Handler)
        self.root, self.token, self.open_page = Path(root).resolve(), secrets.token_urlsafe(32), webbrowser.open
        self.name, self.cookie = f"127.0.0.1:{self.server_port}", f"ma{self.server_port}"
        self.address = f"http://{self.name}/?ma={self.token}"

    def server_bind(self) -> None:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def handle_error(self, request, client_address) -> None:
        if not isinstance(sys.exception(), ConnectionError):  # the browser left halfway: seeking in a video does that all the time
            super().handle_error(request, client_address)


def make_server(root: Path, port: int = 8770) -> Server:
    return Server(root, port)
