"""desk/web: who may call the page's server, which files it hands out, and what happens on a second start."""
import base64
import contextlib
import http.client
import io
import json
import os
import shutil
import socket
import tempfile
import threading
import unittest
import wave
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

from test_desk_settings import PUNCHY, ROOT, make_root

import desk.__main__ as main
from desk.common import store
from desk.web import api, server

OWN = f"core/profiles/footage-edit/styles/{PUNCHY}.json"


def fill(root: Path) -> None:
    """A copy with one video, the rules and the skills."""
    make_root(root)
    for name in ("brand/rules", "brand/styles", "core/skills/video-voice"):
        for base in (root, root / "template"):
            shutil.copytree(ROOT / name, base / name)
    for name in ("brand/STYLE.md", "brand/assets/sfx/sfx.csv"):
        shutil.copy(ROOT / name, root / name)
    here = root / "episodes/a"
    for folder in ("output", "source"):
        (here / folder).mkdir(parents=True)
    (here / "episode.json").write_text(json.dumps({"id": "a", "profile": "footage-edit", "topic": "Tập thử"}), encoding="utf-8")
    (here / "edit.json").write_text("{}", encoding="utf-8")
    (here / "source/claims.csv").write_text("bí mật", encoding="utf-8")
    (here / "output/draft-g4.mp4").write_bytes(bytes(range(256)) * 4)


def beep() -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as wav:
        wav.setparams((1, 2, 48000, 0, "NONE", ""))
        wav.writeframes(b"\x00\x40\x00\xc0" * 6000)
    return out.getvalue()


class Running(unittest.TestCase):
    """A server over a folder with accents and spaces."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)  # a last request may still be reading
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name) / "Nguyễn Văn A" / "Video của tôi"
        fill(self.root)
        self.server = self.start(server.make_server(self.root, 0))
        self.port = self.server.server_port

    def start(self, made):
        threading.Thread(target=made.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        self.addCleanup(made.server_close)
        self.addCleanup(made.shutdown)
        return made

    def call(self, method, path, body=None, headers=None, drop=()):
        usual = {"Host": f"127.0.0.1:{self.port}", "Cookie": f"ma{self.port}={self.server.token}",
                 "Origin": f"http://127.0.0.1:{self.port}", "Content-Type": "application/json"}
        if method == "GET":
            del usual["Origin"], usual["Content-Type"]
        sent = {k: v for k, v in {**usual, **(headers or {})}.items() if k not in drop}
        with contextlib.closing(http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)) as line:
            line.request(method, path, None if body is None else json.dumps(body).encode(), sent)
            answer = line.getresponse()
            answer.data = answer.read()
            return answer

    def get(self, path):
        answer = self.call("GET", path)
        self.assertEqual(answer.status, 200, answer.data.decode())
        return json.loads(answer.data)["data"]

    def post(self, path, **body):
        answer = self.call("POST", path, body)
        self.assertEqual(answer.status, 200, answer.data.decode())
        return json.loads(answer.data)

    def refused(self, path, **body):
        answer = self.call("POST", path, body)
        self.assertEqual(answer.status, 400, answer.data.decode())
        return json.loads(answer.data)["error"]


class DoorTest(Running):
    def test_needs_the_code(self):
        for method, path in (("GET", "/"), ("GET", "/app.js"), ("GET", "/api/videos"), ("GET", "/file?path=episodes/a/output/draft-g4.mp4"), ("POST", "/api/undo")):
            for headers in ({"Cookie": ""}, {"Cookie": f"ma{self.port}=sai"}, {"Cookie": f"ma{self.port}=sáng".encode("utf-8").decode("latin-1")}):
                with self.subTest(path=path, headers=headers):
                    self.assertEqual(self.call(method, path, {} if method == "POST" else None, headers).status, 403)
        self.assertEqual(self.call("GET", "/?ma=sai", drop=("Cookie",)).status, 403)
        page = self.call("GET", "/", drop=("Cookie",)).data.decode()
        self.assertIn("Mở lại trang bằng biểu tượng", page)

    def test_code_becomes_a_cookie(self):
        answer = self.call("GET", f"/?ma={self.server.token}", drop=("Cookie",))
        self.assertEqual((answer.status, answer.getheader("Location")), (303, "/"))
        cookie = answer.getheader("Set-Cookie")
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Strict", cookie)
        page = self.call("GET", "/", headers={"Cookie": cookie.split(";")[0]})
        self.assertEqual(page.status, 200)
        self.assertNotIn(self.server.token, page.data.decode())

    def test_new_code_each_run(self):
        self.assertNotEqual(self.server.token, self.start(server.make_server(self.root, 0)).token)
        self.assertGreaterEqual(len(self.server.token), 32)

    def test_wrong_host(self):
        for host in ("evil.example", f"localhost.evil.example:{self.port}", "127.0.0.1:1", f"localhost:{self.port}"):
            for path in ("/", "/ping", "/api/videos"):
                with self.subTest(host=host, path=path):
                    self.assertEqual(self.call("GET", path, headers={"Host": host}).status, 403)

    def test_wrong_origin(self):
        for headers, drop in (({"Origin": "http://evil.example"}, ()), ({"Origin": "null"}, ()), ({}, ("Origin",))):
            with self.subTest(headers=headers):
                self.assertEqual(self.call("POST", "/api/undo", {}, headers, drop).status, 403)
        self.assertEqual(self.call("POST", "/open", headers={"Origin": "http://evil.example"}).status, 403)

    def test_refusal_arrives_when_a_file_was_sent_along(self):
        for headers in ({"Cookie": ""}, {"Host": "evil.example"}):
            with self.subTest(headers=headers):
                answer = self.call("POST", "/api/library/add", {"data": "x" * (8 << 20)}, headers)
                self.assertEqual((answer.status, json.loads(answer.data)["error"]), (403, server.AGAIN))

    def test_only_this_computer(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")

    def test_body_limits(self):
        with contextlib.closing(http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)) as line:
            line.putrequest("POST", "/api/undo", skip_host=True)
            for name, value in (("Host", f"127.0.0.1:{self.port}"), ("Origin", f"http://127.0.0.1:{self.port}"),
                                ("Cookie", f"ma{self.port}={self.server.token}"), ("Content-Length", str(31 * 1024 * 1024))):
                line.putheader(name, value)
            line.endheaders()
            self.assertEqual(line.getresponse().status, 413)
        self.assertEqual(self.call("POST", "/api/undo", ["không phải bảng"]).status, 400)

    def test_page_is_shut_in(self):
        answer = self.call("GET", "/")
        policy = answer.getheader("Content-Security-Policy")
        for rule in ("default-src 'self'", "frame-ancestors 'none'", "form-action 'none'"):
            self.assertIn(rule, policy)
        self.assertNotIn("unsafe", policy)
        self.assertEqual(answer.getheader("X-Content-Type-Options"), "nosniff")
        self.assertEqual(self.call("GET", "/app.js").getheader("Content-Type"), "text/javascript; charset=utf-8")

    def test_unknown_paths(self):
        for path in ("/api/khong-co", "/server.py", "/pages/../server.py", "/pages/%2e%2e/server.py", "/__pycache__/x.pyc", "/c:/windows/win.ini"):
            with self.subTest(path=path):
                self.assertEqual(self.call("GET", path).status, 404)


class FileTest(Running):
    def test_only_listed_files(self):
        (self.root / "episodes/a/output/log.json").write_text("{}")
        for path in ("episodes/a/source/claims.csv", "episodes/a/output/log.json", "episodes/a/output/../source/claims.csv", "../x.mp4", "local/machine.json",
                     "brand/settings.json", "brand/fonts/../settings.json", "episodes/a/output/khong-co.mp4", "episodes%5Ca%5Coutput%5Cdraft-g4.mp4",
                     "C:/Windows/win.ini", "episodes/a/output/draft-g4.mp4::$DATA", "brand/assets", ""):
            with self.subTest(path=path):
                self.assertEqual(self.call("GET", f"/file?path={path}").status, 404)
        sound = self.root / "brand/assets/sfx/sfx-thử.wav"
        sound.write_bytes(beep())
        answer = self.call("GET", "/file?path=brand/assets/sfx/sfx-th%E1%BB%AD.wav")
        self.assertEqual((answer.status, answer.data), (200, beep()))
        self.assertEqual(self.call("GET", "/file?path=brand/fonts/fonts.json").status, 404)

    def video(self, span):
        answer = self.call("GET", "/file?path=episodes/a/output/draft-g4.mp4&v=1", headers={"Range": span})
        return answer.status, answer.getheader("Content-Range"), len(answer.data)

    def test_video_seeks(self):
        self.assertEqual(self.video("bytes=0-99"), (206, "bytes 0-99/1024", 100))
        self.assertEqual(self.video("bytes=1000-"), (206, "bytes 1000-1023/1024", 24))
        self.assertEqual(self.video("bytes=-10"), (206, "bytes 1014-1023/1024", 10))
        self.assertEqual(self.video("bytes=5000-")[:2], (416, "bytes */1024"))
        self.assertEqual(self.video("bytes=-")[0], 416)
        self.assertEqual(self.call("GET", "/file?path=episodes/a/output/draft-g4.mp4").getheader("Content-Type"), "video/mp4")

    def test_long_video_comes_in_pieces(self):
        with mock.patch.object(server, "PIECE", 100):
            self.assertEqual(self.video("bytes=0-"), (206, "bytes 0-99/1024", 100))

    def test_watching_does_not_lock_the_draft(self):
        draft = self.root / "episodes/a/output/draft-g4.mp4"
        draft.write_bytes(os.urandom(12 << 20))
        with contextlib.closing(socket.create_connection(("127.0.0.1", self.port), 20)) as line:
            line.sendall(f"GET /file?path=episodes/a/output/draft-g4.mp4 HTTP/1.1\r\nHost: 127.0.0.1:{self.port}\r\n"
                         f"Cookie: ma{self.port}={self.server.token}\r\nRange: bytes=0-\r\n\r\n".encode())
            line.recv(100)  # the browser stopped reading halfway
            draft.with_name("mới.mp4").write_bytes(b"x")
            os.replace(draft.with_name("mới.mp4"), draft)


class ApiTest(Running):
    def test_everything_the_page_reads(self):
        self.assertEqual([video["title"] for video in self.get("/api/videos")], ["Tập thử"])
        self.assertIn("problems", self.get("/api/review?id=a"))
        found = self.get(f"/api/settings?style={PUNCHY}")
        self.assertEqual(len(found["groups"]), 10)
        self.assertEqual([(kind["id"], kind["name"]) for kind in found["styles"]],
                         [("explainer", "Video giải thích"), ("footage-edit", "Footage cơ bản"), (PUNCHY, "Footage nhịp nhanh")])
        self.assertTrue(all(kind["about"] for kind in found["styles"]))
        self.assertTrue(self.get(f"/api/rules?style={PUNCHY}")["groups"])
        self.assertEqual(self.get("/api/skills")[0]["id"], "video-voice")
        self.assertEqual(set(self.get(f"/api/library?style={PUNCHY}")["items"]), {"sfx", "images", "effects", "fonts"})
        self.assertIn("measured", self.get("/api/machine"))

    def test_explainer_sees_its_own_settings(self):
        groups = {group["name"]: [item["id"] for item in group["items"]] for group in self.get("/api/settings?style=explainer")["groups"]}
        self.assertIn("explainer.scene_sec", groups["Video giải thích"])
        self.assertIn("work.hooks", groups["Cách làm việc"])
        self.assertIn("css.primary", groups["Phụ đề"])
        self.assertNotIn("caption.top", groups["Phụ đề"])
        self.assertNotIn("Hình chèn", groups)

    def test_save_and_undo(self):
        seen = self.get(f"/api/settings?style={PUNCHY}")
        answer = self.post("/api/settings", style=PUNCHY, sha=seen["sha"], changes={"caption.size": {"value": 90}})
        self.assertEqual(answer["undo"], "Đổi: Cỡ chữ phụ đề")
        self.assertEqual(json.loads((self.root / OWN).read_text(encoding="utf-8"))["settings"]["caption"], {"size": 90})
        self.assertIn("đã đổi ở nơi khác", self.refused("/api/settings", style=PUNCHY, sha=seen["sha"], changes={"caption.size": {"value": 91}}))
        self.assertEqual(self.post("/api/undo"), {"data": "Đổi: Cỡ chữ phụ đề", "undo": None})
        self.assertIn("Không còn việc nào", self.refused("/api/undo"))

    def kinds(self, path):
        return {kind["id"]: kind["name"] for kind in self.get(path)["styles"]}

    def test_kinds_come_from_the_files(self):
        style = json.loads((self.root / OWN).read_text(encoding="utf-8")) | {"name": "Thử"}
        (self.root / OWN).with_name("thu.json").write_text(json.dumps(style), encoding="utf-8")
        for page in ("settings", "rules", "library", "taste"):
            with self.subTest(page):
                self.assertEqual(self.kinds(f"/api/{page}?style=thu")["thu"], "Thử")
        self.assertIn("explainer", self.kinds("/api/library?style=thu"))
        self.assertNotIn("explainer", self.kinds("/api/taste?style=thu"))

    def item(self, style, name="caption.size"):
        return next(item for group in self.get(f"/api/settings?style={style}")["groups"] for item in group["items"] if item["id"] == name)

    def test_lower_drops_the_own_number(self):
        ask = lambda: {"style": PUNCHY, "sha": self.get(f"/api/settings?style={PUNCHY}")["sha"]}
        self.post("/api/settings", **ask(), changes={"caption.size": {"value": 90}})
        self.assertEqual((self.item(PUNCHY)["value"], self.item(PUNCHY)["from"]["label"]), (90, "Riêng loại này"))
        self.assertEqual(self.item("shared")["from"]["kept"], ["Footage nhịp nhanh"])
        self.post("/api/settings/lower", **ask(), ids=["caption.size"])
        self.assertEqual((self.item(PUNCHY)["value"], self.item(PUNCHY)["from"]["label"]), (86, "Theo bản chung"))

    def test_lower_is_guarded(self):
        old = self.get(f"/api/settings?style={PUNCHY}")["sha"]
        self.post("/api/settings", style=PUNCHY, sha=old, changes={"caption.size": {"value": 90}})
        before, seen = (self.root / OWN).read_bytes(), self.get(f"/api/settings?style={PUNCHY}")["sha"]
        self.assertIn("đã đổi ở nơi khác", self.refused("/api/settings/lower", style=PUNCHY, sha=old, ids=["caption.size"]))
        self.assertIn("khong.co", self.refused("/api/settings/lower", style=PUNCHY, sha=seen, ids=["khong.co"]))
        self.assertIn("không giữ số riêng", self.refused("/api/settings/lower", style=PUNCHY, sha=seen, ids=["caption.top"]))
        shared = self.get("/api/settings?style=shared")["sha"]
        self.assertIn("không giữ số riêng", self.refused("/api/settings/lower", style="shared", sha=shared, ids=["caption.size"]))
        self.assertEqual(self.call("POST", "/api/settings/lower", {}, {"Cookie": ""}).status, 403)
        self.assertEqual((self.root / OWN).read_bytes(), before)

    def test_broken_kind_file_is_named(self):
        good = (self.root / OWN).read_text(encoding="utf-8")
        for bad in ("{", json.dumps(json.loads(good) | {"settings": {"caption": {"khong_co": 1}}}), json.dumps(json.loads(good) | {"lint_edit": []})):
            (self.root / OWN).write_text(bad, encoding="utf-8")
            for page in ("settings", "rules", "library"):
                with self.subTest(page, bad=bad[:9]):
                    for other in ("shared", "explainer", "footage-edit"):
                        self.assertIn(PUNCHY if "khong_co" not in bad else "Footage nhịp nhanh", (self.kinds(f"/api/{page}?style={other}") | {"": ""}).get(PUNCHY))
            answer = self.call("GET", f"/api/settings?style={PUNCHY}")
            self.assertEqual(answer.status, 400)
            self.assertIn(OWN, json.loads(answer.data)["error"])
        for bad in ("{", json.dumps(json.loads(good) | {"lint_edit": []})):
            (self.root / OWN).write_text(bad, encoding="utf-8")
            for page in ("rules", "library"):
                answer = self.call("GET", f"/api/{page}?style={PUNCHY}")
                self.assertEqual(answer.status, 400, page)
                self.assertIn(OWN, json.loads(answer.data)["error"])

    def test_rules(self):
        style = f"/api/rules?style={PUNCHY}"
        new = self.post("/api/text/add", title="Của tôi", body="Ưu tiên hình cận.")["data"]
        rule = next(item for item in self.get(style)["groups"][0]["items"] if item["id"] == new)
        self.post("/api/text", id=new, body="Ưu tiên hình toàn.", sha=rule["sha"])
        self.post("/api/text/off", id=new, off=True)
        rule = next(item for item in self.get(style)["groups"][0]["items"] if item["id"] == new)
        self.assertEqual((rule["body"], rule["off"]), ("Ưu tiên hình toàn.", True))
        self.assertIn("quyền riêng tư", self.refused("/api/text/off", id="brand/rules/privacy.md#", off=True))

    def test_numbers_in_rules_lead_to_their_setting(self):
        found = self.get(f"/api/rules?style={PUNCHY}")
        ids = {item["id"] for group in self.get(f"/api/settings?style={PUNCHY}")["groups"] for item in group["items"]}
        self.assertEqual((found["links"]["caption.top"], found["links"]["css.primary"], found["links"]["lint.zoom_max"]), ("caption.top", "css.primary", "lint.zoom_max"))
        self.assertLessEqual(set(found["links"].values()), ids)

    def test_skill_and_reset(self):
        skill = self.get("/api/skills")[0]
        self.post("/api/skill", id=skill["id"], body=skill["body"] + "\nThêm một dòng.\n", sha=skill["sha"])
        self.assertTrue(self.get("/api/skills")[0]["changed"])
        self.post("/api/reset", what="skill", id=skill["id"])
        self.assertFalse(self.get("/api/skills")[0]["changed"])
        self.post("/api/settings", style=PUNCHY, sha=self.get(f"/api/settings?style={PUNCHY}")["sha"], changes={"caption.size": {"value": 90}})
        self.post("/api/reset", what="setting", style=PUNCHY, id="caption.size")
        now, first = (json.loads((folder / OWN).read_text(encoding="utf-8")) for folder in (self.root, self.root / "template"))
        self.assertEqual(now, first)

    def test_library_add_and_hide(self):
        meta = {"use": "nhấn", "author": "tôi", "license": "tự làm", "source_url": ""}
        new = self.post("/api/library/add", kind="sfx", name="Bíp.wav", data=base64.b64encode(beep()).decode(), meta=meta)["data"]
        self.post("/api/library/hide", style=PUNCHY, kind="sfx", id=new, hidden=True)
        item = next(item for item in self.get(f"/api/library?style={PUNCHY}")["items"]["sfx"] if item["id"] == new)
        self.assertTrue(item["hidden"])
        self.assertEqual(self.call("GET", f"/file?path={item['file']}").status, 200)
        self.assertIn("không đọc được", self.refused("/api/library/add", kind="sfx", name="a", data="???", meta=meta))

    def test_export_goes_through_the_checks(self):
        self.assertIn("5 ô", self.refused("/api/export", id="a", sha="x", ticks=["watched"]))
        self.assertIn("mục Máy này", self.refused("/api/backup", id="a"))

    def test_open_folder_takes_a_video_only(self):
        with mock.patch.object(api.os, "startfile") as opened:
            self.post("/api/open-folder", id="a")
            opened.assert_called_once_with(self.root.resolve() / "episodes/a")
            for name in ("../..", "C:/Windows", "", "khong-co"):
                self.refused("/api/open-folder", id=name)
            opened.assert_called_once()

    def test_machine(self):
        own = self.root / "local/machine.json"
        own.parent.mkdir(exist_ok=True)
        own.write_text(json.dumps({"lanes": 3, "auto": {"lanes": 3}, "temp": "E:/tam"}), encoding="utf-8")
        self.post("/api/machine", user="  Người Làm ", backup_dir=str(self.root), level="Nhẹ")
        saved = json.loads(own.read_text(encoding="utf-8"))
        self.assertEqual({k: saved[k] for k in ("user", "backup_dir", "lanes", "whisper_model", "device", "temp", "auto")},
                         {"user": "Người Làm", "backup_dir": str(self.root), "lanes": 1, "whisper_model": "medium", "device": "cpu", "temp": "E:/tam", "auto": {"lanes": 3}})
        self.assertEqual(self.get("/api/machine")["level"], "Nhẹ")
        self.assertIn("Không thấy thư mục", self.refused("/api/machine", user="A", backup_dir="Z:/không/có", level="Nhẹ"))
        self.assertIn("mức máy", self.refused("/api/machine", user="A", backup_dir="", level="Siêu"))
        self.post("/api/undo")
        self.assertEqual(json.loads(own.read_text(encoding="utf-8"))["temp"], "E:/tam")

    def test_surprise_is_told_plainly(self):
        with mock.patch.object(api.videos, "list_videos", side_effect=RuntimeError("nổ")):
            answer = self.call("GET", "/api/videos")
        self.assertEqual(answer.status, 500)
        self.assertNotIn("RuntimeError", json.loads(answer.data)["error"])
        self.assertIn("nổ", (self.root / "local/desk.log").read_text(encoding="utf-8"))


class StartTest(Running):
    def launch(self, root=None, ports=None):
        opened = []
        made = main.launch(root or self.root, ports or [self.port], opened.append)
        if made:
            self.start(made)
        return made, opened

    def test_second_start_opens_the_page_again(self):
        self.server.open_page = seen = mock.Mock()
        made, opened = self.launch()
        self.assertEqual((made, opened), (None, []))
        seen.assert_called_once_with(f"http://127.0.0.1:{self.port}/?ma={self.server.token}")

    def test_port_taken_by_another_program(self):
        class Other(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"[1]")

            def log_message(self, *args):
                pass

        other = self.start(HTTPServer(("127.0.0.1", 0), Other))
        with contextlib.closing(socket.create_server(("127.0.0.1", 0))) as silent, contextlib.closing(socket.create_server(("127.0.0.1", 0))) as free:
            port = free.getsockname()[1]
            free.close()
            made, opened = self.launch(ports=[other.server_port, silent.getsockname()[1], port])
        self.assertEqual(made.server_port, port)
        self.assertEqual(opened, [f"http://127.0.0.1:{port}/?ma={made.token}"])

    def test_another_copy_gets_its_own_page(self):
        copy = self.root.with_name("Bản khác")
        fill(copy)
        with contextlib.closing(socket.create_server(("127.0.0.1", 0))) as free:
            port = free.getsockname()[1]
        made, _ = self.launch(copy, [self.port, port])
        self.assertEqual(made.server_port, port)

    def test_two_starts_at_once(self):
        with contextlib.closing(socket.create_server(("127.0.0.1", 0))) as free:
            ports = [free.getsockname()[1], self.port + 1 if self.port < 65000 else 8779]
        copy, made, opened = self.root.with_name("Bấm đôi"), [], []
        fill(copy)

        def start():
            if one := main.launch(copy, ports, opened.append):
                made.append(self.start(one))

        jobs = [threading.Thread(target=start) for _ in range(4)]
        for job in jobs:
            job.start()
        for job in jobs:
            job.join(30)
        self.assertEqual(len(made), 1)

    def test_no_port_left(self):
        with contextlib.closing(socket.create_server(("127.0.0.1", 0))) as silent:
            with self.assertRaisesRegex(store.StoreError, "Khởi động lại máy"):
                main.launch(self.root.with_name("Hết"), [silent.getsockname()[1]], print)


if __name__ == "__main__":
    unittest.main()
