import contextlib
import io
import json
import unittest
from pathlib import Path

import gce
from template.office.board_report import markdown, summarize
from tests.office_fixture import make_project


def task(number, status="ready", deps=(), **kwargs):
    return dict(id=f"T-{number}", status=status, depends_on=[f"T-{d}" for d in deps], **kwargs)


class BoardReportTests(unittest.TestCase):
    def test_progress_and_priority(self):
        tasks = [task(1, "done"), task(2, "dropped"), task(3, deps=[1, 2]),
                 task(4, "blocked", [3, 3]), task(5, priority=1),
                 task(6, "in_progress", milestone="M10"), task(7, milestone="M2")]
        report = summarize(tasks)
        self.assertEqual(report["ready"], ["T-5", "T-3", "T-7"])
        self.assertEqual(report["total"], 6)
        self.assertEqual(report["done"], 1)
        self.assertEqual(report["active"], ["T-6"])
        self.assertEqual(report["followers"], {"T-3": ["T-4"]})
        self.assertEqual([m["id"] for m in report["milestones"]], ["M2", "M10", ""])

    def test_missing_and_cycle(self):
        report = summarize([task(1, deps=[2, 9]), task(2, deps=[1]), task(3, "done", [8])])
        self.assertEqual(report["missing"], {"T-1": ["T-9"]})
        self.assertEqual(set(report["cycle"]), {"T-1", "T-2"})
        self.assertFalse(report["ready"])
        self.assertEqual(report["cycle"][0], report["cycle"][-1])
        self.assertFalse(summarize([])["milestones"])
        with self.assertRaises(ValueError):
            summarize([task(1), task(1)])

    def test_export_omits_private_fields(self):
        tasks = [task(1, title="Fix <b>\n# test", description="private")]
        text = markdown("Demo", tasks, summarize(tasks))
        self.assertNotIn("private", text)
        self.assertNotIn("<b>", text)
        self.assertNotIn("\n# test", text)

    def test_cli_read_only(self):
        with make_project() as tmp:
            path = Path(tmp) / "project" / "board.json"
            original = path.read_bytes()
            args = ["report", "--project", tmp]
            for fmt in ["markdown", "json"]:
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(gce.main(args + ["--format", fmt]), 0)
                if fmt == "json":
                    self.assertEqual(json.loads(out.getvalue())["blocked"], 1)
                else:
                    self.assertIn("Blocked one", out.getvalue())
            self.assertEqual(path.read_bytes(), original)
            path.write_text("{", encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(gce.main(args), 2)

