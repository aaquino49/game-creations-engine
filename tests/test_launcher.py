import contextlib
import io
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

import launcher
import setup
from ops.package_preview import read_files


class FirstRunTests(unittest.TestCase):
    def test_docs_resolve_in_distribution(self):
        files = read_files()
        for name in ("launcher.py", "Start Here.bat", "Preview Office.bat"):
            self.assertIn(name, files)
        for name in (key for key in files if key.endswith(".md")):
            for link in re.findall(r"\]\(([^)]+)\)", files[name].decode()):
                if link.startswith(("https:", "http:")):
                    continue
                path, _, anchor = link.partition("#")
                target = launcher.ROOT / name
                if path:
                    target = target.parent / path
                key = target.resolve().relative_to(launcher.ROOT).as_posix()
                self.assertTrue(key in files or any(f.startswith(key + "/") for f in files),
                                (name, link))
                if anchor and key.endswith(".md"):
                    headings = re.findall(r"^#+ +(.+)$", files[key].decode(), re.M)
                    ids = {re.sub(r"[^\w -]", "", h.strip().lower()).replace(" ", "-") for h in headings}
                    self.assertIn(anchor, ids, (name, link))

    def test_check_only_never_installs(self):
        with patch.object(setup, "version", return_value="OK"), patch.object(
                setup, "install_gce_command") as install, patch("subprocess.run") as run, \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(setup.main(["--check-only"]), 0)
            install.assert_not_called()
            run.assert_not_called()

    def test_demo_needs_no_external_tools(self):
        with patch.object(launcher, "tools", side_effect=AssertionError), patch("subprocess.run") as run:
            run.return_value.returncode = 0
            self.assertEqual(launcher.run("demo"), 0)
            self.assertEqual(run.call_args.args[0][-1], "--demo")

    def test_play_assembles_then_cleans_game(self):
        paths = []

        def launch(args, **kwargs):
            game = Path(args[args.index("--path") + 1])
            self.assertTrue((game / "scripts/glow_board.gd").is_file())
            self.assertTrue((game / "project.godot").is_file())
            self.assertEqual("--import" in args, not paths)
            paths.append(game)
            return launcher.subprocess.CompletedProcess(args, 0)

        with patch("shutil.which", return_value="godot"), patch("subprocess.run", launch):
            self.assertEqual(launcher.play(), 0)
        self.assertEqual(len(paths), 2)
        self.assertFalse(paths[0].exists())

    def test_nonempty_destination_refused(self):
        with tempfile.TemporaryDirectory() as tmp, patch("shutil.which", return_value="git"), \
                patch("builtins.input", return_value=tmp), patch("subprocess.run") as run:
            (Path(tmp) / "existing").touch()
            for choice in ("starter", "new"):
                self.assertEqual(launcher.run(choice), 1)
            run.assert_not_called()
