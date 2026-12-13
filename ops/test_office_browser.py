"""Optional local demo smoke test. Use GCE_BROWSER_CHANNEL=chrome for an installed Chrome.

Run python ops/test_office_browser.py from the engine checkout. No live agents or project required.
"""
import os
import json
import sys
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tests.office_fixture import OfficeServer, TOKEN, make_project, server


class OfficeBrowser(unittest.TestCase):
    def test_project_modes(self):
        from playwright.sync_api import sync_playwright
        from template.office import release_review

        with make_project() as tmp, sync_playwright() as pw:
            root = Path(tmp)
            (root / "builds").mkdir()
            for name in ("first.exe", "second.exe"):
                (root / "builds" / name).write_bytes(b"fixture only")
                build = release_review.record(root, name)
                release_review.playtest(root, build["id"], "pass", "menu", "Played locally", "T-1", 1)
            folder = root / "project/runs/T-1/a2"
            (folder / "qa.json").write_text(json.dumps({"verdict":"pass","criteria":[
                {"criterion":"it works","result":"pass","evidence":"Reproduced on the menu"}]}))
            (folder / "checks_qa.json").write_text(json.dumps({"passed":True,"scenario":"default"}))
            browser = pw.chromium.launch(channel=os.getenv("GCE_BROWSER_CHANNEL"))
            try:
                for manage in (False, True):
                    srv = OfficeServer(tmp, manage=manage)
                    page = browser.new_page()
                    page.set_default_timeout(8000)
                    try:
                        page.goto(srv.url("/?token=" + TOKEN if manage else "/"))
                        page.locator("#world").wait_for()
                        page.locator("#totalBlocked").filter(has_text="1").wait_for()
                        self.assertNotIn(TOKEN, page.url)
                        self.assertEqual(page.is_visible("#controlbar"), manage)
                        self.assertEqual(page.is_visible("#viewSettings"), manage)
                        page.click("#totalBlocked")
                        page.locator(".bcard").filter(has_text="Blocked one").click()
                        page.locator("#dTitle").filter(has_text="Blocked one").wait_for()
                        self.assertEqual(page.is_visible("#dPrio"), manage)
                        page.click("#drawerX")
                        page.click("#btnTimeline")
                        page.select_option("#timeTask", "T-1")
                        page.click("#pinShot")
                        page.locator("#refImg").wait_for()
                        ref = page.get_attribute("#refImg", "src")
                        self.assertNotEqual(ref, page.get_attribute("#timeImg", "src"))
                        page.click("#timeNext")
                        self.assertEqual(ref, page.get_attribute("#refImg", "src"))
                        self.assertEqual(ref, page.get_attribute("#timeImg", "src"))
                        page.click("#refCap")
                        page.locator("#dId").filter(has_text="T-1").wait_for()
                        page.click("#drawerX")
                        page.click("#btnTimeline")
                        page.click("#timePlay")
                        page.keyboard.press("Escape")
                        self.assertFalse(page.is_visible("#timeModal"))
                        self.assertIn("Play", page.text_content("#timePlay"))
                        page.click("#viewRelease")
                        page.locator("#releaseChecks button").first.wait_for()
                        page.select_option("#compareBuild", index=1)
                        self.assertEqual(page.locator("#buildPair article").count(), 2)
                        page.locator("#releaseChecks button").filter(has_text="T-1").first.click()
                        page.click("[data-tab=accept]")
                        page.locator("#dAccept li > .pass").wait_for()
                        self.assertEqual(page.locator("#dAccept li p .pass").count(), 2)
                        self.assertIn("Reproduced", page.inner_text("#dAccept"))
                        self.assertIn("Played locally", page.inner_text("#dAccept"))
                    finally:
                        page.close()
                        srv.close()
            finally:
                browser.close()

    def test_responsive_demo(self):
        from playwright.sync_api import sync_playwright

        server.DEMO = True
        with server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler) as http, sync_playwright() as pw:
            thread = threading.Thread(target=http.serve_forever, daemon=True)
            thread.start()
            try:
                browser = pw.chromium.launch(channel=os.getenv("GCE_BROWSER_CHANNEL"))
                try:
                    for width in (390, 768, 1440):
                        with self.subTest(width=width):
                            page = browser.new_page(viewport={"width": width, "height": 844})
                            try:
                                self.check_page(page, http.server_port, width)
                            finally:
                                page.close()
                finally:
                    browser.close()
            finally:
                http.shutdown()
                thread.join(timeout=5)

    def check_page(self, page, port, width):
        errors = []
        page.on("pageerror", lambda error: errors.append(error))
        page.set_default_timeout(8000)
        page.goto(f"http://127.0.0.1:{port}/?scene=working&task=T-044")
        page.locator("#dTitle").filter(has_text="Polish the coffee-break conversations").wait_for()
        page.click("#watchTask")
        page.click("#drawerX")
        page.click("#viewOffice")
        page.locator("#world").wait_for()
        self.assertEqual(page.input_value("#environment"), "robots")
        page.locator("#inspectPortrait").wait_for()
        self.assertEqual(page.locator("#team .botPortrait").count(), 7)
        # The QA lead sits at the second desk in this seven-agent fixture.
        box = page.locator("#world").bounding_box()
        page.locator("#world").click(position={"x": box["width"] * (318-60)/780,
                                              "y": box["height"] * (164-42)/390})
        self.assertEqual(page.input_value("#inspectAgent"), "qa_lead")
        page.select_option("#inspectAgent", "coder_1")
        for mode in ("cartoon", "food", "siege", "classic", "grove", "reef", "moon", "robots"):
            page.select_option("#environment", mode)
            page.locator("#overlay" if mode == "classic" else "#world").wait_for()
            self.assertEqual(page.input_value("#environment"), mode)
            self.assertEqual(page.is_visible("#inspectPortrait"), mode not in ("cartoon", "food"))
            if mode in ("classic", "siege"):
                self.assertEqual(page.locator("#team .pixelPortrait").count(), 7)
            if mode in ("grove", "reef", "moon"):
                self.assertEqual(page.locator("#team .botPortrait").count(), 7)
                self.assertEqual(page.input_value("#inspectAgent"), "coder_1")
            if mode == "classic":
                x, y = page.evaluate("""() => {
                    const qa = chars.get('qa_lead'), rect = cvs.getBoundingClientRect();
                    return [rect.left + qa.x * rect.width / W, rect.top + (qa.y-14) * rect.height / H];
                }""")
                page.mouse.click(x, y)
                self.assertEqual(page.input_value("#inspectAgent"), "qa_lead")
                page.select_option("#inspectAgent", "coder_1")
            self.assertTrue(page.is_visible("#btnPlan"))
        page.click("#inspectTask")
        page.locator("#dTitle").filter(has_text="Make the little workers come alive").wait_for()
        page.click("#drawerX")
        page.click("#totalBlocked")
        page.locator(".filtered .bcard").first.wait_for()
        self.assertEqual(page.locator(".bcard").count(), int(page.inner_text("#totalBlocked")))
        if width == 390:
            page.click("#expandFilters")
        page.select_option("#boardStatus", "")
        page.locator(".boardcols:not(.filtered) .bcard").first.wait_for()
        self.assertEqual(page.locator("#boardProgress button").count(), 3)
        page.click("#boardProgress [data-ms=M2]")
        page.fill("#boardSearch", "T-044 coffee")
        self.assertEqual(page.locator(".bcard").count(), 1)
        page.click("#saveBoard")
        page.fill("#viewName", "Coffee")
        page.click("#nameView button:first-of-type")
        page.click("#resetBoard")
        page.click("#boardFocus [data-focus=waiting]")
        self.assertGreater(page.locator(".bcard .needs").count(), 0)
        self.assertEqual(page.locator(".bcard").count(), page.locator(".bcard .needs").count())
        with page.expect_download() as event:
            page.click("#downloadReport")
        report = event.value.path().read_text(encoding="utf-8")
        self.assertIn("## Milestones", report)
        self.assertIn("T-044", report)
        page.click("#resetBoard")
        page.click("#viewOffice")
        page.click("#appearance")
        page.select_option("#environment", "food")
        page.reload()
        page.locator("#world").wait_for()
        self.assertEqual(page.input_value("#environment"), "food")
        self.assertEqual(page.locator("html").get_attribute("data-theme"), "light")
        page.locator("#drawerX").click()
        for view, content in (("Office", "#world"), ("Board", ".bcard"),
                              ("Settings", "#settingsTeam .setcard"), ("Notes", "#notesView"),
                              ("Stats", "table.grid"), ("Release", "#releaseChecks article"), ("Graph", ".gnode")):
            page.click("#view" + view)
            page.locator(content).first.wait_for()
            if view == "Board":
                page.click("#boardFocus [data-focus=watch]")
                self.assertEqual(page.locator(".bcard").count(), 1)
                self.assertIn("T-044", page.inner_text(".bcard"))
                page.select_option("#boardViews", "Coffee")
                self.assertEqual(page.locator(".bcard").count(), 1)
                self.assertEqual(page.input_value("#boardFilter"), "M2")
                page.click("#deleteBoard")
                page.click("#resetBoard")
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"), view)
        page.click("#gzFit")
        graph = page.locator("#graphWrap")
        self.assertTrue(graph.evaluate("e => e.scrollWidth <= e.clientWidth + 1"))
        if width == 390:
            node = page.locator(".gnode").first
            node.click()
            self.assertTrue(graph.evaluate("e => e.scrollWidth > e.clientWidth"))
            node.click()
            page.locator("#drawer").wait_for()
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
