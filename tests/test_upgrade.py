from pathlib import Path
import shutil
import tempfile
from unittest import TestCase, mock

import gce
import upgrade
from scaffold import scaffold


class UpgradeTests(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        self.root = base / "fixture"
        scaffold(self.root, "Tiny Test", "A game")
        self.template = base / "template"
        shutil.copytree(upgrade.TEMPLATE, self.template, ignore=shutil.ignore_patterns("__pycache__"))
        patch = mock.patch.object(upgrade, "TEMPLATE", self.template)
        patch.start()
        self.addCleanup(patch.stop)
        self.local = self.root / "office/office.js"
        self.source = self.template / "office/office.js"
        self.lock = self.root / upgrade.LOCK
        self.args = ["upgrade", "--project", str(self.root)]

    def test_apply_rollback(self):
        self.assertFalse(upgrade.preview(self.root)[0])
        old = self.local.read_bytes()
        lock = self.lock.read_bytes()
        self.source.write_text("// updated")
        (self.template / "office/added.js").write_text("// added")
        (self.root / "game/custom.txt").write_bytes(b"user file")
        files = ["game/custom.txt", "project/board.json", "orchestrator/config.local.json",
                 "orchestrator/config.json", "project/PROTOCOL.md"]
        saved = {name:(self.root / name).read_bytes() for name in files}
        with mock.patch("gce.team_running", return_value=(False, False)):
            self.assertEqual(gce.main(self.args),0)
            self.assertEqual(self.local.read_bytes(),old)
            self.assertEqual(gce.main(self.args + ["--apply"]),0)
            self.assertEqual(self.local.read_bytes(),b"// updated")
            self.assertFalse(upgrade.preview(self.root)[0])
            self.assertEqual(gce.main(self.args + ["--rollback"]),0)
        self.assertEqual(self.lock.read_bytes(),lock)
        self.assertEqual(self.local.read_bytes(),old)
        self.assertFalse((self.root / "office/added.js").exists())
        self.assertEqual(saved,{name:(self.root / name).read_bytes() for name in files})

    def test_conflict_and_rollback_after_edit(self):
        self.local.write_bytes(b"custom")
        self.source.write_bytes(b"new")
        self.assertIn("office/office.js",upgrade.preview(self.root)[1])
        self.assertEqual(gce.main(self.args),1)
        self.assertEqual(self.local.read_bytes(),b"custom")
        self.local.write_bytes((Path(gce.ENGINE) / "template/office/office.js").read_bytes())
        changes, conflicts, _ = upgrade.preview(self.root)
        self.assertFalse(conflicts)
        upgrade.apply(self.root,changes)
        self.local.write_bytes(b"later edit")
        with self.assertRaises(ValueError):
            upgrade.rollback(self.root)
        self.assertEqual(self.local.read_bytes(),b"later edit")

    def test_interrupted_upgrade_restores_prior_files(self):
        self.source.write_bytes(b"changed")
        old = self.local.read_bytes()
        changes, _, _ = upgrade.preview(self.root)
        original = upgrade.replace
        def fail_on_lock(path, data):
            if path == self.lock:
                raise OSError("simulated write error")
            original(path,data)
        with mock.patch.object(upgrade, "replace", side_effect=fail_on_lock):
            with self.assertRaises(OSError):
                upgrade.apply(self.root,changes)
        self.assertEqual(self.local.read_bytes(),old)
        self.assertFalse((self.root / upgrade.BACKUP).exists())

    def test_legacy_scope(self):
        self.lock.unlink()
        self.local.write_bytes(b"edited legacy")
        changes, conflicts, legacy = upgrade.preview(self.root)
        self.assertTrue(legacy)
        self.assertIn("office/office.js",conflicts)
        self.assertTrue(set(changes).isdisjoint(upgrade.MACHINERY))

