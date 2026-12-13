#!/usr/bin/env python3
"""Pre-flight check before a project (or a heavy milestone) starts: decide fallbacks and capacity up front.

  python ops/preflight.py "C:/path/to/My Game"                 # config, notifications, capacity, engine version
  python ops/preflight.py "C:/path/to/My Game" --notify-test   # also send a test decision to your phone
  python ops/preflight.py "C:/path/to/My Game" --probe --e2e   # also probe every agent and run the engine e2e test

Zombie Siege lessons behind each check: audit fallbacks were decided mid-run (Gemini did shallow audits meanwhile),
Codex's weekly window ran out in the middle of the QA-heavy milestone, owner questions died with an interactive
session, and about 12 orchestrator fixes had to be made live instead of between projects.
Exit code 0 = no problems, 1 = warnings to look at.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parent.parent
# Functions a project's orchestrator should have once it is up to date with this engine.
MARKERS = ["def open_decision", "def auto_gate", "def eta_summary", "def add_run_budget", "def load_known_limits"]
ROLE_STEPS = {"quarterback": ["plan", "review", "work-design"], "qa": ["qa", "work-qa", "work-asset"]}


def load_config(project: Path) -> dict:
    cfg = json.loads((project / "orchestrator" / "config.json").read_text(encoding="utf-8"))
    local = project / "orchestrator" / "config.local.json"
    if local.exists():
        for k, v in json.loads(local.read_text(encoding="utf-8")).items():
            cfg[k] = {**cfg.get(k, {}), **v} if isinstance(v, dict) else v
    return cfg


def fallback_report(cfg: dict) -> list[str]:
    fb, paid = cfg.get("fallback") or {}, set(cfg.get("paid_agents") or [])
    roles = cfg.get("roles") or {}
    warn = []
    print("Fallbacks (decide these before the run, not during it):")
    for role, steps in ROLE_STEPS.items():
        agent = roles.get(role) or ("quarterback" if role == "quarterback" else "qa_lead")
        for step in steps:
            key = f"{agent}:{step}"
            if key in fb:
                chain, how = fb[key], "explicit"
            elif f"{agent}:*" in fb:
                chain, how = fb[f"{agent}:*"], f"from {agent}:*"
            else:
                chain, how = None, "undecided"
            if chain is None:
                warn.append(f"{key} has no fallback rule: decide now whether it waits or who covers it")
                print(f"  ! {key:28} undecided")
            elif not chain:
                print(f"  - {key:28} waits for {agent} (deliberate)")
            else:
                print(f"  - {key:28} -> {', '.join(c + (' (paid)' if c in paid else '') for c in chain)}  [{how}]")
    return warn


def notify_report(cfg: dict) -> list[str]:
    n = cfg.get("notify") or {}
    warn = []
    topic, reply = n.get("ntfy_topic") or "", n.get("reply_topic") or ""
    print("\nPhone alerts and decisions:")
    if not topic:
        warn.append("no ntfy_topic in orchestrator/config.local.json: no alerts, and decisions only via `gce decide`")
    else:
        print(f"  - alert topic set ({len(topic)} chars)")
        if len(topic) < 16:
            warn.append("the ntfy topic is short: anyone who guesses it can read alerts and answer decisions")
        if reply:
            print(f"  - reply topic set ({len(reply)} chars)")
        else:
            warn.append("no notify.reply_topic: answers use '<topic>-answers', which anyone who knows the alert "
                        "topic can guess. Add a random reply_topic to config.local.json")
    print(f"  - digest at {n.get('digest_hours', [8, 20])}, reminders every {n.get('decision_remind_hours', 4)} h, "
          f"quiet hours {n.get('quiet_hours', [23, 7])}")
    return warn


def capacity_report(project: Path) -> list[str]:
    """Codex usage from the project's own orchestrator code (it knows where the CLI logs it)."""
    print("\nCapacity:")
    try:
        spec = importlib.util.spec_from_file_location("_gce_orch", project / "orchestrator" / "orchestrator.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)  # import only: main() is guarded
        rl = mod.codex_usage() if hasattr(mod, "codex_usage") else None
    except Exception as e:  # noqa: BLE001
        print(f"  (could not read usage: {e!r})")
        return []
    warn = []
    if not rl:
        print("  - no recent Codex usage snapshot (fine if Codex hasn't run in the last 2 days)")
        return warn
    import datetime as dt
    if not any((rl.get(k) or {}).get("used_percent") is not None for k in ("primary", "secondary")):
        print("  - the latest Codex snapshot has no usage numbers (check https://chatgpt.com/codex/settings/usage)")
    for key, name in (("primary", "5-hour"), ("secondary", "weekly")):
        w = rl.get(key) or {}
        if w.get("used_percent") is None:
            continue
        resets = dt.datetime.fromtimestamp(int(w.get("resets_at") or 0))
        used = float(w["used_percent"])
        print(f"  - OpenAI/Codex {name} window: {used:.0f}% used, resets {resets:%a %b %d %H:%M}")
        if key == "secondary" and used >= 60 and resets > dt.datetime.now():
            warn.append(f"Codex's weekly window is {used:.0f}% used: schedule QA- or art-heavy milestones after "
                        f"{resets:%a %H:%M}, or decide their fallbacks now")
    return warn


def engine_report(project: Path) -> list[str]:
    text = (project / "orchestrator" / "orchestrator.py").read_text(encoding="utf-8")
    missing = [m.split()[1] for m in MARKERS if m not in text]
    version = (ENGINE / "VERSION").read_text(encoding="utf-8").strip() if (ENGINE / "VERSION").exists() else "?"
    print(f"\nEngine {version}: project orchestrator "
          + ("is current" if not missing else f"lacks {', '.join(missing)}"))
    return [f"the project's orchestrator predates this engine (missing {', '.join(missing)}): bring it up to date "
            f"between projects, not mid-run"] if missing else []


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--notify-test", action="store_true", help="send a test decision and wait for your tap")
    ap.add_argument("--probe", action="store_true", help="probe every agent (ops/probe_models.py)")
    ap.add_argument("--e2e", action="store_true", help="run the engine's end-to-end test (about 3 minutes)")
    a = ap.parse_args()
    project = Path(a.project).resolve()
    cfg = load_config(project)
    warn = fallback_report(cfg) + notify_report(cfg) + capacity_report(project) + engine_report(project)
    if a.probe:
        print()
        subprocess.run([sys.executable, str(ENGINE / "ops" / "probe_models.py"), str(project)])
    if a.e2e:
        print()
        if subprocess.run([sys.executable, str(ENGINE / "ops" / "test_orchestrator.py")]).returncode:
            warn.append("the engine e2e test failed")
    if a.notify_test:
        print()
        rc = subprocess.run([sys.executable, str(project / "orchestrator" / "orchestrator.py"), "--test-decision"],
                            cwd=project).returncode
        if rc:
            warn.append("the test decision was not answered (check the ntfy app's subscriptions)")
    print("\n" + ("Warnings:\n" + "\n".join(f"  ! {w}" for w in warn) if warn else "Pre-flight OK."))
    return 1 if warn else 0


if __name__ == "__main__":
    sys.exit(main())
