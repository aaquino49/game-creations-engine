"""Build a throwaway clone of a studio repo wired to dummy agents, 3 lanes and a synthetic board.

  python setup_test.py <real repo> <orchestrator.py to test> <short base dir, e.g. C:/Users/me/studio_test>
  python setup_test.py <real repo> <orchestrator.py to test> <base> --tasks 24 --titles demo
  cd <base>/clone && python orchestrator/orchestrator.py      (create <base>/clone/project/STOP to end it)

Then check project/events.log: tasks spread across lanes A/B/C, a [background] PLAN, every lane merged, all
dummy files on main (git ls-files game/scripts/sim/dummy), no ERROR lines. (T-009/T-010 share a file: worktree lanes never take them together; lane A may, since it never idles, and the merge logic handles it.)
Never run the test orchestrator inside the real repo.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent

# Realistic demo board: (title, type). Mixed code/asset/qa, spread over M1-M3.
DEMO_TITLES: list[tuple[str, str]] = [
    ("Add player movement", "code"),
    ("Draw the title screen", "asset"),
    ("Save and load", "code"),
    ("Enemy patrol AI", "code"),
    ("Collect coins", "code"),
    ("Playtest movement feel", "qa"),
    ("Player attack combo", "code"),
    ("Draw the hero sprite", "asset"),
    ("HUD hearts display", "code"),
    ("Pause menu", "code"),
    ("Footstep sounds", "asset"),
    ("Full playthrough smoke test", "qa"),
    ("Slime enemy animation", "asset"),
    ("Chest and loot drops", "code"),
    ("Boss arena layout", "code"),
    ("Combat balance pass", "qa"),
    ("Dialogue box UI", "code"),
    ("Draw the forest tileset", "asset"),
    ("Day and night lighting", "code"),
    ("NPC wander behaviour", "code"),
    ("Shop and prices", "code"),
    ("Review all art for style match", "qa"),
    ("Minimap and quest markers", "code"),
    ("Draw the boss portrait", "asset"),
]

# A few links between earlier and later tasks (all point backwards, so the graph stays acyclic).
DEMO_DEPS: dict[int, list[int]] = {
    5: [1], 8: [2], 12: [6], 13: [9], 14: [4], 16: [6, 12],
    18: [8], 20: [4], 21: [14], 22: [16], 23: [19], 24: [18],
}


def make_tasks(n: int, titles: str = "default") -> list[dict]:
    """Board tasks: defaults reproduce the historic 10 dummy tasks exactly; --titles demo builds a realistic board."""
    tasks = []
    if titles == "demo":
        for i in range(1, n + 1):
            tid = f"T-{i:03d}"
            title, typ = DEMO_TITLES[(i - 1) % len(DEMO_TITLES)]
            if n != len(DEMO_TITLES):
                title = f"{title} ({i})" if n > len(DEMO_TITLES) else title
            milestone = "M1" if i <= n // 3 else "M2" if i <= 2 * n // 3 else "M3"
            if n <= 3:
                milestone = f"M{i}"
            owner = "coder" if typ == "code" else "qa_lead"
            files = [f"game/scripts/sim/dummy/{tid}.gd"]
            if i in (9, 10) and n >= 10:
                files.append("game/scripts/sim/dummy/shared.gd")
            tasks.append({"id": tid, "title": title, "milestone": milestone, "type": typ, "owner": owner,
                          "priority": 3, "depends_on": [f"T-{d:03d}" for d in DEMO_DEPS.get(i, []) if d < i and d >= 1],
                          "description": f"demo: {title.lower()}", "acceptance": ["works in game", "file exists"],
                          "scenario": "default", "skip_qa": False, "status": "ready", "attempts": 0, "history": [],
                          "source": "test"})
        return tasks
    for i in range(1, n + 1):
        tid = f"T-{i:03d}"
        files = [f"game/scripts/sim/dummy/{tid}.gd"]
        if i in (9, 10):  # these two name the same file: must never run at the same time
            files.append("game/scripts/sim/dummy/shared.gd")
        tasks.append({"id": tid, "title": f"Dummy task {i}", "milestone": "M1", "type": "code", "owner": "coder",
                      "priority": 3, "depends_on": [], "description": "dummy", "acceptance": ["file exists"],
                      "scenario": "default", "skip_qa": False, "status": "ready", "attempts": 0, "history": [],
                      "source": "test"})
    return tasks


def task_files(task: dict) -> list[str]:
    """Files a board task touches (mirrors make_tasks file naming for the brief)."""
    tid = task["id"]
    files = [f"game/scripts/sim/dummy/{tid}.gd"]
    if tid in ("T-009", "T-010"):
        files.append("game/scripts/sim/dummy/shared.gd")
    return files


def setup_clone(src: Path, new_orch: Path, base: Path, tasks: int = 10, titles: str = "default",
                kickoff: bool = False) -> Path:
    """Clone src to base/clone, wire dummy agents + fake Godot, write a synthetic board. Returns the clone path."""
    src, new_orch, base = Path(src), Path(new_orch), Path(base)
    base.mkdir(parents=True, exist_ok=True)
    t = base / "clone"
    for p in (t, base / "wt_B", base / "wt_C"):
        if p.exists():
            subprocess.run(["cmd", "/c", "rmdir", "/s", "/q", str(p)], capture_output=True)
    subprocess.run(["git", "clone", "-q", str(src), str(t)], check=True)
    subprocess.run(["git", "-C", str(t), "config", "user.email", "test@example.com"], check=True)
    subprocess.run(["git", "-C", str(t), "config", "user.name", "lane test"], check=True)
    shutil.copy2(new_orch, t / "orchestrator" / "orchestrator.py")
    (HERE / "fake_godot.cmd").write_text(f'@python "{HERE / "fake_godot.py"}" %*\r\n', encoding="utf-8")

    cfg = json.loads((t / "orchestrator" / "config.json").read_text(encoding="utf-8"))
    dummy = ["python", str(HERE / "dummy_agent.py"), "{prompt}"]
    for a in list(cfg["agents"]):
        cfg["agents"][a] = {"cmd": dummy}
    cfg.update(godot=str(HERE / "fake_godot.cmd"), handoff_at_percent={}, notify={}, plan_every_n_done=4,
               agent_timeout_minutes=5, lanes=[{"name": "B", "dir": str(base / "wt_B")}, {"name": "C", "dir": str(base / "wt_C")}])
    if kickoff:
        cfg["kickoff_review"] = False
    (t / "orchestrator" / "config.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")

    if kickoff:
        (t / "project" / "KICKOFF.md").write_text(
            "# KICKOFF: Engine Test\n\nPitch: Orchestrator self-test.\n\nTeam (preset): default\n\n"
            "Art: generated\n\nMode: new\n\n## Brief\n\nOrchestrator self-test.\n\n",
            encoding="utf-8")
        board_tasks = []
    else:
        board_tasks = make_tasks(tasks, titles)
    for task in board_tasks:
        tid = task["id"]
        files = task_files(task)
        (t / "project" / "tasks").mkdir(parents=True, exist_ok=True)
        (t / "project" / "tasks" / f"{tid}.md").write_text(
            f"# {tid}: {task['title']}\n\nFiles: {', '.join(files)}\n\n## Log\n", encoding="utf-8")
    if titles == "demo":  # milestone titles for The Office whiteboard
        (t / "project" / "milestones").mkdir(parents=True, exist_ok=True)
        for mid, name in (("M1", "Get the hero moving"), ("M2", "A world worth exploring"), ("M3", "Polish and ship")):
            (t / "project" / "milestones" / f"{mid}.md").write_text(f"# {mid}: {name}\n", encoding="utf-8")
    board = {"project": "test", "next_id": len(board_tasks) + 1, "tasks": board_tasks, "milestones_complete": [],
             "v1_complete": False, "project_complete": False}
    # A live project's KICKOFF.md must not send the synthetic task board
    # into owner review. Only the explicit kickoff test exercises that flow.
    if not kickoff:
        board["kickoff"] = "done"
    (t / "project" / "board.json").write_text(json.dumps(board, indent=2), encoding="utf-8")
    for f in ("events.log", "STATUS.md", "STOP", "RESTART"):
        (t / "project" / f).unlink(missing_ok=True)
    subprocess.run(["git", "-C", str(t), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(t), "commit", "-q", "-m", "test setup"], check=True)
    return t


def prepare_harness(base: Path, project: str | Path | None = None,
                    orchestrator: str | Path | None = None,
                    tasks: int = 10, titles: str = "default", kickoff: bool = False) -> tuple[Path, Path]:
    """Scaffold a fresh project (or use the given one) and build the harness clone. Returns (src, clone).

    This is the scaffold + harness prologue formerly inline in ops/test_orchestrator.py;
    both that script and ops/demo_studio.py share it so the two stay in step.
    """
    base = Path(base)
    if project:
        src = Path(project).resolve()
    else:  # scaffold a fresh project from the engine and commit it, so the test exercises the template itself
        src = base / "src"
        subprocess.run([sys.executable, str(ENGINE / "scripts" / "scaffold.py"), "--target", str(src), "--name",
                        "Engine Test", "--pitch", "Orchestrator self-test.", "--lane-root", str(base)],
                       check=True, capture_output=True)
        for cmd in (["git", "init", "-q", "-b", "main"], ["git", "add", "-A"],
                    ["git", "-c", "user.email=t@e", "-c", "user.name=t", "commit", "-q", "-m", "scaffold"]):
            subprocess.run(cmd, cwd=src, check=True, capture_output=True)
    orch = Path(orchestrator) if orchestrator else src / "orchestrator" / "orchestrator.py"
    clone = setup_clone(src, orch, base, tasks=tasks, titles=titles, kickoff=kickoff)
    return src, clone


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", help="real repo to clone")
    ap.add_argument("new_orch", help="orchestrator.py to test")
    ap.add_argument("base", nargs="?", default=str(HERE))
    ap.add_argument("--tasks", type=int, default=10, help="number of synthetic board tasks (default 10)")
    ap.add_argument("--titles", default="default", choices=["default", "demo"],
                    help="default keeps the historic Dummy task board; demo uses realistic game titles")
    ap.add_argument("--kickoff", action="store_true",
                    help="write a KICKOFF.md and an empty board instead of tasks, with kickoff_review false")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    a = parse_args(argv)
    clone = setup_clone(Path(a.src), Path(a.new_orch), Path(a.base), tasks=a.tasks, titles=a.titles,
                        kickoff=a.kickoff)
    print(clone)
    return 0


if __name__ == "__main__":
    sys.exit(main())
