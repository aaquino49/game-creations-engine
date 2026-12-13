"""The supervisor must not call a waiting-for-owner kickoff review a stall."""
import datetime as dt
import importlib.util
import unittest
from pathlib import Path

SUP = Path(__file__).resolve().parent.parent / "template" / "orchestrator" / "supervisor.py"


def load():
    spec = importlib.util.spec_from_file_location("sup_under_test", SUP)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.config = lambda: {}  # no project config in a test: use the defaults
    mod.STATUS = Path("__missing__") / "STATUS.md"
    return mod


class KickoffNotAStall(unittest.TestCase):
    def test_review_wait_is_not_a_stall(self):
        sup = load()
        t0 = dt.datetime(2026, 10, 24, 9, 0)
        ev = [(t0, "ORCHESTRATOR START"), (t0 + dt.timedelta(minutes=5), "KICKOFF plan start (kickoff: ...)"),
              (t0 + dt.timedelta(minutes=9), "KICKOFF plan done - waiting for owner review (gce go)")]
        self.assertIsNone(sup.find_stall(now=t0 + dt.timedelta(hours=6), ev=ev))

    def test_real_stall_still_found(self):
        sup = load()
        t0 = dt.datetime(2026, 10, 24, 9, 0)
        ev = [(t0, "ORCHESTRATOR START"), (t0 + dt.timedelta(minutes=1), "KICKOFF approved")]
        self.assertIn("no progress", sup.find_stall(now=t0 + dt.timedelta(hours=2), ev=ev) or "")
