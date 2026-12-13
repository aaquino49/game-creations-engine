#!/usr/bin/env python3
"""gce: one command to set up, start and steer a game.

  python setup.py            # once: checks tools, installs the skill AND a `gce` command
  gce init                   # Quick or Guided review, scaffolds, first git commit
  gce start                  # checks, starts team + supervisor + The Office, opens the browser
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import urllib.request
import webbrowser
from pathlib import Path

ENGINE = Path(__file__).resolve().parent
sys.path.insert(0, str(ENGINE / "scripts"))

_server_mod = None


def _load_server():
    """Import template/office/server.py for process_status / insert_request reuse."""
    global _server_mod
    if _server_mod is not None:
        return _server_mod
    import importlib.util

    path = ENGINE / "template" / "office" / "server.py"
    try:
        spec = importlib.util.spec_from_file_location("_gce_office_server", str(path))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _server_mod = mod
        return mod
    except Exception:  # noqa: BLE001
        return None


def find_project(start: Path | str | None = None) -> Path | None:
    """Walk up to the first folder with orchestrator/config.json and project/."""
    cur = Path(start).expanduser().resolve() if start else Path.cwd().resolve()
    for p in [cur, *cur.parents]:
        if (p / "orchestrator" / "config.json").is_file() and (p / "project").is_dir():
            return p
    return None


def require_project(project_arg: str | None) -> Path:
    """Resolve --project or discover; exit 2 with a gce init hint when missing."""
    if project_arg:
        p = Path(project_arg).expanduser().resolve()
        if (p / "orchestrator" / "config.json").is_file() and (p / "project").is_dir():
            return p
        print(f"{p} doesn't look like a game project (no orchestrator/config.json + project/).")
        print("Run `gce init` to scaffold one.")
        raise SystemExit(2)
    found = find_project()
    if found is None:
        print("No game project found (walked up looking for orchestrator/config.json + project/).")
        print("Run `gce init` to scaffold one.")
        raise SystemExit(2)
    return found


def query_process_commands() -> list[str]:
    """Command lines of running python processes (for orchestrator/supervisor detection)."""
    if os.name == "nt":
        ps = ("Get-CimInstance Win32_Process -Filter \"Name='python.exe' or Name='pythonw.exe'\" | "
              "ForEach-Object { $_.CommandLine }")
        try:
            out = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                                 capture_output=True, text=True, timeout=15,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
            return [l for l in out.splitlines() if l.strip()]
        except Exception:  # noqa: BLE001
            return []
    try:
        out = subprocess.run(["ps", "-ef"], capture_output=True, text=True, timeout=15).stdout
        return out.splitlines()
    except Exception:  # noqa: BLE001
        return []


def _local_process_status(commands: list[str], project: Path, script: str) -> bool | None:
    target = (project / "orchestrator" / script).as_posix().lower()
    ambiguous = False
    for command in commands:
        c = command.replace("\\", "/").lower()
        if re.search(r'(?:^|[\s"\'])' + re.escape(target) + r'(?=$|[\s"\'])', c):
            return True
        if re.search(r'(?:^|[\s"\'])(?:\./)?orchestrator/' + re.escape(script) + r'(?=$|[\s"\'])', c):
            ambiguous = True
    return None if ambiguous else False


def team_running(project: Path, commands: list[str] | None = None) -> tuple:
    """(orchestrator, supervisor) via the Office server's detection (reused, not rewritten)."""
    if commands is None:
        commands = query_process_commands()
    mod = _load_server()
    if mod is not None and hasattr(mod, "process_status"):
        old = mod.ROOT
        try:
            mod.ROOT = project
            return (mod.process_status(commands, "orchestrator.py"),
                    mod.process_status(commands, "supervisor.py"))
        except Exception:  # noqa: BLE001
            pass
        finally:
            try:
                mod.ROOT = old
            except Exception:  # noqa: BLE001
                pass
    return (_local_process_status(commands, project, "orchestrator.py"),
            _local_process_status(commands, project, "supervisor.py"))


def has_godot_project(target: Path) -> Path | None:
    """A project.godot file anywhere up to 2 levels deep under target, else None."""
    hits = find_godot_projects(target)
    return hits[0] if hits else None


def find_godot_projects(target: Path) -> list[Path]:
    """All project.godot files at DIR itself or up to 2 levels down (sorted)."""
    try:
        t = target.expanduser().resolve()
    except OSError:
        return []
    if not t.is_dir():
        return []
    cands = [t / "project.godot"]
    try:
        for sub in sorted(t.iterdir(), key=lambda p: p.name):
            if sub.is_dir() and sub.name not in (".git",):
                cands.append(sub / "project.godot")
                try:
                    for sub2 in sorted(sub.iterdir(), key=lambda p: p.name):
                        if sub2.is_dir():
                            cands.append(sub2 / "project.godot")
                except OSError:
                    continue
    except OSError:
        pass
    out = []
    for c in cands:
        try:
            if c.is_file():
                out.append(c)
        except OSError:
            continue
    return out


def is_git_repo(d: Path) -> bool:
    try:
        r = subprocess.run(["git", "rev-parse", "--git-dir"], cwd=d,
                           capture_output=True, text=True, timeout=15)
        return r.returncode == 0
    except Exception:  # noqa: BLE001
        return False


def branch_exists(d: Path, branch: str) -> bool:
    try:
        r = subprocess.run(["git", "show-ref", "--verify", f"refs/heads/{branch}"], cwd=d,
                           capture_output=True, text=True, timeout=15)
        return r.returncode == 0
    except Exception:  # noqa: BLE001
        return False


def cmd_go(a: argparse.Namespace) -> int:
    """Approve the kickoff plan: create project/KICKOFF_OK when kickoff is waiting."""
    project = require_project(a.project)
    try:
        board = json.loads((project / "project" / "board.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        board = {}
    if board.get("kickoff") != "waiting":
        print("kickoff is not waiting for review (no KICKOFF.md plan to approve)")
        return 2
    try:
        (project / "project" / "KICKOFF_OK").write_text(
            f"approved via gce go at {dt.datetime.now().isoformat(timespec='seconds')}\n", encoding="utf-8")
    except OSError as e:
        print(f"could not write KICKOFF_OK: {e}")
        return 1
    print("KICKOFF approved")
    return 0


def git_identity_ok(repo: Path) -> bool:
    """True when git user.name and user.email are both configured."""
    try:
        n = subprocess.run(["git", "config", "user.name"], cwd=repo,
                           capture_output=True, text=True, timeout=15)
        e = subprocess.run(["git", "config", "user.email"], cwd=repo,
                           capture_output=True, text=True, timeout=15)
        return n.returncode == 0 and bool(n.stdout.strip()) and e.returncode == 0 and bool(e.stdout.strip())
    except Exception:  # noqa: BLE001
        return False


def git_has_changes(repo: Path) -> bool:
    try:
        r = subprocess.run(["git", "status", "--porcelain"], cwd=repo,
                           capture_output=True, text=True, timeout=30)
        return r.returncode == 0 and bool(r.stdout.strip())
    except Exception:  # noqa: BLE001
        return False


GODOT_GENERATED = (".uid", ".import")  # written by `godot --import`; Godot expects them committed


def commit_godot_generated(repo: Path) -> bool:
    """Commit files the import check just created, when they are the only changes. True if it committed."""
    r = subprocess.run(["git", "status", "--porcelain", "-uall"], cwd=repo, capture_output=True, text=True, timeout=60)
    paths = [line[3:].strip().strip('"') for line in r.stdout.splitlines() if line.strip()]
    if not paths or not all(x.startswith("game/") and x.endswith(GODOT_GENERATED) for x in paths):
        return False
    return git_commit_all(repo, "gce start: Godot import files") == 0


def git_commit_all(repo: Path, message: str) -> int:
    subprocess.run(["git", "add", "-A"], cwd=repo, check=False, timeout=60)
    cmd = ["git"]
    if not git_identity_ok(repo):
        cmd += ["-c", "user.name=Game Creations Engine", "-c", "user.email=gce@localhost",
                "commit", "-m", message]
    else:
        cmd += ["commit", "-m", message]
    r = subprocess.run(cmd, cwd=repo, capture_output=True, text=True, timeout=60)
    print((r.stdout or "") + (r.stderr or ""))
    return r.returncode


def run_checks(project: Path, fast: bool = False) -> bool:
    from check_game import run_checks as verify_game
    return verify_game(project, fast)


def cmd_check(a: argparse.Namespace) -> int:
    from check_game import run_checks as verify_game
    root = require_project(a.project)
    return 0 if verify_game(root, a.fast, a.scenario, a.out) else 1


def find_free_port(start: int = 8765) -> int:
    for port in range(start, start + 20):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(("127.0.0.1", port))
                return port
        except OSError:
            continue
    return start


def office_alive(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/state", timeout=2) as r:
            return r.status == 200
    except Exception:  # noqa: BLE001
        return False


def read_office_record(project: Path) -> dict | None:
    try:
        return json.loads((project / "project" / ".gce" / "office.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def write_office_record(project: Path, rec: dict) -> None:
    d = project / "project" / ".gce"
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / "office.json.tmp"
    tmp.write_text(json.dumps(rec, indent=2), encoding="utf-8")
    os.replace(tmp, d / "office.json")


def ensure_gitignore_gce(project: Path) -> None:
    """Make sure the project's root .gitignore excludes project/.gce/."""
    p = project / ".gitignore"
    line = "project/.gce/"
    try:
        if p.is_file():
            text = p.read_text(encoding="utf-8")
            if line in text:
                return
            if text and not text.endswith("\n"):
                text += "\n"
            text += line + "\n"
            p.write_text(text, encoding="utf-8")
        else:
            p.write_text(line + "\n", encoding="utf-8")
    except OSError:
        pass


def ensure_office(project: Path, no_browser: bool = False) -> tuple[str, str, bool]:
    """Reuse a live Office server or start one detached. Returns (url, themes_url, reused)."""
    ensure_gitignore_gce(project)
    rec = read_office_record(project)
    if rec:
        try:
            port = int(rec.get("port", 0))
        except (TypeError, ValueError):
            port = 0
        if port and office_alive(port):
            token = rec.get("token", "")
            url = f"http://localhost:{port}/?token={token}" if token else f"http://localhost:{port}/"
            themes = f"http://localhost:{port}/themes/"
            if not no_browser:
                try:
                    webbrowser.open(url)
                except Exception:  # noqa: BLE001
                    pass
            print(f"The Office is open at {url}")
            print(f"Themed views at {themes}")
            return url, themes, True
    token = secrets.token_urlsafe(16)
    port = find_free_port(8765)
    server_py = ENGINE / "template" / "office" / "server.py"
    cmd = [sys.executable, str(server_py), "--manage", "--token", token,
           "--port", str(port), "--no-browser", "--project", str(project)]
    pid = None
    try:
        if os.name == "nt":
            flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    stdin=subprocess.DEVNULL, creationflags=flags, close_fds=True)
        else:
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    stdin=subprocess.DEVNULL, start_new_session=True, close_fds=True)
        pid = proc.pid
    except Exception as e:  # noqa: BLE001
        print(f"Could not start The Office: {e}")
        raise SystemExit(1)
    try:
        write_office_record(project, {"pid": pid, "port": port, "token": token})
    except OSError:
        pass
    url = f"http://localhost:{port}/?token={token}"
    themes = f"http://localhost:{port}/themes/"
    if not no_browser:
        try:
            webbrowser.open(url)
        except Exception:  # noqa: BLE001
            pass
    print(f"The Office is open at {url}")
    print(f"Themed views at {themes}")
    return url, themes, False


def launch_bat(project: Path, name: str, dry_run: bool = False) -> None:
    bat = project / name
    if dry_run:
        print(f"would launch {name} in a new minimized console")
        return
    if os.name == "nt":
        subprocess.Popen(["cmd", "/c", "start", "", "/min", str(bat)],
                         cwd=str(project), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         stdin=subprocess.DEVNULL, close_fds=True)
    else:
        subprocess.Popen([str(bat)], cwd=str(project),
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
    print(f"Launched {name}")


def overview_lines() -> list[str]:
    proj = find_project()
    if proj is None:
        proj_line = "Project: none found (run `gce init`)"
        team_line = "Team: unknown (no project)"
    else:
        orch, _sup = team_running(proj)
        state = "RUNNING" if orch is True else "down" if orch is False else "unknown"
        proj_line = f"Project: {proj}"
        team_line = f"Team: {state}"
    return [
        "Game Creations Engine (gce): one command to set up, start and steer a game",
        "Commands: init | check | start | stop | status | report | office | ask | play | builds | release | upgrade | demo | doctor | go",
        "  init [DIR] ............ scaffold a new game (Quick or Guided review, first git commit)",
        "  start ................. checks, launch team + supervisor + Office, open browser",
        "  stop / status / office / ask / play / demo / doctor / go (see gce --help)",
        proj_line,
        team_line,
        "Docs: README sections 3-5, skill/SKILL.md",
        "Setup: python setup.py (installs the gce command)",
        "Run `gce --help` for all flags.",
    ]


def default_art(preset: str) -> str:
    """'generated' only when the team has Codex (the one agent kind that makes images), else 'placeholder'."""
    try:
        path = Path(preset) if preset.endswith(".json") else ENGINE / "presets" / f"{preset}.json"
        agents = json.loads(path.read_text(encoding="utf-8")).get("agents") or {}
    except (OSError, ValueError):
        return "generated"
    kinds = {(v.get("kind") if isinstance(v, dict) else str(v).split(":")[0]) for v in agents.values()}
    return "generated" if "codex" in kinds else "placeholder"


def merge_gitignore(target: Path) -> None:
    """Append missing engine .gitignore lines to the owner's file, keeping theirs."""
    try:
        engine_lines = (ENGINE / "template" / ".gitignore").read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    p = target / ".gitignore"
    try:
        existing = p.read_text(encoding="utf-8").splitlines() if p.is_file() else []
    except OSError:
        existing = []
    have = set(l.strip() for l in existing)
    missing = [l for l in engine_lines if l.strip() and l.strip() not in have]
    if not missing:
        # Still ensure project/.gce/ is ignored (older templates may lack it).
        if "project/.gce/" not in have:
            missing = ["project/.gce/"]
        else:
            return
    text = "\n".join(existing + ([""] if existing and not existing[-1].strip() == "" else []) + missing)
    if not text.endswith("\n"):
        text += "\n"
    try:
        p.write_text(text, encoding="utf-8")
    except OSError:
        pass


def register_devtools_autoload(project_godot: Path) -> str:
    """Register game/gce/dev_tools.gd as DevTools (or GCEDevTools if taken).

    Minimal text edit: inserts exactly one autoload line, every other line byte-identical.
    Returns the autoload name used.
    """
    raw = project_godot.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("utf-8", errors="replace")
    lines = text.splitlines()
    has_devtools = any(re.match(r"\s*DevTools\s*=", l) for l in lines)
    name = "GCEDevTools" if has_devtools else "DevTools"
    if any(re.match(rf"\s*{re.escape(name)}\s*=", l) for l in lines):
        return name
    entry = f'{name}="*res://gce/dev_tools.gd"'
    out = []
    in_autoload = False
    inserted = False
    for i, l in enumerate(lines):
        out.append(l)
        if re.match(r"\s*\[autoload\]\s*$", l):
            in_autoload = True
            # Insert right after the header to keep the diff minimal.
            out.append(entry)
            inserted = True
            in_autoload = False  # only one insertion
    if not inserted:
        # No [autoload] section: append one.
        if out and out[-1].strip():
            out.append("")
        out.append("[autoload]")
        out.append(entry)
    new_text = "\n".join(out) + ("\n" if text.endswith("\n") else "")
    project_godot.write_bytes(new_text.encode("utf-8"))
    return name


def cmd_init_adopt(tresolved: Path, a: argparse.Namespace, hits: list[Path],
                   name: str, pitch: str, preset: str, art: str, brief_text: str) -> int:
    """Adopt an existing Godot game (B1-B4). All work on a new branch; main stays untouched."""
    branch = getattr(a, "branch", None) or "ai-team"
    # Preconditions, each a clear refusal.
    for folder in ("orchestrator", "office", "project"):
        if (tresolved / folder).exists():
            print(f"refusing: {tresolved / folder} already exists (adopt needs a plain Godot folder)")
            return 2
    if branch_exists(tresolved, branch):
        print(f"refusing: branch {branch} already exists")
        return 2
    if not is_git_repo(tresolved):
        if not getattr(a, "git_init", False):
            print(f"refusing: {tresolved} is not a git repo (run with --git-init to git init + commit as-is)")
            return 2
    elif git_has_changes(tresolved):
        print(f"refusing: {tresolved} has uncommitted changes (commit or stash first; the adopter needs a clean tree)")
        return 2
    godot_file = hits[0]
    godot_dir = godot_file.parent
    # Refuse when the engine test-runner paths are already taken (B3).
    for rel in ("tests/run_tests.gd", "tests/test_case.gd"):
        if (godot_dir / rel).exists():
            print(f"refusing: {godot_dir / rel} already exists (engine test runner needs that path free)")
            return 2
    # Not a repo: git init + initial commit of the existing files as-is (only with --git-init).
    if not is_git_repo(tresolved):
        try:
            r = subprocess.run(["git", "init", "-b", "main"], cwd=tresolved,
                               capture_output=True, text=True, timeout=60)
            if r.returncode != 0:
                subprocess.run(["git", "init"], cwd=tresolved, check=False, timeout=60)
            rc = git_commit_all(tresolved, "Adopt: existing game as-is before gce init")
            if rc != 0:
                print("git commit failed")
                return 1
        except Exception as e:  # noqa: BLE001
            print(f"git setup failed: {e}")
            return 1
    # New branch from the current HEAD.
    try:
        r = subprocess.run(["git", "switch", "-c", branch], cwd=tresolved,
                           capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            print(f"could not create branch {branch}: {(r.stderr or r.stdout).strip()[:300]}")
            return 1
    except Exception as e:  # noqa: BLE001
        print(f"could not create branch {branch}: {e}")
        return 1
    # Move the Godot project into DIR/game/ (git mv, so Res:// paths stay valid).
    game_dir = tresolved / "game"
    try:
        if godot_dir.resolve() == game_dir.resolve():
            pass  # already in DIR/game/: skip the move
        elif godot_dir.resolve() == tresolved.resolve():
            game_dir.mkdir(exist_ok=True)
            for entry in sorted(tresolved.iterdir(), key=lambda p: p.name):
                if entry.name in (".git", "game", ".github"):  # .github only works at the repo root
                    continue
                if entry.name in ("orchestrator", "office", "project"):
                    continue
                rel = entry.name
                mr = subprocess.run(["git", "mv", rel, f"game/{rel}"], cwd=tresolved,
                                    capture_output=True, text=True, timeout=120)
                if mr.returncode != 0:
                    # Untracked files (shouldn't happen on a clean tree): move plainly.
                    try:
                        shutil.move(str(entry), str(game_dir / entry.name))
                    except OSError as e:
                        print(f"could not move {rel} to game/: {e}")
                        return 1
        else:
            rel = godot_dir.relative_to(tresolved).as_posix()
            mr = subprocess.run(["git", "mv", rel, "game"], cwd=tresolved,
                                capture_output=True, text=True, timeout=120)
            if mr.returncode != 0:
                print(f"could not move {rel} to game/: {(mr.stderr or mr.stdout).strip()[:300]}")
                return 1
    except Exception as e:  # noqa: BLE001
        print(f"could not move Godot project to game/: {e}")
        return 1
    if not (game_dir / "project.godot").is_file():
        print("refusing: move failed, game/project.godot not found after the move")
        return 1
    # Copy the engine's non-game template files (everything scaffold copies except template/game/).
    sys.path.insert(0, str(ENGINE / "scripts"))
    try:
        from scaffold import build_config, team_table, TEXT_EXT
    except Exception as e:  # noqa: BLE001
        print(f"could not load scaffold: {e}")
        return 1
    import argparse as _ap
    sa = _ap.Namespace(target=str(tresolved), name=name, pitch=pitch, preset=preset,
                       exe=None, slug=None, agent=None, role=None, coders=None, fallback=None,
                       paid=None, lanes=None, lane_root="~", godot="godot", ntfy_topic=None,
                       no_expansion=True, force=True, no_preset=False)
    exe = re.sub(r"[^A-Za-z0-9]", "", (name or "").title())
    slug = "".join(w[0] for w in re.findall(r"[A-Za-z0-9]+", name or "")).lower()[:8] or "game"
    topic = f"{re.sub(r'[^a-z0-9]+', '-', (name or '').lower()).strip('-')}-{secrets.token_hex(6)}"
    try:
        cfg = build_config(sa, slug, topic)
    except SystemExit as e:
        print(str(e))
        return 2
    subs = {"{{GAME_NAME}}": name, "{{GAME_NAME_UPPER}}": (name or "").upper(), "{{EXE_NAME}}": exe,
            "{{SLUG}}": slug, "{{PITCH}}": (pitch or "").replace('"', "'"),
            "{{NTFY_TOPIC}}": topic, "{{TEAM_TABLE}}": team_table(cfg)}
    template_root = ENGINE / "template"
    for src in template_root.rglob("*"):
        if src.is_dir() or "__pycache__" in src.parts or src.suffix == ".pyc":
            continue
        rel = src.relative_to(template_root)
        if rel.parts and rel.parts[0] == "game":
            continue
        dst = tresolved / rel
        if dst.exists():
            if dst.name == ".gitignore":
                pass  # merged below
            else:
                continue  # keep the owner's file
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix in TEXT_EXT or src.name in (".gitignore", ".gitattributes"):
            try:
                text = src.read_text(encoding="utf-8")
            except OSError as e:
                print(f"could not read template {rel}: {e}")
                return 1
            for k, v in subs.items():
                text = text.replace(k, v)
            if dst.name == ".gitignore" and dst.exists():
                continue  # merged below, don't overwrite yet
            dst.write_text(text, encoding="utf-8", newline="\r\n" if src.suffix == ".bat" else "\n")
        else:
            try:
                shutil.copy2(src, dst)
            except OSError as e:
                print(f"could not copy {rel}: {e}")
                return 1
    for d in ("project/tasks", "project/milestones", "game/assets", "builds", "asset_library"):
        (tresolved / d).mkdir(parents=True, exist_ok=True)
        if d != "builds" and not any((tresolved / d).iterdir()):  # git skips empty folders; lane checkouts need them
            (tresolved / d / ".gitkeep").touch()
    (tresolved / "orchestrator" / "config.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    (tresolved / "orchestrator" / "config.local.json").write_text(
        json.dumps({"notify": {"ntfy_topic": topic}}, indent=2), encoding="utf-8")
    board = {"project": name, "next_id": 1, "tasks": [], "milestones_complete": [],
             "v1_complete": False, "project_complete": False}
    (tresolved / "project" / "board.json").write_text(json.dumps(board, indent=2), encoding="utf-8")
    kickoff = (
        f"# KICKOFF: {name}\n\n"
        f"Pitch: {pitch}\n\n"
        f"Team (preset): {preset}\n\n"
        f"Art: {art}\n\n"
        f"Mode: adopt\n\n"
        f"## Brief\n\n{(brief_text.strip() or pitch).strip()}\n\n"
        "The quarterback's first plan should turn this into the GDD, art guide and first backlog.\n"
    )
    try:
        (tresolved / "project" / "KICKOFF.md").write_text(kickoff, encoding="utf-8")
    except OSError as e:
        print(f"could not write KICKOFF.md: {e}")
        return 1
    merge_gitignore(tresolved)
    # B3: checks without touching the owner's code.
    try:
        (game_dir / "tests").mkdir(parents=True, exist_ok=True)
        for fname in ("run_tests.gd", "test_case.gd"):
            src = template_root / "game" / "tests" / fname
            dst = game_dir / "tests" / fname
            if dst.exists():
                print(f"refusing: {dst} already exists")
                return 2
            shutil.copy2(src, dst)
        scen_dst = game_dir / "dev" / "scenarios" / "default.gd"
        if not scen_dst.exists():
            scen_dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(template_root / "game" / "dev" / "scenarios" / "default.gd", scen_dst)
        gce_dir = game_dir / "gce"
        gce_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(template_root / "game" / "scripts" / "autoload" / "dev_tools.gd",
                     gce_dir / "dev_tools.gd")
        autoload_used = register_devtools_autoload(game_dir / "project.godot")
    except Exception as e:  # noqa: BLE001
        print(f"could not add engine checks: {e}")
        return 1
    try:
        rc = git_commit_all(tresolved, "Adopt into the Game Creations Engine (gce init)")
        if rc != 0:
            print("git commit failed")
            return 1
    except Exception as e:  # noqa: BLE001
        print(f"git commit failed: {e}")
        return 1
    print(f"Adopted on branch {branch} (main is untouched). Your game now lives in game/;"
          f" the engine's DevTools autoload is registered as {autoload_used}.")
    print(f"To merge back later: git switch main && git merge {branch}")
    print(f"To undo: git switch main && git branch -D {branch}")
    print("Next step: gce start")
    return 0


def cmd_init(a: argparse.Namespace) -> int:
    from scripts.scaffold import available_presets, first_sentence
    try:
        from setup import runnable_presets
    except Exception:  # noqa: BLE001
        runnable_presets = lambda: []  # noqa: E731

    def review(notes, adoption=False):
        if a.yes:
            return notes
        from creation import interview
        try:
            if adoption:
                print("Adoption will move your existing game to game/ on a new ai-team branch.")
            return interview(a.mode.title(), name, pitch, preset, art, notes, tresolved)
        except EOFError:
            return None

    if a.yes and a.mode == "guided":
        print("Guided mode requires interactive review. For automation use --brief and --yes.")
        return 2
    target = Path(a.project or a.dir or ".").expanduser()
    # Resolve without requiring existence.
    try:
        tresolved = target.resolve()
    except OSError:
        tresolved = target.absolute()
    starter = getattr(a, "starter", None)
    if starter and tresolved.exists() and (not tresolved.is_dir() or any(tresolved.iterdir())):
        print("A starter needs a new or empty directory. Existing games are never replaced.")
        return 2
    if (tresolved / "orchestrator" / "config.json").is_file():
        print(f"{tresolved} is already set up, run `gce start`")
        return 0
    hits = find_godot_projects(tresolved) if tresolved.exists() else []
    if len(hits) > 1:
        print("refusing: more than one project.godot found:")
        for h in hits:
            print(f"  {h}")
        return 2
    if len(hits) == 1:
        # Adopt mode (B1): same 4 questions, then adopt on a new branch.
        brief_text = ""
        if getattr(a, "brief", None):
            try:
                brief_text = Path(a.brief).expanduser().read_text(encoding="utf-8")
            except OSError as e:
                print(f"cannot read --brief {a.brief}: {e}")
                return 2
        name, pitch, preset, art = a.name, a.pitch, a.preset, a.art
        if a.yes:
            if not name:
                name = tresolved.name or "My Game"
            if not preset:
                preset = "default"
            if not art:
                art = default_art(preset)
            if not pitch:
                print("gce init --yes still needs --pitch (one sentence about the game)")
                return 2
        else:
            if not name:
                try:
                    name = input("Game name: ").strip() or tresolved.name or "My Game"
                except EOFError:
                    name = tresolved.name or "My Game"
            if not pitch:
                try:
                    pitch = input("One-sentence pitch: ").strip()
                except EOFError:
                    pitch = ""
                if not pitch:
                    print("a pitch is required (pass --pitch)")
                    return 2
            if not preset:
                try:
                    names = available_presets()
                except Exception:  # noqa: BLE001
                    names = ["default"]
                try:
                    runnable = set(runnable_presets())
                except Exception:  # noqa: BLE001
                    runnable = set()
                print("Team presets:")
                for n in names:
                    try:
                        import json as _json
                        about = _json.loads((ENGINE / "presets" / f"{n}.json").read_text(encoding="utf-8")).get("_about", "")
                    except (OSError, ValueError):
                        about = ""
                    mark = " [ready]" if n in runnable else ""
                    print(f"  {n}{mark}: {first_sentence(about)}")
                fallback = "default" if "default" in names or not names else names[0]
                try:
                    choice = input(f"Team preset [{fallback}]: ").strip() or fallback
                except EOFError:
                    choice = fallback
                preset = choice
            if not art:
                print("Art: generated (image generation, needs Codex) or placeholder (simple shapes / CC0 packs).")
                suggested = default_art(preset)
                try:
                    choice = input(f"Art [{suggested}]: ").strip().lower() or suggested
                except EOFError:
                    choice = suggested
                art = choice
        if art not in ("generated", "placeholder"):
            print("art must be 'generated' or 'placeholder'")
            return 2
        brief_text = review(brief_text, adoption=True)
        if brief_text is None:
            print("Project creation cancelled.")
            return 2
        return cmd_init_adopt(tresolved, a, hits, name, pitch, preset, art, brief_text)
    if tresolved.exists() and any(tresolved.iterdir()):
        print(f"refusing: {tresolved} is not empty and is not a game project (gce init has no --force)")
        return 2

    brief_text = ""
    if a.brief:
        try:
            brief_text = Path(a.brief).expanduser().read_text(encoding="utf-8")
        except OSError as e:
            print(f"cannot read --brief {a.brief}: {e}")
            return 2

    name, pitch, preset, art = a.name, a.pitch, a.preset, a.art
    if starter == "starferry":
        name = name or "Star Ferry"
        pitch = pitch or "Deliver twelve stars while avoiding storms."
        art = art or "placeholder"
        brief_text = "Keep the Star Ferry game playable. See STARFERRY.md.\n" + brief_text
    if starter == "glowline":
        name = name or "Glowline"
        pitch = pitch or "Rotate paths in a mountain valley to bring every light back on."
        art = art or "placeholder"
        brief_text = ("The playable Glowline starter is installed. Preserve its 12 puzzles, controls, "
                      "progress and tests while extending it. See GLOWLINE.md.\n" + brief_text)
    if a.yes:
        if not name:
            name = tresolved.name or "My Game"
        if not preset:
            preset = "default"
        if not art:
            art = default_art(preset)
        if not pitch:
            print("gce init --yes still needs --pitch (one sentence about the game)")
            return 2
    else:
        if not name:
            try:
                name = input("Game name: ").strip() or tresolved.name or "My Game"
            except EOFError:
                name = tresolved.name or "My Game"
        if not pitch:
            try:
                pitch = input("One-sentence pitch: ").strip()
            except EOFError:
                pitch = ""
            if not pitch:
                print("a pitch is required (pass --pitch)")
                return 2
        if not preset:
            try:
                names = available_presets()
            except Exception:  # noqa: BLE001
                names = ["default"]
            try:
                runnable = set(runnable_presets())
            except Exception:  # noqa: BLE001
                runnable = set()
            print("Team presets:")
            descs = {}
            for n in names:
                try:
                    import json as _json

                    about = _json.loads((ENGINE / "presets" / f"{n}.json").read_text(encoding="utf-8")).get("_about", "")
                except (OSError, ValueError):
                    about = ""
                mark = " [ready]" if n in runnable else ""
                print(f"  {n}{mark}: {first_sentence(about)}")
                descs[n] = about
            fallback = "default" if "default" in names or not names else names[0]
            try:
                choice = input(f"Team preset [{fallback}]: ").strip() or fallback
            except EOFError:
                choice = fallback
            preset = choice
        if not art:
            print("Art: generated (image generation, needs Codex) or placeholder (simple shapes / CC0 packs).")
            suggested = default_art(preset)
            try:
                choice = input(f"Art [{suggested}]: ").strip().lower() or suggested
            except EOFError:
                choice = suggested
            art = choice
    if art not in ("generated", "placeholder"):
        print("art must be 'generated' or 'placeholder'")
        return 2

    brief_text = review(brief_text)
    if brief_text is None:
        print("Project creation cancelled.")
        return 2
    # Scaffold via the refactored function (same output as the CLI).
    from scripts.scaffold import scaffold as do_scaffold

    try:
        info = do_scaffold(str(tresolved), name, pitch, preset=preset, models=getattr(a, "models", {}),
                           lanes=getattr(a, "lanes", None), no_expansion=True,
                           fallback_enabled=getattr(a, "fallback_enabled", True),
                           stop_first=getattr(a, "stop_first", False))
    except SystemExit as e:
        print(str(e))
        return e.code if isinstance(e.code, int) else 2
    if starter:
        source = ENGINE / "starters" / starter
        shutil.copytree(source / "game", tresolved / "game", dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns(".godot", "*.uid", "__pycache__"))
        shutil.copy2(source / f"{starter.upper()}.md", tresolved / f"{starter.upper()}.md")
        info["starter"] = starter
    print(json.dumps({k: v for k, v in info.items() if k != "ntfy_topic"}, indent=2))

    kickoff = (
        f"# KICKOFF: {name}\n\n"
        f"Pitch: {pitch}\n\n"
        f"Team (preset): {preset}\n\n"
        f"Art: {art}\n\n"
        f"Mode: new\n\n"
        f"## Brief\n\n{(brief_text.strip() or pitch).strip()}\n\n"
        "The quarterback's first plan should turn this into the GDD, art guide and first backlog (gce-2 implements that).\n"
    )
    try:
        (tresolved / "project" / "KICKOFF.md").write_text(kickoff, encoding="utf-8")
    except OSError as e:
        print(f"could not write KICKOFF.md: {e}")
        return 1
    # git init + first commit.
    try:
        r = subprocess.run(["git", "init", "-b", "main"], cwd=tresolved,
                           capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            subprocess.run(["git", "init"], cwd=tresolved, check=False, timeout=60)
        rc = git_commit_all(tresolved, "M0 scaffold (gce init)")
        if rc != 0:
            print("git commit failed")
            return 1
    except Exception as e:  # noqa: BLE001
        print(f"git setup failed: {e}")
        return 1
    if starter:
        print(f"Open {tresolved / 'game' / 'project.godot'} in Godot and press F5.")
    else:
        print(f"Review {tresolved / 'project' / 'KICKOFF.md'} and START-HERE.md before using gce start.")
    return 0


def cmd_start(a: argparse.Namespace) -> int:
    project = require_project(a.project)
    if a.dry_run:
        print(f"would use project {project}")
        if not a.no_checks:
            print("would run checks: godot, import, tests, smoke" + ("" if a.fast else ", screenshot"))
        else:
            print("would skip checks (--no-checks)")
        print("would refuse a dirty tree unless --commit (the orchestrator needs a clean tree)")
        if a.commit:
            print("would commit uncommitted changes as 'gce start: owner changes'")
        orch, sup = team_running(project)
        if orch is True:
            print("orchestrator already running, would not start another")
        else:
            print("would launch start.bat in a new minimized console (cmd /c start \"\" /min ...)")
        if a.no_supervisor:
            print("would skip supervise.bat (--no-supervisor)")
        elif sup is True:
            print("supervisor already running, would not start another")
        else:
            print("would launch supervise.bat in a new minimized console (cmd /c start \"\" /min ...)")
        print("would reuse or start The Office (office/server.py --manage --token <new> --port <free from 8765> --no-browser)")
        print("would record it in project/.gce/office.json and ensure project/.gce/ is git-ignored")
        if not a.no_browser:
            print("would open http://localhost:<port>/?token=<token> and .../themes/")
        else:
            print("would not open a browser (--no-browser)")
        print("changes nothing (--dry-run)")
        return 0
    orch, sup = team_running(project)
    if orch is True:
        # A running team keeps lane A's work uncommitted, so checks and the clean-tree rule don't apply.
        print("orchestrator already running, not starting another")
    elif not a.no_checks and not run_checks(project, fast=a.fast):
        return 1
    if orch is not True and not a.no_checks and commit_godot_generated(project):
        print("committed the files Godot's import created (.uid/.import)")
    if orch is not True and git_has_changes(project):
        if a.commit:
            rc = git_commit_all(project, "gce start: owner changes")
            if rc != 0:
                print("could not commit owner changes")
                return 1
        else:
            print("Uncommitted changes found; run `gce start --commit` to commit them as 'gce start: owner changes'")
            print("Refusing to start (the orchestrator needs a clean tree).")
            return 1
    if orch is not True:
        launch_bat(project, "start.bat")
    if a.no_supervisor:
        print("skipping supervise.bat (--no-supervisor)")
    elif sup is True:
        print("supervisor already running, not starting another")
    else:
        launch_bat(project, "supervise.bat")
    ensure_office(project, no_browser=a.no_browser)
    return 0


def cmd_stop(a: argparse.Namespace) -> int:
    project = require_project(a.project)
    if a.now:
        print("gce stop --now is not supported: closing the orchestrator window is the hard stop.")
    try:
        (project / "project" / "STOP").touch()
        print("Stop requested (project/STOP): the team will stop after the current step.")
    except OSError as e:
        print(f"could not write STOP: {e}")
        return 1
    if a.all:
        rec = read_office_record(project)
        if rec and rec.get("port"):
            port = rec.get("port")
            pid = rec.get("pid")
            stopped = False
            # Only kill while that port still answers as The Office: a stale pid may belong to another program now.
            if pid and office_alive(int(port)):
                try:
                    if os.name == "nt":
                        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                                       capture_output=True, timeout=10)
                    else:
                        os.kill(int(pid), 15)
                    stopped = True
                except Exception:  # noqa: BLE001
                    pass
            # Fall back: without a pid we cannot kill by port portably; drop the record.
            try:
                (project / "project" / ".gce" / "office.json").unlink()
            except OSError:
                pass
            print(("Office server stopped" if stopped else "Office server was not running; record cleared")
                  + f" (port {port})")
        else:
            print("no Office server recorded in project/.gce/office.json")
    return 0


def cmd_report(a: argparse.Namespace) -> int:
    from template.office.board_report import markdown, summarize

    project = require_project(a.project)
    try:
        board = json.loads((project / "project" / "board.json").read_text(encoding="utf-8-sig"))
        tasks = board["tasks"]
        if not isinstance(tasks, list):
            raise ValueError("Expected a list of tasks")
        title = board.get("project") or project.name
        report = summarize(tasks)
        output = (json.dumps({"project": title, **report}, indent=2) if a.format == "json"
                  else markdown(title, tasks, report))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"Cannot report on project/board.json ({exc})", file=sys.stderr)
        return 2
    if hasattr(sys.stdout, "buffer") and not sys.stdout.isatty():
        sys.stdout.buffer.write((output.rstrip() + "\n").encode("utf-8"))
    else:
        print(output.rstrip())
    return 0


def cmd_status(a: argparse.Namespace) -> int:
    project = require_project(a.project)
    r = subprocess.run([sys.executable, str(ENGINE / "ops" / "status.py"), str(project)])
    return r.returncode


def cmd_office(a: argparse.Namespace) -> int:
    project = require_project(a.project)
    ensure_office(project, no_browser=a.no_browser)
    return 0


def _append_request(project: Path, text: str) -> None:
    text = text.strip()
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    entry = f"- {text} _(from gce, {stamp})_"
    p = project / "project" / "OWNER_REQUESTS.md"
    mod = _load_server()
    insert = getattr(mod, "insert_request", None) if mod else None
    atomic = getattr(mod, "atomic_write", None) if mod else None
    try:
        raw = p.read_text(encoding="utf-8")
    except OSError:
        raw = ""
    if insert is not None:
        new = insert(raw, entry)
    else:  # same format the Office Requests panel writes (fallback when server.py is not importable)
        if not re.search(r"^##\s+Open\s*$", raw, re.M):
            if raw and not raw.endswith("\n"):
                raw += "\n"
            new = (raw + "\n## Open\n\n" + entry + "\n") if raw else ("# Owner Requests\n\n## Open\n\n" + entry + "\n")
        else:
            lines = raw.split("\n")
            hi = next(i for i, l in enumerate(lines) if re.match(r"^##\s+Open\s*$", l))
            end = next((i for i in range(hi + 1, len(lines)) if re.match(r"^##\s+", lines[i])), len(lines))
            seg = lines[hi + 1:end]
            done = False
            for i, s in enumerate(seg):
                if s.strip().lower().startswith("(none"):
                    seg[i] = entry
                    done = True
                    break
            if not done:
                idx = len(seg)
                while idx > 0 and not seg[idx - 1].strip():
                    idx -= 1
                seg.insert(idx, entry)
            new = "\n".join(lines[:hi + 1] + seg + lines[end:])
    if atomic is not None:
        try:
            atomic(p, new)
        except OSError:
            tmp = p.with_name(p.name + ".tmp")
            tmp.write_text(new, encoding="utf-8")
            os.replace(tmp, p)
    else:
        tmp = p.with_name(p.name + ".tmp")
        tmp.write_text(new, encoding="utf-8")
        os.replace(tmp, p)


def cmd_ask(a: argparse.Namespace) -> int:
    project = require_project(a.project)
    text = " ".join(a.text).strip() if isinstance(a.text, list) else str(a.text or "").strip()
    if not text:
        print("usage: gce ask \"TEXT\"")
        return 2
    try:
        _append_request(project, text)
        (project / "project" / "PLAN_NOW").write_text(
            f"requested via gce ask at {dt.datetime.now().isoformat(timespec='seconds')}\n", encoding="utf-8")
    except OSError as e:
        print(f"could not record request: {e}")
        return 1
    print("planned within ~30 s if the team is running")
    return 0


def cmd_decide(a: argparse.Namespace) -> int:
    """List open owner decisions, or answer one: gce decide D-4 B  /  gce decide D-4 "keep night 20"."""
    project = require_project(a.project)
    words = [w for w in (a.answer or []) if w.strip()]
    if not words:
        try:
            items = json.loads((project / "project" / "decisions_open.json").read_text(encoding="utf-8"))["items"]
        except (OSError, ValueError, KeyError):
            items = {}
        open_ = [it for it in items.values() if it.get("status") == "open"]
        if not open_:
            print("No open decisions.")
            return 0
        for it in open_:
            print(f"{it['id']} (asked {it.get('asked_at', '?')[:16]}): {it['question']}")
            for o in it["options"]:
                print(f"   {o['key']}: {o['label']}{'  (recommended)' if o['key'] == it.get('default') else ''}")
        print('Answer: gce decide D-1 A   or   gce decide D-1 "your own answer"')
        return 0
    inbox = project / "project" / "answers"
    inbox.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    (inbox / f"{stamp}.txt").write_text(" ".join(words), encoding="utf-8")
    print("recorded; the orchestrator applies it within ~30 s if the team is running")
    return 0


def cmd_preflight(a: argparse.Namespace) -> int:
    project = require_project(a.project)
    args = [sys.executable, str(Path(__file__).resolve().parent / "ops" / "preflight.py"), str(project)]
    args += [f for f, on in (("--notify-test", a.notify_test), ("--probe", a.probe), ("--e2e", a.e2e)) if on]
    return subprocess.run(args).returncode


def cmd_upgrade(a: argparse.Namespace) -> int:
    import upgrade
    root = require_project(a.project)
    try:
        if (a.apply or a.rollback) and any(team_running(root)):
            print("Stop the running team before upgrading or rolling back.", file=sys.stderr)
            return 2
        if a.rollback:
            print("Restored files:", upgrade.rollback(root))
            return 0
        changes, conflicts, legacy = upgrade.preview(root)
        if legacy:
            print("Legacy project. Only recognized Office files are eligible.")
        for rel, (before, _) in changes.items():
            print("ADD" if before is None else "UPDATE", rel)
        for rel in conflicts:
            print("LOCAL CHANGE", rel)
        if conflicts:
            print("No files changed. Reconcile local changes before applying.")
            return 1
        if not changes:
            print("Managed files are current.")
        elif a.apply:
            upgrade.apply(root, changes)
            print("Applied. Use gce upgrade --rollback to undo the latest upgrade.")
        else:
            print("Preview only. Stop the team and Office, then run gce upgrade --apply.")
        return 0
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as exc:
        print(f"Upgrade unavailable ({exc})", file=sys.stderr)
        return 2


def cmd_builds(a: argparse.Namespace) -> int:
    from template.office import release_review as review
    root = require_project(a.project)
    try:
        if a.cmd == "release":
            report = review.checklist(root, a.build)
            if a.json:
                print(json.dumps(report, indent=2))
            else:
                print("READY" if report["ready"] else "NEEDS REVIEW", report["selected"] or "")
                for item in report["checks"]:
                    print("[ok]" if item["ok"] else "[!!]", item["label"], "-", item["detail"], *item["tasks"])
            return 0 if report["ready"] else 1
        if a.cmd == "play":
            path = review.verified_exe(root, review.select_build(root, a.build))
            return subprocess.run([str(path)], cwd=path.parent).returncode
        if a.test:
            review.playtest(root, a.test, a.result, a.scenario, a.note, a.task, a.criterion)
            print("Saved playtest for", a.test)
        elif a.result or a.note or a.scenario or a.task or a.criterion is not None:
            raise ValueError("Playtest details require --test BUILD_ID")
        elif a.record:
            build = review.record(root, a.record)
            print("Recorded", build["id"], build["name"])
            if not build["tree"]:
                print("Game revision unavailable or dirty. Release review will require a clean recording.")
        else:
            builds = review.history(root)
            if not builds:
                print("No builds recorded. Use gce builds --record NAME.exe")
            for b in builds:
                print(b["id"], b["at"][:19], b["revision"][:10] or "unknown", b["name"], len(b["tests"]), "tests")
        return 0
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f"Cannot complete {a.cmd} ({exc})", file=sys.stderr)
        return 2


def cmd_play(a: argparse.Namespace) -> int:
    project = require_project(a.project)
    bat = project / "play.bat"
    if not bat.is_file():
        print(f"{bat} not found")
        return 1
    if os.name == "nt":
        r = subprocess.run(f'"{bat}"', shell=True, cwd=str(project))
    else:
        r = subprocess.run(["sh", str(bat)], cwd=str(project))
    return r.returncode


def cmd_demo(a: argparse.Namespace) -> int:
    r = subprocess.run([sys.executable, str(ENGINE / "ops" / "demo_studio.py")] + (a.demo_args or []))
    return r.returncode


def cmd_doctor(a: argparse.Namespace) -> int:
    project = require_project(a.project) if a.project else find_project()
    cmd = [sys.executable, str(ENGINE / "setup.py"), "--check-only"]
    preset = getattr(a, "preset", None)
    if not preset and project is not None:
        try:
            cfg = json.loads((project / "orchestrator" / "config.json").read_text(encoding="utf-8"))
            if isinstance(cfg.get("preset"), str) and cfg["preset"]:
                preset = cfg["preset"]
        except (OSError, ValueError):
            preset = None
    if preset:
        cmd += ["--preset", preset]
    r = subprocess.run(cmd)
    return r.returncode


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="gce", description="One command to set up, start and steer a game.")
    sub = ap.add_subparsers(dest="cmd")

    p_init = sub.add_parser("init", help="scaffold a new game project")
    p_init.add_argument("dir", nargs="?", default=".", help="target folder (default .)")
    p_init.add_argument("--project", default=None, help="target folder (alias for DIR)")
    p_init.add_argument("--name", default=None)
    p_init.add_argument("--pitch", default=None)
    p_init.add_argument("--preset", default=None)
    p_init.add_argument("--starter", choices=["glowline", "starferry"], help="install a playable game in a new folder")
    p_init.add_argument("--art", default=None, choices=["generated", "placeholder"])
    p_init.add_argument("--mode", choices=["quick", "guided"], default="quick",
                        help="interactive creation interview (default: quick)")
    p_init.add_argument("--brief", default=None, help="file with a longer owner description")
    p_init.add_argument("--yes", action="store_true", help="non-interactive (provide --pitch or a playable --starter)")
    p_init.add_argument("--branch", default="ai-team", help="adopt mode: branch to create (default ai-team)")
    p_init.add_argument("--git-init", action="store_true",
                        help="adopt mode: git init + initial commit when DIR is not a repo")

    p_go = sub.add_parser("go", help="approve the kickoff plan (creates project/KICKOFF_OK)")
    p_go.add_argument("--project", default=None)

    p_start = sub.add_parser("start", help="checks, team + supervisor + Office, open browser")
    p_start.add_argument("--project", default=None)
    p_start.add_argument("--no-checks", action="store_true")
    p_start.add_argument("--fast", action="store_true", help="skip the screenshot check")
    p_start.add_argument("--commit", action="store_true", help="commit owner changes first")
    p_start.add_argument("--no-supervisor", action="store_true")
    p_start.add_argument("--no-browser", action="store_true")
    p_start.add_argument("--dry-run", action="store_true", help="print every action, change nothing")

    p_stop = sub.add_parser("stop", help="stop after the current step")
    p_stop.add_argument("--project", default=None)
    p_stop.add_argument("--now", action="store_true", help="not supported (close the window for a hard stop)")
    p_stop.add_argument("--all", action="store_true", help="also stop the Office server")

    check = sub.add_parser("check", help="test a Godot project without starting agents")
    check.add_argument("--project")
    check.add_argument("--fast", action="store_true", help="headless checks only")
    check.add_argument("--scenario", action="append", help="repeat to verify multiple scenarios")
    check.add_argument("--out", help="new directory for the report, logs and captures")

    p_status = sub.add_parser("status", help="one-screen health view")
    p_status.add_argument("--project", default=None)

    report = sub.add_parser("report", help="milestone progress, blockers and dependency checks")
    report.add_argument("--project", default=None)
    report.add_argument("--format", choices=("markdown", "json"), default="markdown")

    p_office = sub.add_parser("office", help="start or reuse The Office and open it")
    p_office.add_argument("--project", default=None)
    p_office.add_argument("--no-browser", action="store_true")

    p_ask = sub.add_parser("ask", help="add an owner request (planned within ~30 s)")
    p_ask.add_argument("--project", default=None)
    p_ask.add_argument("text", nargs="+", help="request text")

    p_dec = sub.add_parser("decide", help="list open owner decisions, or answer one (gce decide D-4 B)")
    p_dec.add_argument("--project", default=None)
    p_dec.add_argument("answer", nargs="*", help="decision id and answer, e.g. D-4 B")

    p_pre = sub.add_parser("preflight", help="check fallbacks, alerts, capacity and engine version before a run")
    p_pre.add_argument("--project", default=None)
    p_pre.add_argument("--notify-test", action="store_true", help="send a test decision to your phone")
    p_pre.add_argument("--probe", action="store_true", help="probe every agent")
    p_pre.add_argument("--e2e", action="store_true", help="run the engine e2e test")

    p_play = sub.add_parser("play", help="run play.bat")
    p_play.add_argument("--build", help="launch a recorded Windows build after checking its files")
    builds = sub.add_parser("builds", help="list local Windows exports or record an export or playtest")
    builds.add_argument("--project")
    mode = builds.add_mutually_exclusive_group()
    mode.add_argument("--record", metavar="NAME.exe")
    mode.add_argument("--test", metavar="BUILD_ID")
    builds.add_argument("--scenario", default="")
    builds.add_argument("--result", choices=("pass", "fail"))
    builds.add_argument("--note", default="")
    builds.add_argument("--task", help="link this playtest to a board task")
    builds.add_argument("--criterion", type=int, help="acceptance criterion number, starting at 1")
    release = sub.add_parser("release", help="review project readiness without publishing")
    release.add_argument("--project")
    release.add_argument("--build", help="record ID, defaults to newest")
    release.add_argument("--json", action="store_true")
    upgrade = sub.add_parser("upgrade", help="preview updates to generated engine files")
    upgrade.add_argument("--project")
    action = upgrade.add_mutually_exclusive_group()
    action.add_argument("--apply", action="store_true")
    action.add_argument("--rollback", action="store_true")
    p_play.add_argument("--project", default=None)

    p_demo = sub.add_parser("demo", help="pass through to ops/demo_studio.py")
    p_demo.add_argument("demo_args", nargs=argparse.REMAINDER, help="args for demo_studio.py")

    p_doc = sub.add_parser("doctor", help="run setup.py checks")
    p_doc.add_argument("--project", default=None)
    p_doc.add_argument("--preset", default=None, help="check only this preset's tools")
    return ap


def main(argv: list[str] | None = None) -> int:
    ap = build_parser()
    raw = list(argv) if argv is not None else sys.argv[1:]
    if "demo" in raw:
        # Passthrough: everything after "demo" goes to demo_studio.py verbatim
        # (argparse would reject its flags as unrecognized).
        idx = raw.index("demo")
        a = ap.parse_args(raw[:idx + 1])
        if getattr(a, "cmd", None) == "demo":
            a.demo_args = raw[idx + 1:]
            return cmd_demo(a)
    a = ap.parse_args(argv)
    if not a.cmd:
        for line in overview_lines():
            print(line)
        return 0
    if a.cmd == "init":
        return cmd_init(a)
    if a.cmd == "go":
        return cmd_go(a)
    if a.cmd == "start":
        return cmd_start(a)
    if a.cmd == "stop":
        return cmd_stop(a)
    if a.cmd == "check":
        return cmd_check(a)
    if a.cmd == "status":
        return cmd_status(a)
    if a.cmd == "report":
        return cmd_report(a)
    if a.cmd == "office":
        return cmd_office(a)
    if a.cmd == "ask":
        return cmd_ask(a)
    if a.cmd == "decide":
        return cmd_decide(a)
    if a.cmd == "preflight":
        return cmd_preflight(a)
    if a.cmd == "upgrade":
        return cmd_upgrade(a)
    if a.cmd in ("builds", "release") or (a.cmd == "play" and a.build):
        return cmd_builds(a)
    if a.cmd == "play":
        return cmd_play(a)
    if a.cmd == "demo":
        return cmd_demo(a)
    if a.cmd == "doctor":
        return cmd_doctor(a)
    ap.error(f"unknown command {a.cmd}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
