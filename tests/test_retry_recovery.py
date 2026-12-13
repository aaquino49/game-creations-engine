"""Exercise the actual orchestrator against disposable Git worktrees."""
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ops import test_orchestrator as harness

SOURCE = Path(__file__).resolve().parents[1] / "template/orchestrator/orchestrator.py"


class HarnessSafety(unittest.TestCase):
    def test_parent_survives_success_and_failure(self):
        with tempfile.TemporaryDirectory() as parent:
            sentinel = Path(parent) / "keep"
            sentinel.write_text("mine")
            with patch.object(sys, "argv", ["test_orchestrator.py", "--base", parent]), \
                    patch.object(harness, "run_harness", return_value=0) as run:
                self.assertEqual(harness.main(), 0)
                child = run.call_args.args[1]
                self.assertEqual(child.parent, Path(parent).resolve())
                self.assertFalse(child.exists())
                run.side_effect = ValueError("setup failed")
                with self.assertRaises(ValueError):
                    harness.main()
                self.assertEqual(list(Path(parent).iterdir()), [sentinel])
                self.assertEqual(sentinel.read_text(), "mine")


class Retry(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root).decode().strip()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "main"
        self.root.mkdir()
        self.lane = self.root.parent / "lane"
        self.git("init", "-q")
        self.git("config", "core.autocrlf", "false")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.org")
        (self.root / "story").write_bytes(b"one\ntwo\n\n")
        (self.root / "remove").write_bytes(b"old")
        self.git("add", ".")
        self.git("commit", "-qm", "base")
        self.base = self.git("rev-parse", "HEAD")
        self.git("worktree", "add", "-q", "--detach", str(self.lane))
        folder = self.root / "orchestrator"
        folder.mkdir()
        script = folder / "orchestrator.py"
        script.write_bytes(SOURCE.read_bytes())
        (folder / "config.json").write_text('{"agents": {}}')
        spec = importlib.util.spec_from_file_location("retry_fixture", script)
        self.o = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.o)
        self.o.WORKTREE_LANES["B"] = self.lane
        self.o.event = lambda msg: None
        self.task = {"id": "T-1", "checkpoint": self.base}
        self.d = self.root / "project/runs/T-1/a2"
        (self.lane / "story").write_bytes(b"changed\ntwo\n\n")

    def advance(self, conflict=False):
        (self.root / ("story" if conflict else "other")).write_bytes(b"main\n")
        self.git("add", "story" if conflict else "other")
        self.git("commit", "-qm", "advance")

    def refresh(self):
        with self.o.on_root(self.lane):
            return self.o.refresh_lane_base(self.task, "B", self.d)

    def test_blank_final_context(self):
        self.advance()
        self.assertEqual(self.refresh(), self.git("rev-parse", "HEAD"))
        self.assertEqual((self.lane / "story").read_bytes(), b"changed\ntwo\n\n")
        self.assertTrue((self.lane / "other").exists())

    def test_conflict_restores_deletion_binary_and_trailing_spaces(self):
        self.advance(conflict=True)
        (self.lane / "remove").unlink()
        (self.lane / "asset").write_bytes(bytes(range(256)))
        (self.lane / "tail").write_bytes(b"space   \n")
        self.assertIsNone(self.refresh())
        self.assertEqual(self.task["checkpoint"], self.base)
        self.assertFalse((self.lane / "remove").exists())
        self.assertEqual((self.lane / "asset").read_bytes(), bytes(range(256)))
        self.assertEqual((self.lane / "tail").read_bytes(), b"space   \n")
        self.assertEqual((self.lane / "story").read_bytes(), b"changed\ntwo\n\n")

    def test_locked_index_preserves_checkout(self):
        self.advance()
        lock = Path(self.git("-C", str(self.lane), "rev-parse", "--absolute-git-dir")) / "index.lock"
        lock.touch()
        with self.assertRaisesRegex(RuntimeError, "git add failed"):
            self.refresh()
        self.assertEqual((self.lane / "story").read_bytes(), b"changed\ntwo\n\n")
        self.assertFalse((self.lane / "other").exists())

    def test_restore_failure_leaves_reusable_snapshot(self):
        self.advance(conflict=True)
        git = self.o.git

        def fail_restore(*args, **kwargs):
            if args[:2] == ("apply", "--index"):
                raise RuntimeError("restore interrupted")
            return git(*args, **kwargs)

        with patch.object(self.o, "git", side_effect=fail_restore):
            with self.assertRaisesRegex(RuntimeError, "restore interrupted"):
                self.refresh()
        self.assertEqual(self.task["checkpoint"], self.base)
        self.git("-C", str(self.lane), "apply", str(self.d / "rebase_work.patch"))
        self.assertEqual((self.lane / "story").read_bytes(), b"changed\ntwo\n\n")

    def test_lane_failure_requests_stop_without_cleaning(self):
        self.o._lanes["B"] = dict(busy=False, idle_since=None)
        self.task.update(status="in_progress", lane="B")
        with patch.object(self.o, "ensure_worktree"), patch.object(self.o, "claim_task", return_value=self.task), \
                patch.object(self.o, "run_task", side_effect=self.o.RetryRecoveryError("restore interrupted")), \
                patch.object(self.o, "git_revert_to") as reset:
            self.o.lane_main({"tasks": [self.task]}, "B")
        reset.assert_not_called()
        self.assertTrue(self.o.STOP_FILE.exists())
        self.assertEqual(self.task["status"], "in_progress")
        self.assertEqual((self.lane / "story").read_bytes(), b"changed\ntwo\n\n")
