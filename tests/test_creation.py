import contextlib
import io
import json
from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch

import creation
from creation_ui import Creation
from graphics_brief import Graphics
import gce


class CreationTests(unittest.TestCase):
    def test_genre_changes_hide_unrelated_answers(self):
        pitch = "Explore a planet and survive on battery power"
        answers = creation.defaults(pitch)
        self.assertEqual(answers["Genre"], "Survival")
        answers["Biggest threat"] = "No oxygen"
        self.assertIn("No oxygen", creation.render("Guided", pitch, answers, True))
        answers["Genre"] = "Puzzle"
        answers["Puzzle rule"] = "Connect paths"
        guided = creation.render("Guided", pitch, answers, True)
        self.assertNotIn("oxygen", guided)
        self.assertIn("Connect paths", guided)
        self.assertNotIn("Connect paths", creation.render("Quick", pitch, answers, True))

    def test_supported_options(self):
        for browser in (True, False):
            options = dict(field for _, fields in creation.pages("Guided", "grow plants", {}, browser)
                           for field in fields)
            self.assertIn("Growth", options)
            self.assertEqual("Music" in options, not browser)
            self.assertEqual("Full game" in options["Build scope"], not browser)

    def test_local_draft(self):
        root = tk.Tcl()
        with patch.object(tk, "_default_root", root), tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "idea.json"
            wizard, art = Creation(None, True), Graphics()
            wizard.mode.set("Guided")
            wizard.answers = creation.defaults("garden")
            name = tk.StringVar(value="Orchard")
            with patch("creation_ui.filedialog.asksaveasfilename", return_value=path):
                wizard.draft(False, name, "garden", art, secrets=["private-token"])
            self.assertNotIn("private-token", path.read_text(encoding="utf8"))
            new = Creation(None, True)
            with patch("creation_ui.filedialog.askopenfilename", return_value=path):
                self.assertEqual(new.draft(True, name, "", art), "garden")
            self.assertEqual(new.answers, wizard.answers)
            self.assertEqual(new.mode.get(), "Guided")
            self.assertIn("Pixel art", art.brief())

    def test_cli_requires_approval_before_writes(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            dest = Path(tmp) / "Garden"
            args = gce.build_parser().parse_args(["init", str(dest), "--name", "Garden", "--pitch", "Grow plants",
                                                  "--preset", "claude-only", "--art", "placeholder"])
            with patch("builtins.input", side_effect=["", "Water", "Harvest ten", "", "n"]):
                self.assertEqual(gce.cmd_init(args), 2)
            self.assertFalse(dest.exists())
            with patch("builtins.input", side_effect=["", "Water", "Harvest ten", "", "yes"]):
                self.assertEqual(gce.cmd_init(args), 0)
            self.assertIn("Harvest ten", (dest / "project/KICKOFF.md").read_text(encoding="utf8"))
            config = json.loads((dest / "orchestrator/config.json").read_bytes())
            self.assertFalse(config["expansion_after_v1"])
            self.assertTrue(config["kickoff_review"])
