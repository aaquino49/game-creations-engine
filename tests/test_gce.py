"""gce-1 acceptance tests: one command to set up, start and steer a game."""
import json
import os
import subprocess
from unittest import mock
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import gce as gce_mod  # noqa: E402


def run_gce(*args, **kw):
    return subprocess.run([sys.executable, str(ROOT / "gce.py"), *args],
                          capture_output=True, text=True, timeout=120, **kw)


def scaffold_proj(base: Path, name="Test Game", pitch="A tiny test game.") -> Path:
    target = base / "proj"
    r = run_gce("init", str(target), "--yes", "--pitch", pitch, "--name", name)
    assert r.returncode == 0, r.stdout + r.stderr
    return target


class DiscoveryTest(unittest.TestCase):
    def test_find_project_from_subfolder(self):
        with tempfile.TemporaryDirectory() as td:
            proj = scaffold_proj(Path(td))
            sub = proj / "game" / "assets"
            self.assertTrue(sub.is_dir())
            self.assertEqual(gce_mod.find_project(sub), proj.resolve())
            self.assertEqual(gce_mod.find_project(proj), proj.resolve())

    def test_no_project_message(self):
        with tempfile.TemporaryDirectory() as td:
            r = run_gce("status", "--project", td)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("gce init", r.stdout + r.stderr)


class InitTest(unittest.TestCase):
    def test_init_new_project(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "My Game"
            r = run_gce("init", str(target), "--yes", "--pitch", "A grim test.",
                        "--name", "My Game", "--preset", "default", "--art", "generated")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertTrue((target / "orchestrator" / "config.json").is_file())
            self.assertTrue((target / "project" / "board.json").is_file())
            kick = (target / "project" / "KICKOFF.md").read_text(encoding="utf-8")
            for needle in ("My Game", "A grim test.", "default", "generated", "new",
                           "quarterback's first plan should turn this into the GDD, art guide and first backlog"):
                self.assertIn(needle, kick)
            self.assertIn("project/.gce/", (target / ".gitignore").read_text(encoding="utf-8"))
            self.assertTrue((target / ".git").is_dir())
            log = subprocess.run(["git", "log", "--oneline"], cwd=target,
                                 capture_output=True, text=True, timeout=30)
            self.assertEqual(log.returncode, 0)
            self.assertEqual(len([l for l in log.stdout.splitlines() if l.strip()]), 1)
            self.assertIn("gce start", r.stdout + r.stderr)

    def test_init_refuses_nonempty(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td) / "full"
            d.mkdir()
            (d / "notes.txt").write_text("keep", encoding="utf-8")
            r = run_gce("init", str(d), "--yes", "--pitch", "x")
            self.assertEqual(r.returncode, 2)

    def test_init_reports_godot(self):
        # gce-2: a Godot folder now adopts instead of reporting gce-1's exit 2.
        # Without a git repo it refuses with a --git-init hint.
        with tempfile.TemporaryDirectory() as td:
            d = Path(td) / "old"
            d.mkdir()
            (d / "project.godot").write_text("[application]\n", encoding="utf-8")
            r = run_gce("init", str(d), "--yes", "--pitch", "x")
            self.assertEqual(r.returncode, 2)
            self.assertIn("not a git repo", r.stdout + r.stderr)

    def test_init_existing_project(self):
        with tempfile.TemporaryDirectory() as td:
            proj = scaffold_proj(Path(td))
            r = run_gce("init", str(proj), "--yes", "--pitch", "x")
            self.assertEqual(r.returncode, 0)
            self.assertIn("already set up", r.stdout + r.stderr)
            self.assertIn("gce start", r.stdout + r.stderr)


class ScaffoldCliTest(unittest.TestCase):
    def test_cli_output_unchanged(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "cli"
            r = subprocess.run([sys.executable, str(ROOT / "scripts" / "scaffold.py"),
                                "--target", str(target), "--name", "Cli Game",
                                "--pitch", "Cli pitch."],
                               capture_output=True, text=True, timeout=120)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            # Last JSON block is the summary dict.
            start = r.stdout.rfind("{")
            info = json.loads(r.stdout[start:])
            for k in ("target", "exe", "slug", "ntfy_topic", "coders", "lanes", "unfilled_placeholders"):
                self.assertIn(k, info)
            self.assertEqual(info["unfilled_placeholders"], [])
            self.assertTrue((target / "orchestrator" / "config.json").is_file())


class StartTest(unittest.TestCase):
    def test_dry_run_lists_actions_and_changes_nothing(self):
        with tempfile.TemporaryDirectory() as td:
            proj = scaffold_proj(Path(td))
            before = sorted(str(p.relative_to(proj)) for p in proj.rglob("*"))
            r = run_gce("start", "--project", str(proj), "--dry-run", "--no-checks")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            out = r.stdout
            self.assertIn("start.bat", out)
            self.assertIn("supervise.bat", out)
            self.assertIn("Office", out)
            after = sorted(str(p.relative_to(proj)) for p in proj.rglob("*"))
            self.assertEqual(before, after)

    def test_refuses_dirty_tree(self):
        with tempfile.TemporaryDirectory() as td:
            proj = scaffold_proj(Path(td))
            (proj / "project" / "decisions.md").write_text("owner edit\n", encoding="utf-8")
            r = run_gce("start", "--project", str(proj), "--no-checks", "--dry-run")
            # dry-run never refuses; real run does:
            r2 = subprocess.run([sys.executable, str(ROOT / "gce.py"), "start",
                                 "--project", str(proj), "--no-checks", "--no-browser"],
                                capture_output=True, text=True, timeout=120)
            # Either it launched (clean) or refused (dirty); here it must refuse.
            self.assertNotEqual(r2.returncode, 0)
            self.assertIn("clean tree", r2.stdout + r2.stderr)

    def test_check_failure_reporting(self):
        with tempfile.TemporaryDirectory() as td:
            proj = scaffold_proj(Path(td))
            # A tiny failing stub: python itself fails the Godot check args.
            cfg_path = proj / "orchestrator" / "config.json"
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            cfg["godot"] = sys.executable
            cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
            ok = gce_mod.run_checks(proj)
            self.assertFalse(ok)
            # CLI path also reports the command + FAIL.
            r = subprocess.run([sys.executable, str(ROOT / "gce.py"), "start",
                                "--project", str(proj)],
                               capture_output=True, text=True, timeout=120)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("FAIL", r.stdout + r.stderr)


class AskStopTest(unittest.TestCase):
    def test_ask_and_stop(self):
        with tempfile.TemporaryDirectory() as td:
            proj = scaffold_proj(Path(td))
            r = run_gce("ask", "--project", str(proj), "Add fishing minigame")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("30 s", r.stdout)
            req = (proj / "project" / "OWNER_REQUESTS.md").read_text(encoding="utf-8")
            open_seg = req.split("## Open", 1)[1].split("## Handled")[0]
            self.assertIn("Add fishing minigame", open_seg)
            self.assertTrue((proj / "project" / "PLAN_NOW").is_file())
            r2 = run_gce("stop", "--project", str(proj))
            self.assertEqual(r2.returncode, 0)
            self.assertTrue((proj / "project" / "STOP").is_file())


class ShimTest(unittest.TestCase):
    def test_shim_pure(self):
        import setup as setup_mod

        content = setup_mod.gce_shim_content(ROOT)
        self.assertIn("gce.py", content)
        self.assertIn("%*", content)
        self.assertTrue(content.startswith("@python"))
        # Target choice is a pure function of (scripts, windowsapps, PATH).
        chosen = setup_mod.choose_gce_target("C:/py/Scripts", "C:/App/WindowsApps",
                                             "C:/py/Scripts" + os.pathsep + "C:/other")
        self.assertEqual(chosen, "C:/py/Scripts")
        self.assertIsNone(setup_mod.choose_gce_target("C:/py/Scripts", "C:/App/WindowsApps", "C:/other"))


if __name__ == "__main__":
    unittest.main()


class DefaultArt(unittest.TestCase):
    def test_art_follows_team(self):
        import gce
        self.assertEqual(gce.default_art("default"), "generated")
        self.assertEqual(gce.default_art("free"), "placeholder")
        self.assertEqual(gce.default_art("claude-only"), "placeholder")


class GodotGeneratedFiles(unittest.TestCase):
    """gce start commits only what `godot --import` writes (.uid/.import under game/), never owner edits."""

    def _repo(self, tmp):
        root = Path(tmp)
        (root / "game").mkdir()
        (root / "game" / "main.gd").write_text("extends Node\n", encoding="utf-8")
        for cmd in (["git", "init", "-q", "-b", "main"], ["git", "add", "-A"],
                    ["git", "-c", "user.name=t", "-c", "user.email=t@e", "commit", "-q", "-m", "init"]):
            subprocess.run(cmd, cwd=root, check=True, capture_output=True)
        return root

    def test_commits_only_generated(self):
        import gce
        with tempfile.TemporaryDirectory() as tmp:
            root = self._repo(tmp)
            (root / "game" / "main.gd.uid").write_text("uid://x\n", encoding="utf-8")
            with mock.patch.object(gce, "git_identity_ok", return_value=False):
                self.assertTrue(gce.commit_godot_generated(root))
            self.assertFalse(gce.git_has_changes(root))
            (root / "game" / "other.gd.uid").write_text("uid://y\n", encoding="utf-8")
            (root / "game" / "main.gd").write_text("extends Node2D\n", encoding="utf-8")  # an owner edit
            self.assertFalse(gce.commit_godot_generated(root))
            self.assertTrue(gce.git_has_changes(root))
