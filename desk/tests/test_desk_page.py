"""The page in a real browser: what a person clicks, types and reads."""

import json
import re
import shutil
import time
import unittest
from unittest import mock

from playwright.sync_api import expect, sync_playwright

from test_desk_release import GRAY, encoded
from test_desk_server import Running, beep
from test_desk_settings import PUNCHY, ROOT

from desk.export.release import TICKS
from desk.rules import texts
from desk.web import api
from tools.render_scenes import CHROMIUM_ARGS

SECTIONS = ("videos", "settings", "rules", "skills", "library", "machine", "onboard")
REVIEW = {"draft": "output/draft-g4.mp4", "sha": "abc", "problems": [], "unsourced": [{"said": "Chào bạn.", "reason": "lời chào"}],
          "sentences": [{"said": "Sưng giảm dần sau 2 tuần.", "claim": "Sưng giảm trong 2 tuần đầu", "source_url": "https://example.org/bai", "source_locator": "tr. 4"}]}


class PageTest(Running):
    @classmethod
    def setUpClass(cls):
        cls.play = sync_playwright().start()
        cls.addClassCleanup(cls.play.stop)
        cls.browser = cls.play.chromium.launch(args=CHROMIUM_ARGS)
        cls.addClassCleanup(cls.browser.close)

    def open(self, section="", width=1280):
        context = self.browser.new_context(viewport={"width": width, "height": 800}, reduced_motion="reduce")
        self.addCleanup(context.close)
        page, self.asked, self.wrong = context.new_page(), [], []
        page.set_default_timeout(8000)
        page.on("request", lambda request: self.asked.append(request.url))
        page.on("console", lambda message: self.wrong.append(message.text) if message.type == "error" else None)
        page.on("pageerror", lambda error: self.wrong.append(str(error)))
        page.add_init_script(f"localStorage.style ??= '{PUNCHY}'")
        page.goto(self.server.address)
        self.go(page, section or "videos")
        return page

    def go(self, page, section):
        page.evaluate("place => { location.hash = place }", section)
        expect(page.locator("main")).to_have_attribute("data-shown", section)

    def saved(self, page, text="Đã lưu"):
        expect(page.locator("#note")).to_contain_text(text)

    def data(self, path="brand/settings.json"):
        return json.loads((self.root / path).read_text(encoding="utf-8"))

    def own(self):
        """What this kind of video keeps for itself."""
        return self.data(f"core/profiles/footage-edit/styles/{PUNCHY}.json")["settings"]

    def find(self, page, setting):
        page.get_by_role("searchbox").fill(setting)
        return page.locator(f'[data-id="{setting}"]')

    def test_dragged_number_stays_after_reload(self):
        page = self.open("settings")
        self.find(page, "caption.size").get_by_role("slider").press("ArrowRight")
        self.saved(page)
        self.assertEqual(self.own()["caption"]["size"], 88)
        page.reload()
        expect(self.find(page, "caption.size").get_by_role("textbox")).to_have_value("88")

    def test_comma_is_a_decimal_point(self):
        page = self.open("settings")
        row = self.find(page, "lint.text_overlay_min_gap_sec")
        row.get_by_role("textbox").fill("1,5")
        row.get_by_role("textbox").press("Enter")
        self.saved(page)
        expect(row.get_by_role("textbox")).to_have_value("1,5")
        self.assertEqual(self.data(f"core/profiles/footage-edit/styles/{PUNCHY}.json")["lint_edit"]["text_overlay_min_gap_sec"], 1.5)

    def test_word_instead_of_number_is_refused_and_put_back(self):
        page = self.open("settings")
        box = self.find(page, "caption.size").get_by_role("textbox")
        box.fill("to lên")
        box.press("Enter")
        self.saved(page, "số")
        expect(box).to_have_value("86")

    def test_back_to_template_then_undo(self):
        page = self.open("settings")
        row = self.find(page, "caption.size")
        expect(row.get_by_text("Đã sửa")).to_have_count(0)
        row.get_by_role("textbox").fill("90")
        row.get_by_role("textbox").press("Enter")
        expect(row.get_by_text("Đã sửa")).to_be_visible()
        row.get_by_role("button", name="Về lại bản mẫu").click()
        expect(row.get_by_role("textbox")).to_have_value("86")
        expect(row.get_by_text("Đã sửa")).to_have_count(0)
        page.get_by_role("button", name="Hoàn tác").click()
        expect(page.locator('[data-id="caption.size"]').get_by_role("textbox")).to_have_value("90")

    def test_changes_one_after_another_all_stay(self):
        page = self.open("settings")
        page.get_by_role("button", name="Phụ đề").click()
        for name in ("caption.size", "caption.top"):
            page.locator(f'[data-id="{name}"]').get_by_role("slider").press("ArrowRight")
        page.locator('[data-id="caption.shadow"]').get_by_role("switch").click()
        expect(page.locator('[data-id="caption.shadow"]').get_by_text("Đã sửa")).to_be_visible()
        now = self.own()["caption"]
        self.assertEqual((now["size"], now["shadow"]), (88, False))
        self.assertGreater(now["top"], 450)

    def test_a_number_can_follow_or_stand_alone(self):
        page = self.open("settings")
        kinds = page.get_by_role("group", name="Đang chỉnh")
        self.assertEqual(kinds.get_by_role("radio").evaluate_all("all => all.map(one => one.parentElement.textContent)"),
                         ["Bản chung", "Video giải thích", "Footage cơ bản", "Footage nhịp nhanh"])
        expect(kinds.get_by_role("radio", name="Footage nhịp nhanh")).to_be_checked()
        expect(page.locator("main")).to_contain_text("Đổi ở đây chỉ đổi cho “Footage nhịp nhanh”.")
        row = self.find(page, "caption.size")
        expect(row).to_contain_text("○ Theo bản chung")
        row.get_by_role("textbox").fill("90")
        row.get_by_role("textbox").press("Enter")
        expect(row).to_contain_text("● Riêng loại này")
        kinds.get_by_role("radio", name="Bản chung").check()
        expect(page.locator("main")).to_contain_text("Đổi ở đây là đổi cho mọi loại video chưa có số riêng.")
        expect(row).to_contain_text("Giữ số riêng: Footage nhịp nhanh")
        expect(row.get_by_role("textbox")).to_have_value("86")
        row.get_by_role("textbox").fill("80")
        row.get_by_role("textbox").press("Enter")
        self.saved(page)
        self.assertEqual(self.data()["caption"]["size"], 80)
        kinds.get_by_role("radio", name="Footage nhịp nhanh").check()
        row.get_by_role("button", name="Về bản chung").click()
        expect(row).to_contain_text("○ Theo bản chung")
        expect(row.get_by_role("textbox")).to_have_value("80")
        expect(row.get_by_role("button", name="Về bản chung")).to_have_count(0)
        self.assertEqual(self.wrong, [])

    def test_kinds_are_picked_with_the_keyboard(self):
        page = self.open("settings")
        page.get_by_role("radio", name="Footage nhịp nhanh").focus()
        page.keyboard.press("ArrowUp")
        expect(page.get_by_role("radio", name="Footage cơ bản")).to_be_focused()
        page.keyboard.press("ArrowUp")
        expect(page.get_by_role("radio", name="Video giải thích")).to_be_focused()
        expect(page.locator("main")).to_contain_text("chỉ đổi cho “Video giải thích”")

    def test_typed_number_goes_to_the_kind_it_was_typed_for(self):
        page = self.open("settings")
        self.find(page, "caption.size").get_by_role("textbox").fill("90")
        page.get_by_role("radio", name="Footage cơ bản").check()
        expect(page.locator("main")).to_contain_text("chỉ đổi cho “Footage cơ bản”")
        self.assertEqual(self.own()["caption"], {"size": 90})
        self.assertEqual(self.data("core/profiles/footage-edit/rules.json")["settings"], {})

    def test_unsaved_text_is_asked_about_before_another_kind(self):
        page, seen = self.open("rules"), []
        page.on("dialog", lambda dialog: (seen.append(dialog.type), dialog.dismiss()))
        page.locator(".add summary").click()
        page.evaluate("document.querySelector('.add textarea').setAttribute('data-dirty', '')")
        page.get_by_label("Loại video").select_option("footage-edit")
        expect(page.get_by_label("Loại video")).to_have_value(PUNCHY)
        self.assertEqual(seen, ["confirm"])

    def test_broken_kind_leaves_a_way_out(self):
        path = self.root / f"core/profiles/footage-edit/styles/{PUNCHY}.json"
        path.write_text("{", encoding="utf-8")
        page = self.open("settings")
        expect(page.locator("main")).to_contain_text(f"{PUNCHY}.json")
        page.get_by_role("radio", name="Footage cơ bản").check()
        expect(self.find(page, "caption.size")).to_contain_text("○ Theo bản chung")

    def test_changed_elsewhere_shows_the_new_value(self):
        page = self.open("settings")
        row = self.find(page, "caption.size")
        seen = self.get(f"/api/settings?style={PUNCHY}")["sha"]
        self.post("/api/settings", style=PUNCHY, sha=seen, changes={"caption.size": {"value": 100}})
        row.get_by_role("textbox").fill("90")
        row.get_by_role("textbox").press("Enter")
        self.saved(page, "đã đổi ở nơi khác")
        expect(row.get_by_role("textbox")).to_have_value("100")

    def test_every_kind_of_control_saves(self):
        page = self.open("settings")
        self.find(page, "caption.font").get_by_role("combobox").select_option(label="Barlow Bold")
        self.saved(page)
        self.assertEqual(self.data()["caption"]["font"], "barlow")
        row = self.find(page, "words.fillers")
        row.get_by_role("textbox").fill("á, ờ")
        row.get_by_role("textbox").blur()
        expect(row.get_by_text("Đã sửa")).to_be_visible()
        self.assertEqual(self.data()["words"]["fillers"], ["á", "ờ"])
        row = self.find(page, "words.spoken_forms")
        row.get_by_role("textbox").fill("hông = không\nbiu = bao nhiêu")
        row.get_by_role("textbox").blur()
        expect(row.get_by_text("Đã sửa")).to_be_visible()
        self.assertEqual(self.data()["words"]["spoken_forms"], {"hông": "không", "biu": "bao nhiêu"})
        row = self.find(page, "effects.speedlines_sec")
        row.get_by_role("textbox").first.fill("2,5")
        row.get_by_role("textbox").first.press("Enter")
        expect(row.get_by_text("Đã sửa")).to_be_visible()
        self.assertEqual(self.own()["effects"]["speedlines_sec"], [2.5, 5])
        row = self.find(page, "level.WORD_BOUNDARY")
        row.get_by_role("combobox").select_option(label="Nhắc")
        expect(row.get_by_text("Đã sửa")).to_be_visible()

    def test_rule_name_is_only_text(self):
        name = "<img src=x onerror=alert(1)>"
        found = self.get(f"/api/rules?style={PUNCHY}")
        found["groups"][0]["items"][0].update(title=name, body=f"Ghi {name}")
        with mock.patch.dict(api.GET, {"rules": lambda root, ask: found}):
            page = self.open("rules")
            expect(page.get_by_role("heading", name=name)).to_have_count(1)
            self.assertEqual(page.locator("main img").count(), 0)

    def test_number_in_a_rule_leads_to_its_setting(self):
        self.post("/api/text/add", title="Chữ", body="Phụ đề ở {caption.top}px.")
        page = self.open("rules")
        page.get_by_role("link", name="450", exact=True).first.click()
        expect(page.locator('[data-id="caption.top"]').get_by_role("textbox")).to_be_focused()

    def test_rule_added_edited_and_switched_off(self):
        page = self.open("rules")
        expect(page.get_by_text("Thông tin y khoa phải có nguồn")).to_be_visible()
        page.get_by_text("Thêm quy tắc").first.click()
        page.get_by_label("Tên quy tắc").fill("Ưu tiên cận")
        page.get_by_label("Lời dặn").fill("Ưu tiên hình cận.")
        page.get_by_role("button", name="Thêm", exact=True).click()
        self.saved(page)
        rule = page.locator('[data-id$="#Ưu tiên cận"]')
        rule.get_by_role("button", name="Sửa").click()
        rule.get_by_role("textbox").fill("Ưu tiên hình toàn.")
        rule.get_by_role("button", name="Lưu").click()
        expect(rule.get_by_text("Ưu tiên hình toàn.")).to_be_visible()
        rule.get_by_role("switch").click()
        self.saved(page)
        expect(rule.get_by_role("switch")).not_to_be_checked()
        self.assertNotIn("hình toàn", (self.root / "brand/rules/rieng.md").read_text(encoding="utf-8") if (self.root / "brand/rules/rieng.md").is_file() else "")

    def test_text_being_edited_is_kept_when_saving_fails(self):
        page = self.open("skills")
        page.locator("summary").first.click()
        box = page.locator("details[open]").get_by_role("textbox")
        box.fill("x" * 12001)
        page.locator("details[open]").get_by_role("button", name="Lưu").click()
        expect(page.locator("#note")).to_have_class(re.compile("bad"))
        self.assertEqual(len(box.input_value()), 12001)

    def test_export_waits_for_five_ticks(self):
        done = mock.Mock(return_value={"at": "2026-12-31T10:00:00+0700", "who": "An", "file": "output/final.mp4"})
        with mock.patch.object(api.videos, "review", return_value=REVIEW), mock.patch.object(api.release, "export", done):
            page = self.open("videos/a")
            self.assertTrue(page.get_by_text("Sưng giảm dần sau 2 tuần.").is_visible())
            self.assertEqual(page.get_by_role("link", name="tr. 4").get_attribute("rel"), "noopener noreferrer")
            button, boxes = page.get_by_role("button", name="Xuất bản cuối"), page.get_by_role("checkbox")
            expect(boxes).to_have_count(5)
            for n in range(5):
                expect(button).to_have_attribute("aria-disabled", "true")
                button.click(force=True)
                boxes.nth(n).check()
            done.assert_not_called()
            expect(button).not_to_have_attribute("aria-disabled", "true")
            button.click()
            self.saved(page, "Đã xuất")
            expect(boxes.first).not_to_be_checked()
        self.assertEqual((done.call_args[0][1], done.call_args[0][2], set(done.call_args[0][3])), ("a", "abc", set(TICKS)))

    def test_export_says_what_is_missing(self):
        with mock.patch.object(api.videos, "review", return_value={**REVIEW, "problems": ["Câu “Abc” chưa có nguồn."]}):
            page = self.open("videos/a")
            for n in range(5):
                page.get_by_role("checkbox").nth(n).check()
            expect(page.get_by_role("button", name="Xuất bản cuối")).to_have_attribute("aria-disabled", "true")
            expect(page.get_by_text("Câu “Abc” chưa có nguồn.")).to_be_visible()

    def test_draft_plays_and_seeks(self):
        (self.root / "episodes/a/output/draft-g4.mp4").write_bytes(encoded(3, GRAY, True))
        with mock.patch.object(api.videos, "review", return_value=REVIEW), mock.patch("desk.web.server.PIECE", 2000):
            page = self.open("videos/a")
            at = page.locator("video").evaluate("""async video => {
                await new Promise(done => video.readyState ? done() : video.onloadedmetadata = done)
                video.currentTime = 2.5
                await new Promise(done => video.onseeked = done)
                return [video.duration, video.currentTime, video.videoWidth]
            }""")
        self.assertAlmostEqual(at[0], 3, delta=0.2)
        self.assertEqual(at[1:], [2.5, 1080])

    def test_library_add_then_hide(self):
        page = self.open("library")
        page.get_by_text("Thêm vào thư viện").click()
        page.get_by_label("Chọn file").set_input_files({"name": "Bíp.wav", "mimeType": "audio/wav", "buffer": beep()})
        page.get_by_label("Dùng khi nào").fill("nhấn")
        page.get_by_label("Tôi tự làm").check()
        page.get_by_label("Ai làm").fill("An")
        page.get_by_role("button", name="Thêm", exact=True).click()
        self.saved(page)
        card = page.locator("[data-id]").filter(has=page.get_by_role("heading", name="Bíp"))
        expect(card.locator("audio")).to_have_count(1)
        card.get_by_role("button", name="Ẩn").click()
        expect(card.get_by_role("button", name="Hiện")).to_be_visible()

    def with_rules(self):
        for name in ("brand/rules/effects.md", texts.MOTION):
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / name, self.root / name)

    def test_effect_and_its_rule_lead_to_each_other(self):
        self.with_rules()
        page = self.open("library")
        page.get_by_role("button", name="Hiệu ứng trên footage").click()
        page.locator('[data-id="shake"]').get_by_role("link", name="Xem quy tắc").click()
        expect(page.locator("main")).to_have_attribute("data-shown", "rules/shake")
        line = page.locator("[data-goal]")
        expect(line).to_contain_text("Rung tắt dần")
        expect(line).to_be_in_viewport()
        line.get_by_role("link", name="shake", exact=True).click()
        expect(page.locator("main")).to_have_attribute("data-shown", "library/shake")
        expect(page.locator("[data-goal]")).to_have_attribute("data-id", "shake")
        self.go(page, "rules/stone")
        expect(page.locator("[data-goal]")).to_contain_text("cứng, nặng")
        self.assertEqual(self.wrong, [])

    def test_a_link_leads_once(self):
        """Hiding one effect after another keeps the group the person moved to."""
        self.with_rules()
        page = self.open("library/shake")
        page.get_by_role("button", name="Hiệu ứng chữ nhấn").click()
        page.locator('[data-id="drop"]').get_by_role("button", name="Ẩn").click()
        expect(page.locator('[data-id="drop"]').get_by_role("button", name="Hiện")).to_be_visible()
        expect(page.locator('[data-id="whip"]')).to_have_count(0)

    def test_kinds_of_video_are_explained(self):
        page = self.open("library")
        about = page.locator(".pick small")
        first = about.inner_text()
        page.get_by_label("Loại video").select_option("footage-edit")
        expect(about).not_to_have_text(first)
        page.get_by_role("button", name="Hiệu ứng chỗ cắt").click()
        expect(page.locator('[data-id="whip"]')).to_contain_text("Luôn có")
        expect(page.locator('[data-id="whip"]').get_by_role("button")).to_have_count(0)
        page.get_by_label("Loại video").select_option("explainer")
        expect(page.locator("main")).to_contain_text("Hiệu ứng của video giải thích bật tắt ở Cấu hình")

    def test_explainer_effects_turn_off_together(self):
        page = self.open("settings")
        expect(page.locator(".list")).not_to_contain_text("null")
        page.get_by_role("radio", name="Video giải thích").check()
        page.get_by_role("button", name="Hiệu ứng", exact=True).click()
        expect(page.locator(".list")).to_contain_text("Máy chưa tự chặn hiệu ứng đã tắt.")
        page.locator('[data-id="effects.accent"]').get_by_label("Chữ nhô lên").uncheck()
        self.saved(page)
        expect(page.locator('[data-id="effects.enter"]').get_by_label("Nảy vào")).not_to_be_checked()
        self.assertNotIn("pop", self.data("core/profiles/explainer/rules.json")["effects"])

    def test_machine(self):
        page = self.open("machine")
        page.get_by_label("Tên của bạn").fill("Trần An")
        page.get_by_role("button", name="Lưu").click()
        self.saved(page)
        self.assertEqual(self.data("local/machine.json")["user"], "Trần An")

    def test_saved_stays_on_screen_when_the_page_is_slow(self):
        page, measure = self.open("machine"), api.machine.measure
        with mock.patch.object(api.machine, "measure", side_effect=lambda: time.sleep(1) or measure()):
            page.get_by_role("button", name="Lưu").click()
            self.saved(page)
            page.wait_for_timeout(1500)
            self.saved(page)

    def test_nothing_leaves_this_computer(self):
        page = self.open()
        with mock.patch.object(api.videos, "review", return_value=REVIEW):
            for section in (*SECTIONS, "videos/a"):
                self.go(page, section)
        self.assertGreater(len(self.asked), 10)
        self.assertEqual([url for url in self.asked if not url.startswith((f"http://127.0.0.1:{self.port}/", "blob:"))], [])
        self.assertEqual(self.wrong, [])

    def test_keyboard_only(self):
        page = self.open()

        def tab_to(name):
            for _ in range(80):
                page.keyboard.press("Tab")
                if page.evaluate("document.activeElement.ariaLabel || document.activeElement.textContent").strip() == name:
                    return
            self.fail(f"Không tới được {name} bằng phím Tab")
        tab_to("Cấu hình")
        page.keyboard.press("Enter")
        expect(page.locator("main")).to_have_attribute("data-shown", "settings")
        tab_to("Phụ đề")
        page.keyboard.press("Enter")
        tab_to("Cỡ chữ phụ đề, thanh kéo")
        page.keyboard.press("ArrowRight")
        self.saved(page)
        expect(page.locator('[data-id="caption.size"]').get_by_role("slider")).to_be_focused()

    def test_nothing_sticks_out_sideways(self):
        with mock.patch.object(api.videos, "review", return_value=REVIEW):
            for width in (390, 1280):
                page = self.open(width=width)
                for section in (*SECTIONS, "videos/a"):
                    self.go(page, section)
                    for summary in page.locator("summary").all()[:12]:
                        summary.click()
                    wide = page.evaluate("document.documentElement.scrollWidth - innerWidth")
                    self.assertLessEqual(wide, 0, f"{section} {width}")

    def first_visit(self):
        context = self.browser.new_context(viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
        self.addCleanup(context.close)
        page = context.new_page()
        page.set_default_timeout(8000)
        page.goto(self.server.address)
        return page

    def test_first_visit_asks_the_eight_questions_and_saves_only_the_answers(self):
        page = self.first_visit()
        expect(page.locator("main")).to_have_attribute("data-shown", "onboard")
        expect(page.get_by_role("group")).to_have_count(8)
        page.get_by_label("Loại video").select_option(PUNCHY)
        page.get_by_role("radio", name="Nhẹ").check()
        self.assertEqual(page.get_by_label("Loại video").locator("option").all_inner_texts(), ["Footage cơ bản", "Footage nhịp nhanh"])
        self.assertFalse((self.root / "local/taste-asked").exists())
        page.get_by_role("button", name="Lưu lựa chọn").click()
        self.saved(page)
        expect(page.locator("main")).to_have_attribute("data-shown", "videos")
        self.assertEqual(self.data(f"core/profiles/footage-edit/styles/{PUNCHY}.json")["lint_edit"]["zoom_max"], 1.2)
        page.goto(self.server.address)
        expect(page.locator("main")).to_have_attribute("data-shown", "videos")
        self.go(page, "settings")
        page.get_by_role("link", name="8 câu hỏi").click()
        expect(page.locator("main")).to_have_attribute("data-shown", "onboard")

    def test_first_visit_can_be_skipped(self):
        page = self.first_visit()
        page.get_by_role("button", name="Bỏ qua").click()
        expect(page.locator("main")).to_have_attribute("data-shown", "videos")
        self.assertFalse((self.root / "local/history").exists())
        page.goto(self.server.address)
        expect(page.locator("main")).to_have_attribute("data-shown", "videos")

    def test_server_gone_says_so(self):
        page = self.open("settings")
        with mock.patch("desk.web.server.Handler.do_POST", side_effect=ConnectionResetError):
            self.find(page, "caption.size").get_by_role("slider").press("ArrowRight")
            self.saved(page, "Mở lại")


if __name__ == "__main__":
    unittest.main()
