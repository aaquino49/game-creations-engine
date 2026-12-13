"""Local playtest evidence and content-addressed Windows build records."""
import datetime as dt
import hashlib
import json
import re
import subprocess
import uuid


def read_object(path):
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
        return value if isinstance(value, dict) else {}
    except (ValueError, OSError):
        return {}


def evidence(root, task):
    """Only the board's current attempt can substantiate a criterion."""
    number = task.get("attempts", 0)
    if not isinstance(number, int) or number < 1:
        number = 0
    tid = task["id"]
    folder = root / "project" / "runs" / tid / f"a{number}"
    qa, checks, shot = {}, {}, None
    if number and re.fullmatch(r"T-\d+", tid) and folder.resolve().is_relative_to(root.resolve()):
        qa = read_object(folder / "qa.json")
        label = "qa" if qa or (folder / "checks_qa.json").exists() or (folder / "qa.json").exists() else "work"
        checks = read_object(folder / f"checks_{label}.json")
        image = folder / f"screenshot_{label}.png"
        if (image.is_file() and not image.is_symlink() and image.stat().st_size
                and checks.get("screenshot") in (image.relative_to(root).as_posix(), image.resolve().as_posix())):
            shot = image.relative_to(root).as_posix()
    scenario = task.get("scenario") or "default"
    current = checks.get("scenario") == scenario
    result = "missing"
    if checks.get("passed") is False:
        result = "fail"
    elif current and checks.get("passed") is True:
        result = "pass"
    elif checks:
        result = "unverified"
    rows = []
    entries = qa.get("criteria")
    for criterion in task.get("acceptance") or []:
        matches = [r for r in entries if isinstance(r, dict) and r.get("criterion") == criterion] if isinstance(entries, list) else []
        row = matches[0] if len(matches) == 1 else {}
        note = row.get("evidence")
        note = note.strip()[:2000] if isinstance(note, str) else ""
        status = row.get("result")
        if status not in ("pass", "fail") or (status == "pass" and (not note or not current)):
            status = "untested"
        rows.append({"result": status, "evidence": note})
    required = task.get("type") == "code" and not task.get("skip_qa")
    for entry in reversed(task.get("history") or []):
        if isinstance(entry, dict) and entry.get("attempt") == number:
            if entry.get("qa_required") is False:
                required = False
            break
    return {"attempt": number, "scenario": scenario, "checks": result, "criteria": rows,
            "qa_required": required, "screenshot_hash": checks.get("screenshot_sha256"),
            "shot": shot if current else None, "tests": str(checks.get("tests_summary") or "")[:160],
            "qa": qa.get("verdict") if qa.get("verdict") in ("pass", "fail") else "missing"}


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def fingerprint(root, name):
    directory = root / "builds"
    if (not isinstance(name, str) or not re.fullmatch(r"[\w][\w .()-]*\.exe", name, re.I)
            or directory.resolve() != root.resolve() / "builds"):
        raise ValueError("Use an executable filename directly inside builds/")
    exe = directory / name
    parts = {}
    for path in (exe, exe.with_suffix(".pck")):
        if path.is_symlink() or path.resolve().parent != directory.resolve():
            raise ValueError("Linked build artifacts are unsupported")
        if path != exe and not path.exists():
            continue
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(f"Missing or empty artifact {path.name}")
        parts[path.name] = digest(path)
    return parts


def revision(root):
    def git(*args):
        return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True,
                              check=True, timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.strip()
    try:
        commit = git("rev-parse", "HEAD")
        tree = git("rev-parse", "HEAD:game")
        dirty = bool(git("status", "--porcelain", "--untracked-files=all", "--", "game"))
        return commit, "" if dirty else tree
    except (OSError, subprocess.SubprocessError):
        return "", ""


def history_dir(root):
    path = root / "project" / ".gce" / "builds"
    if path.resolve() != root.resolve() / "project" / ".gce" / "builds":
        raise ValueError("Linked build history is unsupported")
    return path


def append_event(root, data):
    directory = history_dir(root)
    directory.mkdir(parents=True, exist_ok=True)
    data["at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="microseconds")
    path = directory / (uuid.uuid4().hex + ".json")
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temp.replace(path)


def record(root, name):
    parts = fingerprint(root, name)
    commit, tree = revision(root)
    build = {"id": uuid.uuid4().hex[:12], "name": name, "files": parts, "revision": commit,
             "tree": tree, "platform": "Windows", "bytes": sum((root / "builds" / p).stat().st_size for p in parts)}
    append_event(root, build)
    return build


def history(root):
    builds, tests = [], {}
    for path in history_dir(root).glob("*.json"):
        if path.is_symlink():
            raise ValueError("Invalid build history")
        data = read_object(path)
        if not isinstance(data.get("at"), str) or not re.fullmatch("[a-f0-9]{12}", str(data.get("id", ""))):
            raise ValueError("Unreadable build history")
        if "result" in data:
            tests.setdefault(data["id"], []).append(data)
        else:
            builds.append(data)
    for b in builds:
        b["tests"] = sorted(tests.get(b["id"], []), key=lambda t: t["at"], reverse=True)
    return sorted(builds, key=lambda b: b["at"], reverse=True)


def verified_exe(root, build):
    if fingerprint(root, build["name"]) != build["files"]:
        raise ValueError("Build files changed since recording")
    return root / "builds" / build["name"]


def select_build(root, bid):
    for build in history(root):
        if build["id"] == bid:
            return build
    raise ValueError("Unknown build ID")


def playtest(root, bid, result, scenario, note, task=None, criterion=None):
    build = select_build(root, bid)
    verified_exe(root, build)
    if result not in ("pass", "fail") or not scenario.strip() or not note.strip():
        raise ValueError("Provide a result, scenario and observations")
    event = {"id": bid, "result": result, "scenario": scenario.strip(), "note": note.strip()}
    if task is not None or criterion is not None:
        tasks = read_object(root / "project/board.json").get("tasks", [])
        item = next((t for t in tasks if isinstance(t, dict) and t.get("id") == task), None)
        criteria = item.get("acceptance") if item else None
        if not isinstance(criteria, list) or not criterion or not 1 <= criterion <= len(criteria):
            raise ValueError("Provide --task T-N and a valid --criterion number starting at 1")
        event.update(task=task, criterion=criteria[criterion - 1], attempt=item.get("attempts", 0))
    append_event(root, event)


def linked_tests(root, task):
    """Show only playtests explicitly linked to this task revision."""
    try:
        records = history(root)
    except (ValueError, KeyError, OSError, TypeError):
        return []
    return [{"build": b["id"], "name": b["name"], **test} for b in records for test in b["tests"]
            if test.get("task") == task["id"] and test.get("attempt") == task.get("attempts", 0)
            and test.get("criterion") in (task.get("acceptance") or [])]


def checklist(root, bid=None, demo=None):
    project = root / "project"
    items = []
    def check(label, passed, detail, tasks=None):
        items.append({"label": label, "ok": bool(passed), "detail": detail, "tasks": tasks or []})

    board = demo if demo is not None else read_object(project / "board.json")
    tasks = board.get("tasks")
    if not isinstance(tasks, list) or any(not isinstance(t, dict) or not re.fullmatch(r"T-\d+", str(t.get("id"))) for t in tasks):
        raise ValueError("Board unavailable or malformed")
    if len({t["id"] for t in tasks}) != len(tasks):
        raise ValueError("Duplicate task IDs")
    tasks = [t for t in tasks if t.get("status") != "dropped"]
    unfinished = [t["id"] for t in tasks if t.get("status") != "done"]
    check("Project tasks", tasks and not unfinished, f"{len(tasks)-len(unfinished)} of {len(tasks)} complete", unfinished)
    if demo is not None:
        check("Demo workspace", False, "Open a game project to review real builds and test evidence.")
        return {"ready": False, "checks": items, "builds": [], "selected": None}

    decisions = project / "decisions_open.json"
    data = read_object(decisions).get("items") if decisions.exists() else {}
    if not isinstance(data, dict) or any(not isinstance(v, dict) or v.get("status") not in
                                        ("open", "answered", "cancelled") for v in data.values()):
        check("Owner decisions", False, "Cannot verify decision records")
    else:
        pending = [key for key, v in data.items() if v["status"] == "open"]
        check("Owner decisions", not pending, ", ".join(pending) or "No open decisions")
    approvals = [p.stem for p in (project / "approvals").glob("T-*.json") if not p.name.endswith(".decision.json")]
    check("Approvals", not approvals, f"{len(approvals)} awaiting resolution", approvals)

    gaps, failures = [], []
    for task in tasks:
        if task.get("status") != "done":
            continue
        proof = evidence(root, task)
        if (proof["checks"] != "pass" or not proof["shot"]
                or digest(root / proof["shot"]) != proof["screenshot_hash"]):
            failures.append(task["id"])
        if (proof["qa"] == "fail" or any(row["result"] == "fail" for row in proof["criteria"])
                or (proof["qa_required"] and
                    (proof["qa"] != "pass" or not proof["criteria"] or
                     any(row["result"] != "pass" for row in proof["criteria"])))):
            gaps.append(task["id"])
    check("Automated checks", not failures, f"{len(failures)} completed tasks with failed or missing checks or captures", failures)
    check("Acceptance evidence", not gaps, f"{len(gaps)} completed tasks need QA review", gaps)

    builds = history(root)
    selected = next((b for b in builds if b["id"] == bid), None) if bid else next(iter(builds), None)
    if bid and not selected:
        raise ValueError("Unknown build ID")
    if not selected:
        check("Recorded build", False, "Record a Windows export with gce builds --record NAME.exe")
    else:
        try:
            verified_exe(root, selected)
            check("Build contents", True, "File hashes match the record")
        except (ValueError, OSError):
            check("Build contents", False, "Build missing or changed since recording")
        _, tree = revision(root)
        fresh = tree and selected["tree"] == tree
        check("Game revision", fresh, "Matches recorded game files" if fresh else "Changed, uncommitted or unknown game revision")
        latest = {}
        indexed = {t["id"]: t for t in tasks}
        for test in selected["tests"]:
            key = (test["scenario"], test.get("task"), test.get("criterion"))
            latest.setdefault(key, test)
        failed = []
        for (scenario, tid, criterion), test in latest.items():
            task = indexed.get(tid, {})
            stale = tid and (task.get("attempts", 0) != test.get("attempt") or
                             criterion not in (task.get("acceptance") or []))
            if stale or test["result"] != "pass" or not test.get("note"):
                failed.append(" · ".join(filter(None, [scenario, tid, criterion])))
        check("Build playtests", latest and not failed, "Needs review · " + ", ".join(failed) if failed else
              f"{len(latest)} playtests passed" if latest else "No playtest for this build")
    return {"ready": all(item["ok"] for item in items), "checks": items, "builds": builds,
            "selected": selected["id"] if selected else None}

