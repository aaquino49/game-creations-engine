import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import desktop_core as core


class DesktopTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_offline_projects_need_no_tool(self):
        with patch("shutil.which", return_value=None), patch("subprocess.run", side_effect=AssertionError):
            for key in ["", *core.GAMES]:
                project = core.create(self.root, key or "My Game", "Tiny puzzle", key)
                self.assertFalse((project / "orchestrator").exists())
                for filename in ["project.godot", "export_presets.cfg", "scenes/ui/title_screen.tscn"]:
                    self.assertNotIn("{{", (project / "game" / filename).read_text(encoding="utf-8"))
                self.assertTrue((project / "LICENSE").is_file())

    def test_no_overwrites_or_path_escape(self):
        (self.root / "Old").mkdir()
        for name in ["Old", "../escape", "C:/bad", "Bad&command", ""]:
            with self.assertRaises(ValueError):
                core.create(self.root, name, "Pitch", "glowline")
        self.assertEqual(list(self.root.iterdir()), [self.root / "Old"])

    def test_missing_git_has_local_alternative(self):
        with patch("shutil.which", return_value=None), self.assertRaisesRegex(ValueError, "Local only"):
            core.create(self.root, "Example", "Pitch", "", "default")
        self.assertFalse(list(self.root.iterdir()))

    def test_override_rejects_arguments(self):
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
            core.create(self.root, "Example", "Pitch", "starferry", "default", {"qa_lead": "--bad"})
        self.assertFalse(list(self.root.iterdir()))

    def test_team_model_overrides_are_project_local(self):
        original = core.agents("default")
        with contextlib.redirect_stdout(io.StringIO()):
            dest = core.create(self.root, "Two Words", "Pitch", "starferry", "default",
                               {"qa_lead": "local-example", "coder_1": "provider/model.v1"})
        cfg = json.loads((dest / "orchestrator/config.json").read_text(encoding="utf-8"))
        self.assertIn("local-example", cfg["agents"]["qa_lead"]["cmd"])
        self.assertIn("provider/model.v1", cfg["agents"]["coder_1"]["cmd"])
        self.assertEqual(original, core.agents("default"))
        self.assertTrue((dest / "STARFERRY.md").exists())
        self.assertTrue((dest / ".git").exists())

    def test_only_published_teams_are_exposed(self):
        for team in core.TEAMS.values():
            for spec in core.agents(team).values():
                self.assertIn(spec["kind"], core.TOOLS)
        with self.assertRaises(ValueError):
            core.agents("../other")

