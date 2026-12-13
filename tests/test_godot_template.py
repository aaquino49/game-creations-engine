"""Run real Godot on a fresh `gce init` game and on an adopted one: catches GDScript errors text tests can't.

Skipped when godot_console isn't on PATH, or with GCE_SKIP_GODOT=1 (adds ~1 minute).
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ENGINE = Path(__file__).resolve().parent.parent
GODOT = shutil.which("godot_console") or shutil.which("godot")
ERRORS = ("SCRIPT ERROR", "Parse Error", "Failed to load script", "Failed to instantiate an autoload")


def git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@e", *args], cwd=cwd, check=True,
                   capture_output=True)


@unittest.skipIf(not GODOT or os.environ.get("GCE_SKIP_GODOT") == "1", "Godot not installed (or GCE_SKIP_GODOT=1)")
class GodotRuns(unittest.TestCase):
    def smoke(self, project: Path) -> None:
        for args in (["--headless", "--path", "game", "--import"],
                     ["--headless", "--path", "game", "--", "--quit-frames=30"]):
            r = subprocess.run([GODOT, *args], cwd=project, capture_output=True, text=True, timeout=180,
                               encoding="utf-8", errors="replace")
            out = r.stdout + r.stderr
            self.assertEqual(r.returncode, 0, out[-2000:])
            for marker in ERRORS:
                self.assertNotIn(marker, out, out[-2000:])

    def test_new_game_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "NewGame"
            r = subprocess.run([sys.executable, str(ENGINE / "gce.py"), "init", str(target), "--yes",
                                "--pitch", "A test game.", "--preset", "free"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.smoke(target)

    def test_adopted_game_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "OldGame"
            (root / "scripts").mkdir(parents=True)
            (root / "project.godot").write_text(
                'config_version=5\n\n[application]\n\nconfig/name="Old"\nrun/main_scene="res://main.tscn"\n\n'
                '[autoload]\n\nScore="*res://scripts/score.gd"\n', encoding="utf-8")
            (root / "scripts" / "score.gd").write_text("extends Node\nvar points := 0\n", encoding="utf-8")
            (root / "main.tscn").write_text('[gd_scene format=3]\n\n[node name="Main" type="Node2D"]\n',
                                            encoding="utf-8")
            git(root, "init", "-q", "-b", "main")
            git(root, "add", "-A")
            git(root, "commit", "-q", "-m", "my game")
            r = subprocess.run([sys.executable, str(ENGINE / "gce.py"), "init", str(root), "--yes",
                                "--pitch", "Adopt test.", "--preset", "free"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.smoke(root)


if __name__ == "__main__":
    unittest.main()
