"""Planner guard rails, run budgets, ETA and owner decisions (retrospective of Zombie Siege, 2026-11-17).

Calibrated on Zombie Siege's real duplicate pairs and missing gate links."""
import ast
import datetime as dt
import json
import re
import tempfile
import threading
import time
import unittest
from pathlib import Path

ORCH = Path(__file__).resolve().parent.parent / "template" / "orchestrator" / "orchestrator.py"
NEEDED = {
    "decision_timeout_hours",
    "FINDING_CODE_RE", "_TITLE_PREFIX_RE", "_STOPWORDS", "OPEN_STATUSES", "FIX_TITLE_RE", "GATE_TITLE_RE",
    "MEASURE_RE", "BUDGET_RE", "title_tokens", "find_duplicate", "similar_open_task", "is_gate", "_dep_closure",
    "auto_gate", "is_measurement", "add_run_budget", "task_by_id", "DONE_LINE_RE", "_fmt_hours", "remaining_tasks",
    "eta_summary", "DECISION_ID_RE", "OPTION_KEYS", "normalize_decision", "parse_answer", "decision_payload",
    "load_decisions", "save_decisions", "open_decisions", "refresh_decision_blocks", "append_owner_request",
    "apply_answer", "handle_reply", "open_decision", "pickable", "ms_index", "read_json", "rel_root",
}


def load(tmp: Path | None = None):
    tree = ast.parse(ORCH.read_text(encoding="utf-8").replace("{{GAME_NAME}}", "Test Game"))
    keep = [n for n in tree.body
            if (isinstance(n, ast.FunctionDef) and n.name in NEEDED)
            or {t.id for t in getattr(n, "targets", []) if isinstance(t, ast.Name)} & NEEDED]
    events, sent, notes = [], [], []
    ns = {"re": re, "dt": dt, "json": json, "time": time, "os": __import__("os"), "threading": threading,
          "Path": Path, "_state": {}, "event": events.append, "CONFIG": {"auto_gate": True},
          "now": lambda: "2026-11-17 12:00:00", "DECISIONS_LOCK": threading.RLock(),
          "notify": lambda *a, **k: notes.append(a), "_commit_decision_files": lambda msg: None,
          "send_decision": lambda did, reminder=False: sent.append(did)}
    if tmp is not None:
        (tmp / "project").mkdir(parents=True, exist_ok=True)
        ns.update(ROOT=tmp, PROJECT=tmp / "project", DECISIONS_PATH=tmp / "project" / "decisions_open.json")
    exec(compile(ast.Module(body=keep, type_ignores=[]), str(ORCH), "exec"), ns)
    ns["ms_index"] = lambda m: int(m[1:]) if m[1:].isdigit() else 999
    return ns, events, sent, notes


def task(tid, title, ms="M17", status="ready", deps=(), typ="code"):
    return {"id": tid, "title": title, "milestone": ms, "status": status, "depends_on": list(deps), "type": typ,
            "acceptance": [], "description": ""}


class DuplicateTest(unittest.TestCase):
    def setUp(self):
        self.ns = load()[0]

    def test_finding_codes_catch_real_pairs(self):
        board = {"tasks": [task("T-370", "Fix: packaged exe accepts --scenario and runs dev scenarios (A6-002)"),
                           task("T-396", "Fix R17-001: placement strip keeps the stale 420x152 full-card box after a hover")]}
        for title, want in (("Fix: release builds ignore --scenario dev scenarios (A6-002)", "T-370"),
                            ("Polish: placement strip resets to its compact size after a build-card hover (R17-001)",
                             "T-396")):
            dup = self.ns["find_duplicate"](board, {"title": title})
            self.assertIsNotNone(dup, title)
            self.assertEqual(dup[0]["id"], want)

    def test_partial_code_overlap_is_not_a_duplicate(self):
        board = {"tasks": [task("T-394", "Fix A3B-001: Exodus booking keeps promising departure")]}
        self.assertIsNone(self.ns["find_duplicate"](board, {"title": "Fix A3B-001/A3B-002: booking and trial night"}))

    def test_done_tasks_and_owner_ids_dont_count(self):
        board = {"tasks": [task("T-370", "Fix: exe runs dev scenarios (A6-002)", status="done"),
                           task("T-400", "Implement R-19 night 16 landing")]}
        self.assertIsNone(self.ns["find_duplicate"](board, {"title": "Fix: release ignores scenarios (A6-002)"}))
        self.assertIsNone(self.ns["find_duplicate"](board, {"title": "Tune R-19 Signal pacing"}))

    def test_same_title_after_prefix(self):
        board = {"tasks": [task("T-1", "BUG: Tower inspection omits Signal blurb")]}
        self.assertIsNotNone(self.ns["find_duplicate"](board, {"title": "Fix: tower inspection omits signal blurb"}))

    def test_similar_titles_are_flagged_not_dropped(self):
        board = {"tasks": [task("T-337", "BUG: Tower inspection omits Signal teaching blurb before contact")]}
        new = task("T-338", "Polish: Radio Tower inspection shows Signal teaching blurb before contact")
        self.assertIsNone(self.ns["find_duplicate"](board, new))
        board["tasks"].append(new)
        self.assertEqual(self.ns["similar_open_task"](board, new)["id"], "T-337")

    def test_different_milestone_or_short_titles_not_flagged(self):
        board = {"tasks": [task("T-1", "Exodus pacing window on Easy", ms="M16")]}
        new = task("T-2", "Exodus pacing window on Easy", ms="M17")
        board["tasks"].append(new)
        self.assertIsNone(self.ns["similar_open_task"](board, new))


class GateTest(unittest.TestCase):
    def setUp(self):
        self.ns = load()[0]

    def test_gate_titles(self):
        g = self.ns["is_gate"]
        for t in ("M17 regression QA: re-verify every finding", "Chore: verified Windows export v2.1.0 + README",
                  "M17 final report: milestones/M17.md", "M5 playtest"):
            self.assertTrue(g({"title": t}), t)
        for t in ("Fix: release exe accepts --scenario (A6-002)", "M17 audit 7b: UI review", "Balance bot: staff"):
            self.assertFalse(g({"title": t}), t)
        self.assertTrue(g({"title": "Anything", "gate": True}))

    def test_fix_is_added_to_unstarted_gates_in_its_milestone(self):
        board = {"tasks": [task("T-313", "M17 regression QA", status="backlog", typ="qa"),
                           task("T-314", "Chore: verified Windows export v2.1.0", status="backlog", deps=["T-313"]),
                           task("T-300", "M16 regression QA", ms="M16", status="backlog"),
                           task("T-299", "M17 export dry run", status="done")]}
        fix = task("T-396", "Fix R17-001: placement strip keeps stale box")
        board["tasks"].append(fix)
        self.assertEqual(self.ns["auto_gate"](board, fix), ["T-313", "T-314"])
        self.assertIn("T-396", board["tasks"][0]["depends_on"])
        self.assertNotIn("T-396", board["tasks"][2]["depends_on"])  # other milestone
        self.assertNotIn("T-396", board["tasks"][3]["depends_on"])  # already done

    def test_no_cycle_when_the_fix_depends_on_the_gate(self):
        board = {"tasks": [task("T-313", "M17 regression QA", status="in_progress"),
                           task("T-314", "Chore: Windows export", status="backlog", deps=["T-313"]),
                           task("T-315", "M17 final report", status="backlog", deps=["T-314"])]}
        fix = task("T-398", "Fix: something QA found", deps=["T-314"])
        board["tasks"].append(fix)
        self.assertEqual(self.ns["auto_gate"](board, fix), ["T-315"])

    def test_non_fix_tasks_and_opt_out(self):
        board = {"tasks": [task("T-313", "M17 regression QA", status="backlog")]}
        feat = task("T-400", "Add a new victory path")
        board["tasks"].append(feat)
        self.assertEqual(self.ns["auto_gate"](board, feat), [])
        self.ns["CONFIG"]["auto_gate"] = False
        fix = task("T-401", "Fix: crash")
        board["tasks"].append(fix)
        self.assertEqual(self.ns["auto_gate"](board, fix), [])


class BudgetTest(unittest.TestCase):
    def setUp(self):
        self.ns = load()[0]

    def test_measurement_titles(self):
        m = self.ns["is_measurement"]
        for t in ("Balance bot: Signal operator stays staffed", "Fortress pacing re-measure with the T-317 bot",
                  "M15 60-sec day re-trial", "56-min soak test", "Win rates on Hard"):
            self.assertTrue(m({"title": t, "type": "code"}), t)
        self.assertFalse(m({"title": "Fix: gold balance label overlaps", "type": "asset"}))
        self.assertFalse(m({"title": "Add the radio tower", "type": "code", "description": "bot balance"}))

    def test_budget_added_once(self):
        t = task("T-1", "Balance bot: keep the operator staffed")
        self.assertTrue(self.ns["add_run_budget"](t))
        self.assertIn("Run budget", t["acceptance"][-1])
        self.assertFalse(self.ns["add_run_budget"](t))
        t2 = task("T-2", "Soak test")
        t2["description"] = "Run at most 10 games across seeds."
        self.assertFalse(self.ns["add_run_budget"](t2))


class EtaTest(unittest.TestCase):
    def setUp(self):
        self.ns = load()[0]

    def test_eta_from_recent_pace(self):
        at = dt.datetime(2026, 11, 17, 12, 0, 0)
        lines = [f"2026-11-17 {h:02d}:00:00  DONE T-{h:03d} (attempt 1, lane A)" for h in range(2, 12)]
        board = {"milestones_complete": ["M16"],
                 "tasks": [task(f"T-5{i}", "x", status="ready") for i in range(5)]
                 + [task("T-9", "old", ms="M16", status="ready")]}
        s = self.ns["eta_summary"](board, lines, at=at)
        self.assertIn("5 tasks (M17: 5)", s)
        self.assertIn("1.0 tasks/h", s)
        self.assertIn("~5.0 h", s)

    def test_unknown_and_empty(self):
        self.assertIn("unknown", self.ns["eta_summary"]({"tasks": [task("T-1", "x")]}, []))
        self.assertIn("nothing", self.ns["eta_summary"]({"tasks": [task("T-1", "x", status="done")]}, []))


class DecisionTest(unittest.TestCase):
    ITEM = {"id": "D-4", "status": "open", "options": [{"key": "A", "label": "Accept 47 min"},
                                                       {"key": "B", "label": "Shorten to night 18"}]}

    def setUp(self):
        self.ns = load()[0]

    def parse(self, text, items=None):
        return self.ns["parse_answer"](text, items or {"D-4": dict(self.ITEM)})

    def test_parse_answers(self):
        self.assertEqual(self.parse("D-4 B"), ("D-4", "B", ""))
        self.assertEqual(self.parse("d-4: b"), ("D-4", "B", ""))
        self.assertEqual(self.parse("D-4 b, but keep night 20 for Hard"), ("D-4", "B", "but keep night 20 for Hard"))
        self.assertEqual(self.parse("D-4 Accept 47 min"), ("D-4", "A", ""))
        self.assertEqual(self.parse("D-4 A Accept 47 min"), ("D-4", "A", ""))
        self.assertEqual(self.parse("D-4 keep night 20"), ("D-4", None, "keep night 20"))
        self.assertEqual(self.parse("a shorter run please"), ("D-4", None, "a shorter run please"))
        self.assertEqual(self.parse("B"), ("D-4", "B", ""))  # one open decision: the id may be left out

    def test_parse_rejects(self):
        self.assertIsNone(self.parse("D-5 A"))
        self.assertIsNone(self.parse("D-4"))
        closed = dict(self.ITEM, status="answered")
        self.assertIsNone(self.parse("D-4 A", {"D-4": closed}))
        two = {"D-4": dict(self.ITEM), "D-5": dict(self.ITEM, id="D-5")}
        self.assertIsNone(self.parse("A", two))  # ambiguous without an id

    def test_normalize(self):
        n = self.ns["normalize_decision"]
        self.assertIsNone(n({"question": "x", "options": ["only one"]}))
        self.assertIsNone(n({"options": ["a", "b"]}))
        d = n({"question": "Cure runs 47 min", "options": ["Accept", {"label": "Shorten"}], "default": "shorten",
               "default_after_hours": "12", "blocks": ["T-1", 5]})
        self.assertEqual([o["key"] for o in d["options"]], ["A", "B"])
        self.assertEqual(d["default"], "B")
        self.assertEqual(d["default_after_hours"], 12.0)
        self.assertEqual(d["blocks"], ["T-1"])
        self.assertIsNone(n({"question": "q", "options": ["a", "b"], "default_after_hours": 3})["default_after_hours"])

    def test_decision_timeout_uses_shortest_positive_limit(self):
        timeout = self.ns["decision_timeout_hours"]
        self.assertIsNone(timeout({}))
        self.assertEqual(timeout({"default_after_hours": 12}), 12)
        self.ns["CONFIG"]["decision_default_after_hours"] = 6
        self.assertEqual(timeout({"default_after_hours": 12}), 6)
        self.assertEqual(timeout({"default_after_hours": 2}), 2)
        self.assertEqual(timeout({"default_after_hours": 0}), 6)

    def test_payload_has_buttons_that_answer(self):
        item = dict(self.ITEM, question="Cure runs 47 min", default="A", default_after_hours=12, blocks=["T-9"],
                    options=self.ITEM["options"] + [{"key": "C", "label": "Cut Hard"}, {"key": "D", "label": "x"}])
        p = self.ns["decision_payload"](item, "alerts", "answers", "https://ntfy.sh", "Game", token="tok")
        self.assertEqual(p["topic"], "alerts")
        self.assertEqual(len(p["actions"]), 3)
        a = p["actions"][1]
        self.assertEqual((a["url"], a["method"], a["body"]), ("https://ntfy.sh/answers", "POST", "D-4 B"))
        self.assertEqual(a["headers"]["Authorization"], "Bearer tok")
        self.assertEqual(self.parse(a["body"]), ("D-4", "B", ""))
        self.assertIn("D: x", p["message"])
        self.assertIn("(recommended)", p["message"])
        self.assertIn("T-9", p["message"])
        self.assertEqual(p["priority"], 5)


class DecisionFlowTest(unittest.TestCase):
    def test_ask_hold_answer_release(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            ns, events, sent, notes = load(tmp)
            (tmp / "project" / "OWNER_REQUESTS.md").write_text("# Owner Requests\n\n## Open\n\n(none)\n\n## Handled\n\n- old\n",
                                                                 encoding="utf-8")
            spec = {"question": "Cure runs 47 min. Accept?", "options": ["Accept", "Shorten"], "blocks": ["T-2"]}
            did = ns["open_decision"](spec, "plan")
            self.assertEqual(did, "D-1")
            self.assertEqual(ns["open_decision"](dict(spec, blocks=["T-3"]), "plan"), "D-1")  # asked once
            self.assertEqual(sent, ["D-1"])
            board = {"tasks": [task("T-1", "a"), task("T-2", "b"), task("T-3", "c")]}
            self.assertEqual([t["id"] for t in ns["pickable"](board)], ["T-1"])
            self.assertFalse(ns["handle_reply"]("D-9 A", "phone"))
            self.assertTrue(ns["handle_reply"]("D-1 B", "phone"))
            self.assertFalse(ns["handle_reply"]("D-1 A", "phone"))  # a late second tap is ignored
            self.assertEqual([t["id"] for t in ns["pickable"](board)], ["T-1", "T-2", "T-3"])
            req = (tmp / "project" / "OWNER_REQUESTS.md").read_text(encoding="utf-8")
            self.assertIn("Decision D-1 answered (phone)", req)
            self.assertLess(req.index("Decision D-1"), req.index("## Handled"))
            self.assertNotIn("(none)", req)
            self.assertIn("**D-1**", (tmp / "project" / "decisions.md").read_text(encoding="utf-8"))
            self.assertTrue((tmp / "project" / "PLAN_NOW").exists())
            self.assertTrue(ns["_state"]["wake"])
            self.assertEqual(ns["load_decisions"]()["items"]["D-1"]["answer_label"], "Shorten")
            self.assertTrue(any("answered via phone" in e for e in events))


if __name__ == "__main__":
    unittest.main()
