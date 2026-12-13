"""Themes 1: run Node theme tests and check the themed office serving."""
import http.client
import shutil
import socket
import subprocess
import sys
import time
import unittest
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEMES = sorted((ROOT / "tests" / "themes").glob("*.test.js"))
SERVER = ROOT / "template" / "office" / "server.py"
INDEX = ROOT / "template" / "office" / "index.html"


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class ThemesNodeTest(unittest.TestCase):
    def test_node_themes(self):
        node = shutil.which("node")
        if node is None:
            self.skipTest("node not on PATH")
        if not THEMES:
            self.fail("no tests/themes/*.test.js found")
        r = subprocess.run([node, "--test"] + [str(p) for p in THEMES],
                           cwd=str(ROOT), capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, f"node tests failed:\n{r.stdout}\n{r.stderr}")


class ThemesServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = free_port()
        cls.proc = subprocess.Popen(
            [sys.executable, str(SERVER), "--demo", "--no-browser", "--port", str(cls.port)],
            cwd=str(ROOT / "template" / "office"),
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        deadline = time.time() + 15
        last = None
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{cls.port}/api/state", timeout=2) as r:
                    if r.status == 200:
                        break
            except Exception as e:  # noqa: BLE001
                last = e
            time.sleep(0.2)
        else:
            out = cls.stop_server()
            raise AssertionError(f"demo server did not start: {last} {out}")

    @classmethod
    def stop_server(cls):
        cls.proc.terminate()
        try:
            return cls.proc.communicate(timeout=5)[0]
        except subprocess.TimeoutExpired:
            cls.proc.kill()
            return cls.proc.communicate(timeout=5)[0]

    @classmethod
    def tearDownClass(cls):
        cls.stop_server()

    def get(self, path):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}", timeout=5) as r:
            return r.status, r.headers.get("Content-Type", ""), r.read()

    def test_themes_index(self):
        status, ctype, body = self.get("/themes/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", ctype)
        self.assertIn(b"world-canvas", body)

    def test_themes_js_content_type(self):
        status, ctype, _ = self.get("/themes/app.js")
        self.assertEqual(status, 200)
        self.assertIn("text/javascript", ctype)

    def test_themes_redirect(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request("GET", "/themes")
        resp = conn.getresponse()
        body = resp.read()
        conn.close()
        self.assertEqual(resp.status, 301)
        self.assertEqual(resp.getheader("Location"), "/themes/")

    def test_themes_guards(self):
        for path in ("/themes/../server.py", "/themes/package.json"):
            with self.assertRaises(urllib.error.HTTPError) as cm:
                self.get(path)
            with cm.exception as response:
                self.assertEqual(response.code, 404)

    def test_api_still_ok(self):
        status, _, _ = self.get("/api/state")
        self.assertEqual(status, 200)

    def test_office_links_themes(self):
        status, _, body = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn(b"/themes/", body)
        self.assertIn(b"/themes/", INDEX.read_bytes())


if __name__ == "__main__":
    unittest.main()
