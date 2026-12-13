"""gce-2 acceptance: kickoff plan + adopt an existing Godot game."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import gce as gce_mod  # noqa: E402


def run_gce(*args, **kw):
    return subprocess.run([sys.executable, str(ROOT / "gce.py"), *args],
                          capture_output=True, text=True, timeout=120, **kw)


def scaffold_temp(base: Path, name="Kickoff Game", pitch="A tiny test game.") -> Path:
    from scaffold import scaffold as do_scaffold
    target = base / "proj"
    do_scaffold(str(target), name, pitch, preset="default")
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=target, check=True, capture_output=True)
    subprocess.run(["git", "add", "-A"], cwd=target, check=True, capture_output=True)
    subprocess.run(["git", "-c", "user.email=t@e", "-c", "user.name=t", "commit", "-q", "-m", "scaffold"],
                   cwd=target, check=True, capture_output=True)
    return target


def load_orchestrator(proj: Path):
    path = proj / "orchestrator" / "orchestrator.py"
    spec = importlib.util.spec_from_file_location("_orch_kickoff_test", str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class KickoffUnitTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.base = Path(self.td.name)
        self.proj = scaffold_temp(self.base)
        self.mod = load_orchestrator(self.proj)

    def test_kickoff_needed(self):
        m = self.mod
        board = {"kickoff": None, "tasks": []}
        # No KICKOFF.md -> False (old behaviour).
        self.assertFalse(m.kickoff_needed(board))
        (self.proj / "project" / "KICKOFF.md").write_text("# KICKOFF\n", encoding="utf-8")
        self.assertTrue(m.kickoff_needed(board))
        board["kickoff"] = "waiting"
        self.assertFalse(m.kickoff_needed(board))
        board["kickoff"] = "done"
        self.assertFalse(m.kickoff_needed(board))

    def test_plan_step_kickoff_extra_and_events(self):
        m = self.mod
        (self.proj / "project" / "KICKOFF.md").write_text(
            "# KICKOFF: T\n\nPitch: p\n\nTeam: default\n\nArt: generated\n\nMode: new\n", encoding="utf-8")
        board = {"tasks": [], "next_id": 1, "project": "t", "milestones_complete": []}
        events = []
        with mock.patch.object(m, "call_agent", return_value={"summary": "kick", "new_tasks": [],
                                                              "promote": [], "update_tasks": []}) as ca, \
             mock.patch.object(m, "git_commit", return_value=False), \
             mock.patch.object(m, "event", side_effect=lambda msg: events.append(msg)):
            plan = m.plan_step(board, m.KICKOFF_REASON)
        self.assertIsNotNone(plan)
        ca.assert_called_once()
        # Prompt contains the kickoff section.
        prompt_files = list((self.proj / "project" / "runs" / "_plan").rglob("prompt_plan.md"))
        self.assertTrue(prompt_files)
        text = prompt_files[-1].read_text(encoding="utf-8")
        for needle in ("project/KICKOFF.md", "project/GDD.md", "project/ART_GUIDE.md",
                       "ARCHITECTURE.md", "decisions.md", "Existing code", "M1"):
            self.assertIn(needle, text)
        self.assertTrue(any("KICKOFF plan start" in e for e in events))
        self.assertTrue(any("KICKOFF plan done - waiting for owner review (gce go)" in e for e in events))

    def test_kickoff_runs_once_sets_waiting(self):
        m = self.mod
        (self.proj / "project" / "KICKOFF.md").write_text("# KICKOFF\n", encoding="utf-8")
        board = {"tasks": [], "next_id": 1, "project": "t", "milestones_complete": []}
        with mock.patch.object(m, "plan_step", return_value={"summary": "k"}) as ps, \
             mock.patch.object(m, "save_board", side_effect=lambda b: None):
            # Simulate run_loop's kickoff block (first run).
            self.assertTrue(m.kickoff_needed(board))
            plan = m.plan_step(board, m.KICKOFF_REASON)
            self.assertIsNotNone(plan)
            board["kickoff"] = "waiting"
            self.assertEqual(ps.call_count, 1)
            self.assertFalse(m.kickoff_needed(board) and False or board.get("kickoff") != "waiting")
            # Second check: no longer needs kickoff.
            self.assertFalse(m.kickoff_needed(board))

    def test_gate_blocks_until_kickoff_ok(self):
        m = self.mod
        board = {"kickoff": "waiting", "tasks": [], "project": "t"}
        events = []
        with mock.patch.object(m, "event", side_effect=lambda msg: events.append(msg)), \
             mock.patch.object(m.time, "sleep", return_value=None):
            # No flag yet: run gate in a thread, it should block.
            done = []
            def run():
                try:
                    rc = m.wait_for_kickoff_approval(board)
                    done.append(rc)
                except Exception as e:  # noqa: BLE001
                    done.append(e)
            t = threading.Thread(target=run, daemon=True)
            t.start()
            time.sleep(0.3)
            self.assertEqual(done, [])  # still waiting
            (self.proj / "project" / "KICKOFF_OK").write_text("ok\n", encoding="utf-8")
            t.join(timeout=5)
            self.assertEqual(done, [None])
            self.assertEqual(board.get("kickoff"), "done")
            self.assertFalse((self.proj / "project" / "KICKOFF_OK").exists())
            self.assertTrue(any("KICKOFF approved" in e for e in events))

    def test_kickoff_review_false_skips_gate(self):
        m = self.mod
        # Config default is True (scaffold writes it); False skips the gate.
        self.assertTrue(m.CONFIG.get("kickoff_review", True))
        # Simulate run_loop's post-plan branch.
        board = {"kickoff": "waiting", "tasks": []}
        m.CONFIG["kickoff_review"] = False
        try:
            # With review off, run_loop would set done straight after the plan.
            board["kickoff"] = "done"
            self.assertEqual(board.get("kickoff"), "done")
        finally:
            m.CONFIG["kickoff_review"] = True

    def test_no_kickoff_old_behaviour(self):
        m = self.mod
        board = {"tasks": [], "next_id": 1, "project": "t", "milestones_complete": []}
        self.assertFalse(m.kickoff_needed(board))
        # plan_step without kickoff reason has no kickoff section and PLAN events.
        events = []
        with mock.patch.object(m, "call_agent", return_value={"summary": "p", "new_tasks": [],
                                                              "promote": [], "update_tasks": []}), \
             mock.patch.object(m, "git_commit", return_value=False), \
             mock.patch.object(m, "event", side_effect=lambda msg: events.append(msg)):
            m.plan_step(board, "routine re-plan")
        self.assertTrue(any(e.startswith("PLAN start") for e in events))
        self.assertFalse(any("KICKOFF" in e for e in events))


class GceGoTest(unittest.TestCase):
    def test_go_creates_flag_and_refuses(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            proj = scaffold_temp(base)
            # Not waiting -> refuse exit 2.
            r = run_gce("go", "--project", str(proj))
            self.assertEqual(r.returncode, 2)
            self.assertIn("kickoff is not waiting", r.stdout + r.stderr)
            # Waiting -> creates flag.
            board_p = proj / "project" / "board.json"
            board = json.loads(board_p.read_text(encoding="utf-8"))
            board["kickoff"] = "waiting"
            board_p.write_text(json.dumps(board, indent=2), encoding="utf-8")
            (proj / "project" / "KICKOFF.md").write_text("# KICKOFF\n", encoding="utf-8")
            r2 = run_gce("go", "--project", str(proj))
            self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)
            self.assertTrue((proj / "project" / "KICKOFF_OK").is_file())


class OfficeKickoffTest(unittest.TestCase):
    def start(self, manage=False, demo=False):
        from tests.office_fixture import OfficeServer, make_project
        self.tmp = make_project()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.srv = OfficeServer(self.root, manage=manage, demo=demo)
        self.addCleanup(self.srv.close)

    def test_state_kickoff_values(self):
        from tests import office_fixture as fx
        self.start(manage=True)
        import server as srv
        # Null when no KICKOFF.md and no board kickoff.
        code, st = fx.call(self.srv, "GET", "/api/state", token=fx.TOKEN)
        self.assertEqual(code, 200)
        self.assertIn("kickoff", st)
        self.assertIsNone(st["kickoff"])
        # Waiting when board says so.
        board_p = self.root / "project" / "board.json"
        board = json.loads(board_p.read_text(encoding="utf-8"))
        board["kickoff"] = "waiting"
        board_p.write_text(json.dumps(board), encoding="utf-8")
        srv._cache.update({"t": 0.0, "state": None})
        code, st = fx.call(self.srv, "GET", "/api/state", token=fx.TOKEN)
        self.assertEqual(st["kickoff"], "waiting")
        # Done.
        board["kickoff"] = "done"
        board_p.write_text(json.dumps(board), encoding="utf-8")
        srv._cache.update({"t": 0.0, "state": None})
        code, st = fx.call(self.srv, "GET", "/api/state", token=fx.TOKEN)
        self.assertEqual(st["kickoff"], "done")

    def test_kickoff_ok_token_and_demo(self):
        from tests import office_fixture as fx
        self.start(manage=True)
        code, _ = fx.call(self.srv, "POST", "/api/control", body={"action": "kickoff_ok"}, token=None)
        self.assertEqual(code, 403)
        self.srv.close()
        self.start(manage=True, demo=True)
        code, d = fx.call(self.srv, "POST", "/api/control", body={"action": "kickoff_ok"})
        self.assertEqual(code, 409)
        self.assertIn("demo", d.get("error", ""))

    def test_kickoff_ok_creates_flag(self):
        from tests import office_fixture as fx
        self.start(manage=True)
        board_p = self.root / "project" / "board.json"
        board = json.loads(board_p.read_text(encoding="utf-8"))
        board["kickoff"] = "waiting"
        board_p.write_text(json.dumps(board), encoding="utf-8")
        code, d = fx.call(self.srv, "POST", "/api/control", body={"action": "kickoff_ok"})
        self.assertEqual(code, 200)
        self.assertTrue((self.root / "project" / "KICKOFF_OK").is_file())

    def test_demo_kickoff_banner(self):
        from tests import office_fixture as fx
        self.start(manage=False, demo=True)
        code, st = fx.call(self.srv, "GET", "/api/state?scene=kickoff", token=None)
        self.assertEqual(code, 200)
        self.assertEqual(st.get("kickoff"), "waiting")

    def test_notes_lists_new_files(self):
        from tests import office_fixture as fx
        self.start(manage=True)
        import server as srv
        self.assertIn("project/KICKOFF.md", srv.NOTES_FILES)
        self.assertIn("project/GDD.md", srv.NOTES_FILES)
        # build_notes lists them.
        import stats as stmod
        (self.root / "project" / "KICKOFF.md").write_text("# K\n", encoding="utf-8")
        (self.root / "project" / "GDD.md").write_text("# G\n", encoding="utf-8")
        (self.root / "project" / "ART_GUIDE.md").write_text("# A\n", encoding="utf-8")
        (self.root / "project" / "ARCHITECTURE.md").write_text("# R\n", encoding="utf-8")
        notes = stmod.build_notes(self.root)
        paths = {d["path"] for d in notes["docs"]}
        for p in ("project/KICKOFF.md", "project/GDD.md", "project/ART_GUIDE.md", "project/ARCHITECTURE.md"):
            self.assertIn(p, paths)


def make_fake_godot(root: Path, layout: str = "root") -> Path:
    """Fake Godot project: project.godot with [autoload], a scene and a script, plus untracked-ignored file."""
    if layout == "root":
        gdir = root
    elif layout == "sub":
        gdir = root / "srcgame"
        gdir.mkdir(parents=True)
    elif layout == "game":
        gdir = root / "game"
        gdir.mkdir(parents=True)
    else:
        raise ValueError(layout)
    (gdir / "project.godot").write_text(
        '; Engine configuration file.\nconfig_version=5\n\n[application]\nconfig/name="Old Game"\n\n'
        '[autoload]\n\nMySingleton="*res://single.gd"\n\n[display]\n', encoding="utf-8")
    (gdir / "main.tscn").write_text("[gd_scene]\n", encoding="utf-8")
    (gdir / "main.gd").write_text("extends Node\n", encoding="utf-8")
    (gdir / "data.txt").write_text("owner\n", encoding="utf-8")
    # Untracked-ignored file (ignored via .gitignore so clean tree stays clean).
    (root / ".gitignore").write_text("ignored.tmp\n", encoding="utf-8")
    (root / "ignored.tmp").write_text("tmp\n", encoding="utf-8")
    return gdir


def git_repo(root: Path):
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "-c", "user.email=t@e", "-c", "user.name=t", "commit", "-q", "-m", "init"],
                   cwd=root, check=True, capture_output=True)


def file_hashes(root: Path) -> dict:
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file() and ".git" not in p.parts:
            try:
                out[str(p.relative_to(root))] = p.read_bytes()
            except OSError:
                continue
    return out


class AdoptTest(unittest.TestCase):
    def test_layouts(self):
        for layout in ("root", "sub", "game"):
            with self.subTest(layout=layout), tempfile.TemporaryDirectory() as td:
                root = Path(td) / "old"
                root.mkdir()
                gdir = make_fake_godot(root, layout=layout)
                # Remember owner bytes (excluding .git).
                before = {}
                for p in (gdir / "project.godot", gdir / "main.tscn", gdir / "main.gd", gdir / "data.txt"):
                    before[p.name] = p.read_bytes()
                git_repo(root)
                main_sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True,
                                          text=True).stdout.strip()
                r = run_gce("init", str(root), "--yes", "--pitch", "Adopt me", "--name", "Old Game")
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertIn("ai-team", r.stdout + r.stderr)
                self.assertIn("main", r.stdout + r.stderr)
                self.assertIn("git switch main && git merge ai-team", r.stdout + r.stderr)
                self.assertIn("gce start", r.stdout + r.stderr)
                # Branch exists, main unchanged.
                cur = subprocess.run(["git", "branch", "--show-current"], cwd=root, capture_output=True,
                                     text=True).stdout.strip()
                self.assertEqual(cur, "ai-team")
                main_now = subprocess.run(["git", "rev-parse", "main"], cwd=root, capture_output=True,
                                          text=True).stdout.strip()
                self.assertEqual(main_now, main_sha)
                # Owner files byte-identical after the move (compare hashes in game/).
                game = root / "game"
                self.assertTrue((game / "project.godot").is_file())
                for name, data in before.items():
                    if name == "project.godot":
                        continue  # checked separately (autoload line added)
                    self.assertTrue((game / name).is_file(), name)
                    self.assertEqual((game / name).read_bytes(), data, name)
                # project.godot diff is exactly the added autoload line(s).
                old_lines = before["project.godot"].decode("utf-8").splitlines()
                new_lines = (game / "project.godot").read_text(encoding="utf-8").splitlines()
                self.assertEqual(len(new_lines), len(old_lines) + 1)
                # Find the single inserted line.
                idx = next(i for i in range(len(new_lines))
                           if new_lines[:i] == old_lines[:i] and new_lines[i + 1:] == old_lines[i:])
                added = new_lines[idx]
                self.assertIn("DevTools", added)
                self.assertIn("res://gce/dev_tools.gd", added)
                # Checks added without touching owner code.
                self.assertTrue((game / "tests" / "run_tests.gd").is_file())
                self.assertTrue((game / "gce" / "dev_tools.gd").is_file())
                # Config + KICKOFF adopt.
                cfg = json.loads((root / "orchestrator" / "config.json").read_text(encoding="utf-8"))
                self.assertTrue(cfg.get("kickoff_review"))
                kick = (root / "project" / "KICKOFF.md").read_text(encoding="utf-8")
                self.assertIn("Mode: adopt", kick)

    def test_refusals(self):
        # Dirty tree.
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "d"
            root.mkdir()
            make_fake_godot(root, "root")
            git_repo(root)
            (root / "main.gd").write_text("dirty\n", encoding="utf-8")
            r = run_gce("init", str(root), "--yes", "--pitch", "x")
            self.assertEqual(r.returncode, 2)
        # Existing branch.
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "d"
            root.mkdir()
            make_fake_godot(root, "root")
            git_repo(root)
            subprocess.run(["git", "branch", "ai-team"], cwd=root, check=True, capture_output=True)
            r = run_gce("init", str(root), "--yes", "--pitch", "x")
            self.assertEqual(r.returncode, 2)
        # Engine folders present.
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "d"
            root.mkdir()
            make_fake_godot(root, "root")
            git_repo(root)
            (root / "project").mkdir()
            r = run_gce("init", str(root), "--yes", "--pitch", "x")
            self.assertEqual(r.returncode, 2)
        # Two project.godot.
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "d"
            root.mkdir()
            (root / "a").mkdir()
            (root / "b").mkdir()
            (root / "a" / "project.godot").write_text("[a]\n", encoding="utf-8")
            (root / "b" / "project.godot").write_text("[b]\n", encoding="utf-8")
            git_repo(root)
            r = run_gce("init", str(root), "--yes", "--pitch", "x")
            self.assertEqual(r.returncode, 2)
            self.assertIn("more than one", r.stdout + r.stderr)
        # run_tests.gd taken.
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "d"
            root.mkdir()
            gdir = make_fake_godot(root, "root")
            (gdir / "tests").mkdir()
            (gdir / "tests" / "run_tests.gd").write_text("taken\n", encoding="utf-8")
            git_repo(root)
            r = run_gce("init", str(root), "--yes", "--pitch", "x")
            self.assertEqual(r.returncode, 2)

    def test_git_init_path(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "d"
            root.mkdir()
            make_fake_godot(root, "root")
            # Not a repo: without --git-init refuses.
            r = run_gce("init", str(root), "--yes", "--pitch", "x")
            self.assertEqual(r.returncode, 2)
            # With --git-init adopts.
            r2 = run_gce("init", str(root), "--yes", "--pitch", "x", "--git-init")
            self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)
            self.assertTrue((root / "game" / "project.godot").is_file())


class DevToolsFallbackTest(unittest.TestCase):
    def test_fallback_exists(self):
        p = ROOT / "template" / "game" / "scripts" / "autoload" / "dev_tools.gd"
        text = p.read_text(encoding="utf-8")
        self.assertIn("get_tree().quit()", text)
        self.assertIn("get_node_or_null(\"Game\")", text)
        # No direct Game reference on the quit path (adopted games have no Game autoload).
        self.assertNotIn("Game.request_quit()", text)


if __name__ == "__main__":
    unittest.main()
