"""Lane pinning and saved usage limits (Zombie Siege, 2026-11-17)."""
import ast
import datetime as dt
import json
import re
import tempfile
import unittest
from pathlib import Path

ORCH = Path(__file__).resolve().parent.parent / "template" / "orchestrator" / "orchestrator.py"
NEEDED = {"LANE_B_EXCLUDE_RE", "save_known_limits", "load_known_limits"}


def load():
    tree = ast.parse(ORCH.read_text(encoding="utf-8"))
    keep = [n for n in tree.body
            if (isinstance(n, ast.FunctionDef) and n.name in NEEDED)
            or {t.id for t in getattr(n, "targets", []) if isinstance(t, ast.Name)} & NEEDED]
    events = []
    ns = {"re": re, "dt": dt, "json": json, "_state": {}, "event": events.append}
    exec(compile(ast.Module(body=keep, type_ignores=[]), str(ORCH), "exec"), ns)
    return ns, events


class LaneExcludeTest(unittest.TestCase):
    def setUp(self):
        self.rx = load()[0]["LANE_B_EXCLUDE_RE"]

    def test_exports_stay_in_lane_a(self):
        for title in ("Chore: verified Windows export v2.1.0", "Chore: Windows export v1.10.0",
                      "Release build check", "Cut the release candidate"):
            self.assertTrue(self.rx.search(title), title)

    def test_fixes_mentioning_release_are_not_pinned(self):
        for title in ("Fix: release exe accepts --scenario and runs dev scenarios (A6-002)",
                      "Fix: ship complete OFL font licence and CREDITS text with the release (A6-003)",
                      "Polish: exporter settings note"):
            self.assertFalse(self.rx.search(title), title)


class KnownLimitsTest(unittest.TestCase):
    def test_round_trip_keeps_only_future_preemptive_limits(self):
        ns, events = load()
        with tempfile.TemporaryDirectory() as d:
            ns["KNOWN_LIMITS"] = Path(d) / "limits.json"
            later = dt.datetime.now() + dt.timedelta(days=3)
            ns["_state"].update(limited_until={"openai": later, "google": later,
                                               "anthropic": dt.datetime.now() - dt.timedelta(hours=1)},
                                preemptive={"openai", "anthropic"})
            ns["save_known_limits"]()
            ns["_state"].clear()
            ns["load_known_limits"]()
            self.assertEqual(set(ns["_state"]["limited_until"]), {"openai"})  # google: guessed; anthropic: expired
            self.assertIn("openai", ns["_state"]["preemptive"])
            self.assertTrue(any("KNOWN LIMIT openai" in e for e in events))


if __name__ == "__main__":
    unittest.main()
