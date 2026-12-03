"""Static file handler with HTTP Range support (206), so Chromium can seek <video> served from the workspace.

The stdlib SimpleHTTPRequestHandler ignores Range: Chromium then cannot seek a video and every
evidenceVideo stays on its first frame. Usage: functools.partial(RangeHandler, directory=...).
Run standalone for previews: python -B -m tools.range_http [port]  (serves the current directory).
"""
from __future__ import annotations

import http.server
import os
import re
import sys

_RANGE = re.compile(r"bytes=(\d*)-(\d*)$")


class RangeHandler(http.server.SimpleHTTPRequestHandler):
    _span: tuple[int, int] | None = None

    def end_headers(self) -> None:
        self.send_header("Accept-Ranges", "bytes")
        super().end_headers()

    def send_head(self):
        self._span = None
        header = self.headers.get("Range")
        if not header:
            return super().send_head()
        path = self.translate_path(self.path)
        if os.path.isdir(path):
            return super().send_head()
        match = _RANGE.match(header.strip())
        try:
            f = open(path, "rb")
        except OSError:
            self.send_error(404, "File not found")
            return None
        size = os.fstat(f.fileno()).st_size
        if not match or (match.group(1) == "" and match.group(2) == ""):
            f.close()
            self.send_error(416, "Bad range")
            return None
        if match.group(1) == "":  # suffix range: last N bytes
            start, end = max(0, size - int(match.group(2))), size - 1
        else:
            start = int(match.group(1))
            end = min(int(match.group(2)), size - 1) if match.group(2) else size - 1
        if start >= size or start > end:
            f.close()
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{size}")
            self.end_headers()
            return None
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        f.seek(start)
        self._span = (start, end)
        return f

    def copyfile(self, source, outputfile) -> None:
        if self._span is None:
            return super().copyfile(source, outputfile)
        remaining = self._span[1] - self._span[0] + 1
        while remaining > 0:
            chunk = source.read(min(1 << 16, remaining))
            if not chunk:
                break
            outputfile.write(chunk)
            remaining -= len(chunk)


class QuietRangeHandler(RangeHandler):
    def log_message(self, *args) -> None:  # no per-request log lines
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), QuietRangeHandler)
    print(f"Serving {os.getcwd()} with Range support on http://127.0.0.1:{port}/", flush=True)
    server.serve_forever()
