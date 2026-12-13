"""Reuse 1 acceptance tests: presets, demo board, slow factor, setup per preset, demo dry-run."""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import scaffold  # noqa: E402
import setup as setup_mod  # noqa: E402
from test_harness.setup_test import make_tasks  # noqa: E402
from test_harness import dummy_agent as dummy_mod  # noqa: E402
from ops.demo_studio import parse_args as demo_parse_args  # noqa: E402


def ns_for(preset: str) -> argparse.Namespace:
    return argparse.Namespace(preset=preset, agent=None, no_preset=False, role=None, fallback=None,
                              coders=None, lanes=None, lane_root="~", godot="godot", paid=None, no_expansion=False)


class PresetResolutionTest(unittest.TestCase):
    def test_bare_name_resolves(self):
        p = scaffold.resolve_preset_path("claude-only")
        self.assertEqual(p, ROOT / "presets" / "claude-only.json")
        p2 = scaffold.resolve_preset_path("free")
        self.assertEqual(p2, ROOT / "presets" / "free.json")

    def test_path_still_resolves(self):
        p = scaffold.resolve_preset_path(str(ROOT / "presets" / "default.json"))
        self.assertTrue(p.is_file())

    def test_unknown_lists_available(self):
        with self.assertRaises(SystemExit) as cm:
            scaffold.resolve_preset_path("nope-not-real")
        msg = str(cm.exception)
        for name in ("claude-only", "default", "free"):
            self.assertIn(name, msg)

    def test_list_presets_output(self):
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "scaffold.py"), "--list-presets"],
                           capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0)
        for name in ("claude-only", "default", "free"):
            self.assertIn(f"{name}:", r.stdout)
        # first sentence of each _about ends with a period
        for line in r.stdout.splitlines():
            if line.strip():
                self.assertTrue(line.strip().endswith("."), line)


class PresetConfigTest(unittest.TestCase):
    def check_preset(self, name: str):
        cfg = scaffold.build_config(ns_for(name), "t", "x")
        agents = set(cfg["agents"])
        for chain in cfg["fallback"].values():
            for member in chain:
                self.assertIn(member, agents, f"{name}: fallback target {member} missing")
        for role_holder in cfg["roles"].values():
            self.assertIn(role_holder, agents)
        for c in cfg["coders"]:
            self.assertIn(c, agents)
        return cfg

    def test_claude_only_loads(self):
        cfg = self.check_preset("claude-only")
        self.assertEqual(cfg["coders"], ["coder_1", "coder_2"])
        self.assertEqual(1 + len(cfg["lanes"]), 2)
        self.assertEqual(cfg["paid_agents"], [])
        kinds = {a["kind"] for a in cfg["agents"].values()}
        self.assertEqual(kinds, {"claude"})
        self.assertEqual(cfg["fallback"]["qa_lead:work-asset"], [])

    def test_free_loads(self):
        cfg = self.check_preset("free")
        self.assertEqual(1 + len(cfg["lanes"]), 2)
        self.assertEqual(cfg["paid_agents"], [])
        kinds = {a["kind"] for a in cfg["agents"].values()}
        self.assertEqual(kinds, {"opencode"})
        self.assertEqual(cfg["fallback"]["qa_lead:work-asset"], [])
        for a in cfg["agents"].values():
            self.assertTrue(a["model"].endswith("-free"), a["model"])


class DemoBoardTest(unittest.TestCase):
    def test_demo_board_shape(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            # exercise make_tasks the way setup_clone does (temp dir for isolation)
            Path(td, "probe").write_text("x", encoding="utf-8")
            tasks = make_tasks(24, "demo")
        self.assertEqual(len(tasks), 24)
        ids = [t["id"] for t in tasks]
        self.assertEqual(len(set(ids)), 24)
        by_id = {t["id"] for t in tasks}
        for t in tasks:
            for d in t["depends_on"]:
                self.assertIn(d, by_id, f"{t['id']} depends on unknown {d}")
                self.assertLess(d, t["id"], "dependencies must point backwards (acyclic)")
        # acyclic via topo order (ids already topological since deps point backwards)
        seen = set()
        for t in sorted(tasks, key=lambda x: x["id"]):
            for d in t["depends_on"]:
                self.assertIn(d, seen, f"{t['id']} before its dep {d}")
            seen.add(t["id"])
        milestones = {t["milestone"] for t in tasks}
        self.assertTrue(milestones <= {"M1", "M2", "M3"}, milestones)
        self.assertEqual(milestones, {"M1", "M2", "M3"})
        types = {t["type"] for t in tasks}
        self.assertTrue({"asset", "qa"} <= types, types)

    def test_default_board_unchanged(self):
        tasks = make_tasks(10, "default")
        self.assertEqual(len(tasks), 10)
        self.assertTrue(all(t["milestone"] == "M1" for t in tasks))
        self.assertTrue(all(t["type"] == "code" and t["owner"] == "coder" for t in tasks))
        self.assertTrue(all(t["depends_on"] == [] for t in tasks))
        self.assertEqual([t["title"] for t in tasks],
                         [f"Dummy task {i}" for i in range(1, 11)])


class DummySlowTest(unittest.TestCase):
    def test_parsing(self):
        with mock.patch.dict(os.environ, {"DUMMY_AGENT_SLOW": "2.5"}):
            self.assertAlmostEqual(dummy_mod.slow_factor(), 2.5)
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("DUMMY_AGENT_SLOW", None)
            self.assertAlmostEqual(dummy_mod.slow_factor(), 1.0)
        with mock.patch.dict(os.environ, {"DUMMY_AGENT_SLOW": "junk"}):
            self.assertAlmostEqual(dummy_mod.slow_factor(), 1.0)
        with mock.patch.dict(os.environ, {"DUMMY_AGENT_SLOW": "0"}):
            self.assertAlmostEqual(dummy_mod.slow_factor(), 1.0)


class SetupPresetTest(unittest.TestCase):
    def test_free_requires_only_opencode(self):
        preset = json.loads((ROOT / "presets" / "free.json").read_text(encoding="utf-8"))
        req = setup_mod.required_commands(preset)
        self.assertIn("git", req)
        self.assertIn("godot_console", req)
        self.assertIn("opencode", req)
        self.assertNotIn("claude", req)
        self.assertNotIn("codex", req)

    def test_claude_only_requires_only_claude(self):
        preset = json.loads((ROOT / "presets" / "claude-only.json").read_text(encoding="utf-8"))
        req = setup_mod.required_commands(preset)
        self.assertIn("claude", req)
        self.assertNotIn("opencode", req)
        self.assertNotIn("codex", req)

    def test_pure_no_subprocess(self):
        with mock.patch("subprocess.run", side_effect=AssertionError("must not call subprocess")):
            preset = json.loads((ROOT / "presets" / "free.json").read_text(encoding="utf-8"))
            setup_mod.required_commands(preset)
            setup_mod.preset_kinds(preset)
            setup_mod.preset_needs_godot(preset)


class DemoDryRunTest(unittest.TestCase):
    def test_defaults(self):
        a = demo_parse_args([])
        self.assertEqual(a.minutes, 15)
        self.assertEqual(a.tasks, 24)
        self.assertEqual(a.slow, 4)
        self.assertEqual(a.port, 8790)

    def test_dry_run_prints_commands(self):
        r = subprocess.run([sys.executable, str(ROOT / "ops" / "demo_studio.py"), "--dry-run"],
                           capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0)
        out = r.stdout
        self.assertIn("DUMMY_AGENT_SLOW", out)
        self.assertIn("orchestrator", out)
        self.assertIn("server.py", out)
        self.assertIn("/themes/?view=robots", out)


if __name__ == "__main__":
    unittest.main()


class DemoStudioSafety(unittest.TestCase):
    """demo_studio only wipes a --base it made (missing, empty, or marked)."""

    def test_base_is_safe(self):
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ops"))
        import demo_studio as ds
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertIsNone(ds.base_is_safe(root / "missing"))
            (root / "empty").mkdir()
            self.assertIsNone(ds.base_is_safe(root / "empty"))
            docs = root / "docs"
            docs.mkdir()
            (docs / "taxes.txt").write_text("keep me", encoding="utf-8")
            self.assertIn("refusing", ds.base_is_safe(docs))
            (docs / ds.MARKER).write_text("", encoding="utf-8")
            self.assertIsNone(ds.base_is_safe(docs))
            self.assertIn("refusing", ds.base_is_safe(ds.ENGINE))
            self.assertIn("refusing", ds.base_is_safe(Path.home()))
