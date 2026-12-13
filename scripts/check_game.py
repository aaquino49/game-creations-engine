"""Local Godot checks with explicit evidence. No agent processes are involved."""
import json
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path


def verify(label, output, code, shot=None):
    if code != 0:
        return f"exit code {code}"
    if re.search(r"SCRIPT ERROR|Parse Error", output):
        return "script error"
    if label == "tests":
        # The test suite deliberately exercises push_error paths.
        results = re.findall(r"^TESTS: (\d+) passed, (\d+) failed\s*$", output, re.M)
        if len(results) != 1 or int(results[0][0]) == 0 or int(results[0][1]):
            return "missing, empty or failing TESTS summary"
    elif re.search(r"^\s*ERROR:", output, re.M):
        return "engine error"
    if shot is not None:
        if not shot.is_file():
            return "missing screenshot"
        with shot.open("rb") as f:
            header = f.read(24)
            if (not header.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
                    or len(header) != 24 or not all(int.from_bytes(header[i:i+4],"big") for i in (16,20))):
                return "invalid PNG header"
            f.seek(-12, 2)
            if f.read() != b"\x00\x00\x00\x00IEND\xaeB\x60\x82":
                return "incomplete PNG"
    return ""


def run_checks(project, fast=False, scenarios=None, output=None):
    try:
        cfg = json.loads((project / "orchestrator/config.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cfg = {}
    godot = cfg.get("godot") or "godot"
    if godot == "godot" and shutil.which("godot_console"):
        godot = "godot_console"
    if not shutil.which(godot):
        print(f"godot ({godot}): FAIL\ncommand: {godot} --version\nExecutable unavailable")
        return False
    scenes = list(dict.fromkeys(scenarios or ([] if fast else ["default"])))
    if any(not re.fullmatch(r"[a-zA-Z0-9_-]+", name) for name in scenes):
        print("FAIL: scenario names may contain letters, numbers, hyphens and underscores")
        return False
    print(f"godot ({godot}): OK")
    with tempfile.TemporaryDirectory(prefix="gce-check-") as tmp:
        try:
            folder = Path(tmp)
            if output is not None:
                folder = Path(output).resolve()
                folder.mkdir(parents=True, exist_ok=False)
                print(f"Check report: {folder}")
            return perform(project, godot, fast, scenes, folder)
        except OSError as exc:
            print(f"Checks: FAIL ({exc})")
            return False


def perform(project, godot, fast, scenes, folder):
    game = str(project / "game")
    headless = [godot, "--headless", "--path", game]
    checks = [
        ("import", headless + ["--import"], None),
        ("tests", headless + ["--script", "res://tests/run_tests.gd"], None),
        ("smoke", headless + ["--", "--quit-frames=300"], None),
    ]
    for name in scenes:
        flags = ["--", "--scenario=" + name]
        shot = None if fast else folder / f"scene-{name}.png"
        if shot:
            cmd = [godot, "--path", game, "--resolution", "1280x720"] + flags + [f"--screenshot={shot}", "--frames=60"]
        else:
            cmd = headless + flags + ["--quit-frames=60"]
        checks.append(("scene-" + name, cmd, shot))

    report = {"passed": False, "checks": []}
    for label, cmd, shot in checks:
        start = time.monotonic()
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                                    errors="replace", timeout=300, cwd=project)
            log = (result.stdout or "") + "\n" + (result.stderr or "")
            error = verify(label, log, result.returncode, shot)
            if label.startswith("scene-") and not error and f"scenario '{label[6:]}' applied" not in log:
                error = "scenario did not confirm setup"
        except (OSError, subprocess.TimeoutExpired) as exc:
            log, error = str(exc), "engine execution failed"
        entry = {"name": label, "seconds": round(time.monotonic()-start, 3), "passed": not error}
        if error:
            entry["error"] = error
        if shot and not error:
            entry["screenshot"] = shot.name
        if label == "tests":
            entry["summary"] = next((s for s in log.splitlines() if s.startswith("TESTS:")), "")
        report["checks"].append(entry)
        (folder / f"{label}.log").write_text(log, encoding="utf-8")
        if error:
            print(f"{label}: FAIL ({error})\ncommand: {subprocess.list2cmdline(cmd)}")
            print("\n".join(log.splitlines()[-20:]))
            break
        print(f"{label}: OK", entry.get("summary", ""))
    else:
        report["passed"] = True
    (folder / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report["passed"]

