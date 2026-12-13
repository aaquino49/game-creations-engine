#!/usr/bin/env python3
"""Demo studio: watch a real orchestrator run with dummy agents and a fake Godot.

No accounts, no models, no Godot install. Builds a throwaway project with a
realistic demo board, runs the orchestrator on it and opens The Office (read-only)
so you can watch lanes, QA and the planner work.

  python ops/demo_studio.py                    # 15 min demo, 24 tasks, opens The Office
  python ops/demo_studio.py --minutes 5 --tasks 12 --slow 1 --port 8791 --keep
  python ops/demo_studio.py --dry-run          # print the commands it would run

On Ctrl+C or when the time is up: touch project/STOP, wait up to 60 s for the
orchestrator, stop the Office server, delete the base dir (unless --keep).
Never runs inside the engine repo or a real project.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

ENGINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ENGINE))
from test_harness.setup_test import prepare_harness  # noqa: E402

MARKER = ".gce_demo"  # written into --base so a later run knows the folder is safe to wipe


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--minutes", type=float, default=15, help="how long to run before stopping (default 15)")
    ap.add_argument("--tasks", type=int, default=24, help="demo board size (default 24)")
    ap.add_argument("--slow", type=float, default=4, help="DUMMY_AGENT_SLOW multiplier (default 4)")
    ap.add_argument("--port", type=int, default=8790, help="Office port (default 8790)")
    ap.add_argument("--base", default=str(Path.home() / "gce_demo"), help="throwaway dir (default ~/gce_demo)")
    ap.add_argument("--keep", action="store_true", help="keep the base dir afterwards for inspection")
    ap.add_argument("--no-browser", action="store_true", help="do not open a browser")
    ap.add_argument("--dry-run", action="store_true", help="print the commands it would run, then exit")
    ap.add_argument("--kickoff", action="store_true", help="demo the kickoff plan (KICKOFF.md + empty board)")
    return ap.parse_args(argv)


def rmtree(p: Path) -> None:
    if p.exists():
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "rmdir", "/s", "/q", str(p)], capture_output=True)
        else:
            import shutil
            shutil.rmtree(p, ignore_errors=True)


def base_is_safe(base: Path) -> str | None:
    """None when the base dir is safe to wipe; otherwise the reason it is refused."""
    try:
        b = base.expanduser().resolve()
    except OSError:
        return f"cannot resolve --base {base}"
    try:
        eng = ENGINE.resolve()
    except OSError:
        eng = ENGINE
    if b == eng:
        return "refusing to run inside the engine repo (pick a --base outside it)"
    if eng in b.parents:
        return "refusing to run inside the engine repo (pick a --base outside it)"
    if b in eng.parents:
        # base is an ancestor of the engine (e.g. the home folder): wiping it would delete real work
        return f"refusing to wipe {b} (it contains the engine repo)"
    if b == Path.home().expanduser().resolve():
        return "refusing to wipe your home folder (use the default ~/gce_demo)"
    if (b / "project" / "board.json").is_file() and (b / "orchestrator" / "config.json").is_file():
        return f"refusing to wipe {b} (it looks like a real project: project/board.json exists)"
    # Only ever wipe a folder this script made: missing, empty, or carrying our marker file.
    if b.is_file() or (b.is_dir() and any(b.iterdir()) and not (b / MARKER).is_file()):
        return f"refusing to wipe {b}: it isn't empty and wasn't made by demo_studio (pick a new --base)"
    return None


def wait_for_state(port: int, timeout: float = 20.0) -> bool:
    import urllib.request
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/state", timeout=2) as r:
                if r.status == 200:
                    return True
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.3)
    return False


def main(argv: list[str] | None = None) -> int:
    a = parse_args(argv)
    base = Path(a.base).expanduser()
    if a.minutes <= 0:
        print("--minutes must be positive")
        return 2
    if a.tasks <= 0:
        print("--tasks must be positive")
        return 2

    orch_cmd = [sys.executable, str(base / "clone" / "orchestrator" / "orchestrator.py")]
    server_cmd = [sys.executable, str(ENGINE / "template" / "office" / "server.py"),
                  "--project", str(base / "clone"), "--port", str(a.port), "--no-browser"]
    if a.dry_run:
        print(f"would scaffold a fresh project under {base} with --tasks {a.tasks} --titles demo")
        print(f"would set DUMMY_AGENT_SLOW={a.slow}")
        print("would run: " + " ".join(orch_cmd) + f"  (cwd {base / 'clone'})")
        print("would run: " + " ".join(server_cmd))
        print(f"would open http://localhost:{a.port}/ and http://localhost:{a.port}/themes/?view=robots")
        return 0

    reason = base_is_safe(base)
    if reason:
        print(reason)
        return 2
    rmtree(base)
    base.mkdir(parents=True)
    (base / MARKER).write_text("made by ops/demo_studio.py; safe to delete\n", encoding="utf-8")

    _src, clone = prepare_harness(base, tasks=a.tasks, titles="demo", kickoff=a.kickoff)
    if not (clone / "project" / "board.json").is_file():
        print("FAIL: harness clone was not built")
        return 1

    env = dict(os.environ, DUMMY_AGENT_SLOW=str(a.slow))
    orch = subprocess.Popen(orch_cmd, cwd=clone, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    server = subprocess.Popen(server_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    office_url = f"http://localhost:{a.port}/"
    themes_url = f"http://localhost:{a.port}/themes/?view=robots"
    wait_for_state(a.port)
    print(f"The Office is open at {office_url}")
    print(f"Themed views at {themes_url}")
    print(f"Demo board: {a.tasks} tasks, running {a.minutes:g} min (Ctrl+C stops early).")
    if not a.no_browser:
        try:
            webbrowser.open(office_url)
        except Exception:  # noqa: BLE001 -- a missing browser must not kill the demo
            pass

    rc = 0
    try:
        orch.wait(timeout=a.minutes * 60)
    except subprocess.TimeoutExpired:
        pass
    except KeyboardInterrupt:
        print("\nStopping the demo...")
        rc = 130
    finally:
        try:
            (clone / "project" / "STOP").touch()
        except OSError:
            pass
        try:
            orch.wait(timeout=60)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            try:
                orch.kill()
            except Exception:  # noqa: BLE001
                pass
        try:
            server.terminate()
            server.wait(timeout=10)
        except Exception:  # noqa: BLE001
            try:
                server.kill()
            except Exception:  # noqa: BLE001
                pass
        if not a.keep:
            rmtree(base)
        else:
            print(f"Kept {base}")
    print("Demo finished.")
    return rc


if __name__ == "__main__":
    sys.exit(main())
