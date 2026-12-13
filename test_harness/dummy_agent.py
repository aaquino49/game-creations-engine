"""Dummy agent for orchestrator tests: does each step instantly-ish and writes the JSON the prompt asks for."""
import json
import os
import random
import re
import sys
import time
from pathlib import Path


def slow_factor() -> float:
    """Float multiplier for sleeps from DUMMY_AGENT_SLOW (default 1). Invalid values fall back to 1."""
    try:
        v = float(os.environ.get("DUMMY_AGENT_SLOW", "1"))
    except (TypeError, ValueError):
        return 1.0
    if v <= 0 or v != v:  # non-positive or NaN: ignore
        return 1.0
    return v


def main(argv: list[str] | None = None) -> int:
    slow = slow_factor()
    msg = (argv or sys.argv)[-1]
    m = re.search(r"Read the file (\S+) and carry out", msg)
    prompt_path = Path(m.group(1))
    if not prompt_path.is_absolute():
        prompt_path = Path.cwd() / prompt_path
    text = prompt_path.read_text(encoding="utf-8")
    out = re.findall(r"to: `([^`]+\.json)`", text)[-1]
    out_path = Path(out) if Path(out).is_absolute() else Path.cwd() / out
    step = re.match(r"# (\w+) step", text).group(1)
    tid = (re.search(r"- ID: (T-\d+)", text) or [None, None])[1]

    if step == "WORK":
        time.sleep(random.uniform(3, 6) * slow)
        f = Path.cwd() / "game" / "scripts" / "sim" / "dummy" / f"{tid}.gd"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(f"# {tid} written in {Path.cwd().name} pid {os.getpid()}\n", encoding="utf-8")
        shared = re.search(r"game/scripts/sim/dummy/(shared\.gd)", text)
        if shared:
            sf = f.parent / "shared.gd"
            sf.write_text((sf.read_text(encoding="utf-8") if sf.exists() else "") + f"# {tid}\n", encoding="utf-8")
        result = {"status": "done", "summary": f"dummy work for {tid} in {Path.cwd()}", "files_changed": [str(f)],
                  "notes_for_qa": ""}
    elif step == "QA":
        time.sleep(1 * slow)
        result = {"verdict": "pass", "summary": "dummy qa", "issues": [], "tests_added": [], "out_of_scope_bugs": []}
    elif step == "REVIEW":
        time.sleep(1 * slow)
        result = {"verdict": "approve", "summary": f"dummy approve {tid}", "feedback": "", "new_tasks": []}
    elif step == "PLAN":
        if "## Kickoff: turn project/KICKOFF.md into the game plan" in text:
            time.sleep(2 * slow)
            proj = Path.cwd() / "project"
            proj.mkdir(parents=True, exist_ok=True)
            (proj / "GDD.md").write_text("# Dummy Game: Game Design Document\n\nDummy kickoff GDD.\n", encoding="utf-8")
            (proj / "ART_GUIDE.md").write_text("# Art and Audio Guide\n\nDummy kickoff art guide.\n", encoding="utf-8")
            new_tasks = []
            for i in range(1, 7):
                new_tasks.append({"title": f"Dummy kickoff task {i}", "milestone": "M1", "type": "code",
                                  "owner": "coder", "priority": 3, "depends_on": [],
                                  "description": f"dummy kickoff task {i}", "acceptance": ["works"],
                                  "scenario": "default", "skip_qa": False})
            result = {"summary": "dummy kickoff plan", "promote": ["T-001", "T-002", "T-003"],
                      "new_tasks": new_tasks, "update_tasks": [], "milestone_complete": None,
                      "project_complete": False}
        else:
            time.sleep(25 * slow)  # long enough to prove lane A keeps working meanwhile
            result = {"summary": "dummy plan", "promote": [], "new_tasks": [], "update_tasks": [], "milestone_complete": None,
                      "project_complete": False}
    else:
        result = {"status": "done", "summary": "dummy"}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result), encoding="utf-8")
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
