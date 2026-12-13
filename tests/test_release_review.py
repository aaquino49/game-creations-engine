import contextlib
import io
import json
from pathlib import Path
from unittest import TestCase, mock

import gce
from tests.office_fixture import make_project, PNG_BYTES
from template.office import release_review as review


class ReviewTests(TestCase):
    def setUp(self):
        tmp = make_project()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.project = self.root / "project"
        self.task = {"id":"T-1", "status":"done", "attempts":2, "type":"code",
                     "acceptance":["Start game"], "scenario":"menu"}
        (self.project / "board.json").write_text(json.dumps({"tasks":[self.task]}))
        self.run_dir = self.project / "runs/T-1/a2"
        self.qa = {"verdict":"pass", "criteria":[{"criterion":"Start game","result":"pass",
                                                    "evidence":"Press Enter and observe level 1"}]}
        self.save_qa()
        image = self.run_dir / "screenshot_qa.png"
        image.write_bytes(PNG_BYTES)
        (self.run_dir / "checks_qa.json").write_text(json.dumps({
            "scenario":"menu","passed":True,"screenshot":image.resolve().as_posix(),
            "screenshot_sha256":review.digest(image)}))
        self.exe = self.root / "builds/Game.exe"
        self.exe.parent.mkdir()
        self.exe.write_bytes(b"simulated")
        self.exe.with_suffix(".pck").write_bytes(b"art")
        self.revision = mock.patch.object(review,"revision",return_value=("abc","tree"))
        self.git = self.revision.start()
        self.addCleanup(self.revision.stop)
        self.build = review.record(self.root, "Game.exe")

    def save_qa(self):
        (self.run_dir / "qa.json").write_text(json.dumps(self.qa))

    def check(self):
        return review.checklist(self.root)["ready"]

    def test_evidence_is_exact_and_current(self):
        proof = review.evidence(self.root, self.task)
        self.assertEqual(proof["criteria"][0]["result"], "pass")
        self.assertEqual(proof["shot"], "project/runs/T-1/a2/screenshot_qa.png")
        for override in [{"attempts":3},{"scenario":"new"},{"acceptance":["Other"]}]:
            data = review.evidence(self.root,{**self.task, **override})
            self.assertEqual(data["criteria"][0]["result"], "untested")
        self.qa["criteria"] *= 2
        self.save_qa()
        self.assertEqual(review.evidence(self.root, self.task)["criteria"][0]["result"], "untested")

    def test_checklist_fails_closed(self):
        self.assertFalse(self.check())
        def test(scenario, result):
            review.playtest(self.root,self.build["id"],result,scenario,"local test")
        test("menu","pass")
        self.assertTrue(self.check())
        image = self.run_dir / "screenshot_qa.png"
        image.write_bytes(b"changed")
        self.assertFalse(self.check())
        image.write_bytes(PNG_BYTES)
        test("level","fail")
        test("menu","pass")
        self.assertFalse(self.check())
        test("level","pass")
        self.assertTrue(self.check())
        self.git.return_value = ("another", "changed")
        self.assertFalse(self.check())
        self.git.return_value = ("another", "tree")
        self.assertTrue(self.check())
        decisions = self.project / "decisions_open.json"
        decisions.write_text('{"items":{"D-1":{"status":"open"}}}')
        self.assertFalse(self.check())
        decisions.write_text('{"items":{}}')
        self.assertTrue(self.check())
        self.exe.with_suffix(".pck").write_bytes(b"new art")
        self.assertFalse(self.check())

    def test_criterion_tests_are_scoped_to_attempt_and_build(self):
        bid = self.build["id"]
        review.playtest(self.root,bid,"fail","menu","no response","T-1",1)
        review.playtest(self.root,bid,"pass","menu","menu shown")
        self.assertFalse(self.check())
        self.assertEqual(review.linked_tests(self.root,self.task)[0]["criterion"],"Start game")
        review.playtest(self.root,bid,"pass","menu","game starts","T-1",1)
        self.assertTrue(self.check())
        self.assertFalse(review.linked_tests(self.root,{**self.task,"attempts":3}))
        with self.assertRaises(ValueError):
            review.playtest(self.root,bid,"pass","menu","game starts","T-1",0)

    def test_launch_validates_before_process(self):
        bid = self.build["id"]
        args = ["play","--project",str(self.root),"--build",bid]
        with mock.patch("gce.subprocess.run") as launch, contextlib.redirect_stderr(io.StringIO()):
            launch.return_value.returncode = 0
            self.assertEqual(gce.main(args),0)
            launch.assert_called_once_with([str(self.exe)],cwd=self.exe.parent)
            self.exe.write_bytes(b"different")
            self.assertEqual(gce.main(args),2)
            self.assertEqual(launch.call_count,1)
        for name in ("../Game.exe","game.cmd","C:/Game.exe","..\\Game.exe"):
            with self.assertRaises(ValueError):
                review.record(self.root, name)

    def test_cli_and_separate_build_tests(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            project = ["--project",str(self.root)]
            self.assertEqual(gce.main(["builds",*project,"--test",self.build["id"],
                "--scenario","menu","--result","pass","--note","started"]),0)
            self.assertEqual(gce.main(["release",*project]),0)
            self.assertEqual(gce.main(["builds",*project,"--record","Game.exe"]),0)
            self.assertEqual(gce.main(["release",*project]),1)
        self.assertIn("READY",out.getvalue())
        self.assertEqual(len(review.history(self.root)),2)

