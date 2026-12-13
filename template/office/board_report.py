"""Read-only task analysis shared by the Office and gce report."""
from collections import Counter, defaultdict
from graphlib import CycleError, TopologicalSorter
import re


def summarize(tasks):
    by_id = {t["id"]: t for t in tasks}
    if len(by_id) != len(tasks) or not all(by_id):
        raise ValueError("Every task needs a unique, nonempty ID")
    counts = Counter()
    groups = defaultdict(Counter)
    waiting, missing, followers = {}, {}, defaultdict(list)
    ready, blocked, active = [], [], []
    finished = {"done", "dropped"}
    for tid, task in by_id.items():
        status = task["status"]
        counts[status] += 1
        groups[task.get("milestone") or ""][status] += 1
        if status in finished:
            continue
        for dep in dict.fromkeys(task.get("depends_on") or []):
            if dep not in by_id:
                missing.setdefault(tid, []).append(dep)
            elif by_id[dep]["status"] in finished:
                continue
            else:
                followers[dep].append(tid)
            waiting.setdefault(tid, []).append(dep)
        if status == "blocked":
            blocked.append(tid)
        elif status == "in_progress":
            active.append(tid)
        elif status == "ready" and tid not in waiting:
            ready.append(tid)

    # Return one concrete loop as a starting point, even on very deep boards.
    cycle = []
    try:
        TopologicalSorter(waiting).prepare()
    except CycleError as exc:
        cycle = exc.args[1]

    def order(tid):
        return (int(by_id[tid].get("priority") or 3), -len(followers.get(tid, [])), tid)

    def progress(stats):
        return {"total": sum(stats.values()) - stats["dropped"], "done": stats["done"],
                "blocked": stats["blocked"], "dropped": stats["dropped"]}

    milestones = sorted(groups, key=lambda m: (not m, int(re.sub(r"\D", "", m) or 0), m))
    return {**progress(counts), "counts": dict(counts),
            "milestones": [{"id": m, **progress(groups[m])} for m in milestones],
            "ready": sorted(ready, key=order), "blocked_tasks": sorted(blocked, key=order),
            "active": sorted(active, key=order), "waiting": waiting, "missing": missing,
            "cycle": cycle, "followers": dict(followers)}


def markdown(title, tasks, report):
    """Export only board metadata. No logs, environment or agent configuration."""
    def clean(value):
        return re.sub(r"([\\`*_{}\[\]<>#!|])", r"\\\1", " ".join(str(value).split()))

    names = {t["id"]: clean(t.get("title", "")) for t in tasks}
    lines = [f"# {clean(title)}", "", f"{report['done']} of {report['total']} tasks complete "
             f"({report['dropped']} dropped)", "", "## Milestones"]
    for m in report["milestones"]:
        lines.append(f"- {clean(m['id'] or 'Unassigned')} · {m['done']}/{m['total']} done · {m['blocked']} blocked")
    if report["cycle"]:
        lines.extend(["", "## Dependency cycle", " → ".join(map(clean, report["cycle"]))])
    for heading, key in [("Missing dependencies", "missing"), ("Blocked", "blocked_tasks"),
                         ("In progress", "active"), ("Ready with dependencies met", "ready"),
                         ("Waiting on dependencies", "waiting")]:
        lines.extend(["", "## " + heading])
        if not report[key]:
            lines.append("None")
        for tid in report[key]:
            deps = report[key][tid] if key in ("missing", "waiting") else []
            suffix = " · needs " + ", ".join(map(clean, deps)) if deps else ""
            lines.append(f"- {clean(tid)} {names[tid]}{suffix}")
    return "\n".join(lines) + "\n"
