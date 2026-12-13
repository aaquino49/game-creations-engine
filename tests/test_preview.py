import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

import gce
from ops import package_preview as preview
from scripts.check_game import run_checks, verify
from tests.test_portable import check_file


class PreviewTest(unittest.TestCase):
    def test_manifest_covers_runtime_only(self):
        files = preview.read_files()
        self.assertNotIn("HANDOFF.md", files)
        self.assertEqual({p for p in files if p.startswith("presets/")}, {
            "presets/default.json", "presets/free.json", "presets/gemini-web.json",
            "presets/muse-workhorse.json", "presets/claude-only.json"})
        for key in ("template/office/themes/habitats.js", "template/office/studio.js",
                    "scripts/upgrade.py", "scripts/check_game.py", "Preview Office.bat"):
            self.assertIn(key,files)
        self.assertFalse([hit for name in files for hit in check_file(preview.ROOT / name)])
        for name in files:
            self.assertNotIn("config.local.json", name)
            self.assertNotIn("/runs/", name)

    def test_zip_is_reproducible_and_contains_standalone_game(self):
        with tempfile.TemporaryDirectory() as folder:
            source = preview.starter(preview.read_files())
            self.assertIn("game/project.godot", source)
            self.assertIn("game/scripts/glow_board.gd", source)
            self.assertNotIn(b"{{",source["game/project.godot"])
            dest = Path(folder)/"source.zip"
            preview.write_zip(dest,"Glowline",source)
            data = dest.read_bytes()
            preview.write_zip(dest,"Glowline",source)
            self.assertEqual(data,dest.read_bytes())

    def test_fresh_extract_scaffolds_without_user_presets(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            target = root / "Starter Project"
            archive = root / "engine.zip"
            preview.write_zip(archive,"GCE",preview.read_files())
            with zipfile.ZipFile(archive) as z:
                z.extractall(root)
            cmd = [sys.executable,"gce.py","init","--starter","glowline","--yes","--project",str(target)]
            proc = subprocess.run(cmd,cwd=root/"GCE",text=True,capture_output=True,timeout=120)
            self.assertEqual(proc.returncode,0,proc.stderr[-1200:])
            private = json.loads((target/"orchestrator/config.local.json").read_text())["notify"]["ntfy_topic"]
            self.assertNotIn(private,proc.stdout)
            self.assertTrue((target/"game/tests/test_glowline.gd").exists())
            self.assertIn("Glowline",(target/"project/KICKOFF.md").read_text())
            self.assertTrue((target/"orchestrator/template-lock.json").is_file())

    def test_nonempty_starter_target_is_never_adopted(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
            path = Path(folder)/"project.godot"
            path.write_text("personal")
            self.assertEqual(gce.main(["init",folder,"--starter","glowline","--yes"]),2)
            self.assertEqual(path.read_text(),"personal")
            self.assertFalse((path.parent/"orchestrator").exists())


class CheckTest(unittest.TestCase):
    def test_false_success_is_rejected(self):
        for line in ["", "TESTS: 0 passed, 0 failed", "TESTS: 3 passed, 1 failed",
                     "SCRIPT ERROR: bad\nTESTS: 1 passed, 0 failed"]:
            self.assertTrue(verify("tests",line,0))
        self.assertFalse(verify("tests","ERROR: intentional\nTESTS: 12 passed, 0 failed",0))
        self.assertTrue(verify("smoke","ERROR: failed to load",0))
        self.assertTrue(verify("tests","TESTS: 1 passed, 0 failed",1))

    def test_missing_and_partial_screenshots(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"missing.png"
            self.assertTrue(verify("scene-default","",0,path))
            path.write_bytes(b"invalid")
            self.assertTrue(verify("scene-default","",0,path))
            data = (preview.ROOT/"template/office/assets/desk.png").read_bytes()
            path.write_bytes(data[:-4])
            self.assertTrue(verify("scene-default","",0,path))
            path.write_bytes(data)
            self.assertFalse(verify("scene-default","",0,path))

    def test_headless_scenario_needs_confirmation_and_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as d, mock.patch("shutil.which",return_value="godot"), \
                mock.patch("subprocess.run") as command, contextlib.redirect_stdout(io.StringIO()):
            command.return_value = subprocess.CompletedProcess([],0,"TESTS: 2 passed, 0 failed","")
            out = Path(d)/"evidence"
            self.assertFalse(run_checks(Path(d),True,["menu"],out))
            self.assertEqual(command.call_count,4)
            data = json.loads((out/"report.json").read_text())
            self.assertFalse(data["passed"])
            self.assertIn("confirm",data["checks"][-1]["error"])
            self.assertFalse(run_checks(Path(d),True,["menu"],out))
            self.assertFalse(run_checks(Path(d),True,["../invalid"]))
            self.assertEqual(command.call_count,4)
