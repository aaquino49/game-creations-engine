#!/usr/bin/env python3
"""One-step setup for the Game Creations Engine (run once per machine; safe to re-run).

  python setup.py                 check tools, install the /ai-game-studio Claude Code skill
  python setup.py --check-only --preset free   check only the tools the 'free' preset needs
  python setup.py --demo          ...then open The Office in demo mode to see the team view without running agents

Checks every tool the studio uses and prints the exact install command for anything missing. By default,
installs the Claude Code skill and attempts to register the gce command. Use --check-only for diagnostics.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parent
sys.path.insert(0, str(ENGINE / "scripts"))
try:
    from scaffold import available_presets as _available_presets, resolve_preset_path as _resolve_preset_path
except Exception:  # noqa: BLE001 -- setup must still run when the scaffold import fails
    _available_presets = None
    _resolve_preset_path = None
# (command, version args, required?, what it's for, how to install)
TOOLS = [
    ("git", ["--version"], True, "version control for every game", "winget install Git.Git"),
    ("godot_console", ["--version"], True, "the game engine (headless checks)", "winget install GodotEngine.GodotEngine"),
    ("claude", ["--version"], True, "Claude Code: the quarterback (plans, reviews)",
     "npm install -g @anthropic-ai/claude-code   (then run `claude` once to log in)"),
    ("opencode", ["--version"], True, "OpenCode: runs the coding models",
     "npm install -g opencode-ai   (then `opencode auth login` for any paid provider)"),
    ("codex", ["--version"], False, "Codex CLI: QA + image-generated art",
     "npm install -g @openai/codex   (then run `codex` once to log in)"),
    ("node", ["--version"], False, "needed to install the CLIs above", "winget install OpenJS.NodeJS.LTS"),
]

KIND_TO_CMD = {"claude": "claude", "opencode": "opencode", "codex": "codex"}


def preset_kinds(preset: dict) -> set[str]:
    """Agent kinds a preset uses (claude / opencode / codex / cmd). Pure, no subprocess."""
    kinds = set()
    for spec in (preset.get("agents") or {}).values():
        if isinstance(spec, dict):
            k = spec.get("kind")
        else:
            s = str(spec)
            if "@" in s:
                s = s.rpartition("@")[0]
            k = s.partition(":")[0].strip()
        if k:
            kinds.add(k)
    return kinds


def preset_needs_godot(preset: dict) -> bool:
    """Presets need the Godot headless checks unless they opt out with needs_godot: false."""
    if not isinstance(preset, dict):
        return True
    v = preset.get("needs_godot", True)
    return bool(v)


def required_commands(preset: dict | None) -> list[str]:
    """Required tool commands for a preset (pure, no subprocess). None means the default lineup.

    Always: git. Plus godot_console unless the preset opts out. Plus only the CLIs
    the preset's agent kinds use (claude / opencode / codex). python is checked separately.
    """
    if preset is None:
        return [cmd for cmd, _a, req, _w, _h in TOOLS if req]
    kinds = preset_kinds(preset)
    need = {"git"}
    if preset_needs_godot(preset):
        need.add("godot_console")
    for k in kinds:
        if k in KIND_TO_CMD:
            need.add(KIND_TO_CMD[k])
    return sorted(need)


def runnable_presets() -> list[str]:
    """Preset names whose required CLIs are installed (pure filesystem check via PATH, no version calls)."""
    if _available_presets is None:
        return []
    out = []
    for name in _available_presets():
        try:
            preset = json.loads((ENGINE / "presets" / f"{name}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        kinds = preset_kinds(preset)
        cmds = [KIND_TO_CMD[k] for k in kinds if k in KIND_TO_CMD]
        if all(shutil.which(c) for c in cmds):
            out.append(name)
    return out


def load_preset_arg(ref: str | None) -> tuple[dict | None, str | None]:
    """Load --preset NAME-or-path. Returns (preset_dict_or_None, display_name). Errors exit with the available list."""
    if not ref:
        return None, None
    path = None
    if _resolve_preset_path is not None:
        try:
            path = _resolve_preset_path(ref)
        except SystemExit as e:
            raise SystemExit(e)
    else:
        p = Path(ref)
        if p.exists():
            path = p
        else:
            cand = ENGINE / "presets" / (ref[:-5] if ref.endswith(".json") else ref + ".json" if not ref.endswith(".json") else ref)
            if cand.is_file():
                path = cand
    if path is None:
        raise SystemExit(f"unknown preset '{ref}'")
    try:
        preset = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise SystemExit(f"cannot read preset '{ref}': {e}")
    return preset, Path(path).stem


def version(cmd: str, args: list[str]) -> str | None:
    exe = shutil.which(cmd)
    if not exe:
        return None
    try:
        out = subprocess.run([exe] + args, capture_output=True, text=True, timeout=30)
        return ((out.stdout or out.stderr).strip().splitlines() or ["installed"])[0][:60]
    except Exception:  # noqa: BLE001
        return "installed (version check failed)"


def gce_shim_content(engine: Path | str) -> str:
    """Pure: the gce.cmd shim body for an engine folder."""
    return f'@python "{Path(engine) / "gce.py"}" %*'


def choose_gce_target(scripts_dir: str, windowsapps_dir: str, path_value: str) -> str | None:
    """Pure: first candidate folder that appears on PATH (order: scripts, WindowsApps)."""
    entries = [p for p in (path_value or os.environ.get("PATH", "")).split(os.pathsep) if p.strip()]
    norm = [os.path.normcase(os.path.normpath(p)) for p in entries]
    for cand in (scripts_dir, windowsapps_dir):
        if not cand:
            continue
        if os.path.normcase(os.path.normpath(cand)) in norm:
            return cand
    return None


def install_gce_command() -> bool:
    """Write the gce.cmd shim into the first writable folder on PATH. Re-running updates it."""
    import sysconfig

    try:
        scripts = sysconfig.get_path("scripts") or ""
    except Exception:  # noqa: BLE001
        scripts = ""
    local = os.environ.get("LOCALAPPDATA", "")
    windowsapps = str(Path(local) / "Microsoft" / "WindowsApps") if local else ""
    shim = gce_shim_content(ENGINE)
    path_value = os.environ.get("PATH", "")
    # First writable folder on PATH, in order.
    for cand in (scripts, windowsapps):
        if not cand:
            continue
        on_path = choose_gce_target(cand, cand, path_value) == cand
        if not on_path:
            continue
        try:
            Path(cand).mkdir(parents=True, exist_ok=True)
            dest = Path(cand) / "gce.cmd"
            dest.write_text(shim + "\n", encoding="utf-8")
            if shutil.which("gce"):
                print(f"  gce command installed at {dest}")
                return True
            print(f"  wrote {dest} but `gce` is not on PATH yet (open a new terminal)")
            return True
        except OSError:
            continue
    print(f'  could not install `gce` on PATH; use the fallback: python "{ENGINE / "gce.py"}"')
    return False


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preset", default=None, help="check only the tools this preset needs (bare name or path)")
    ap.add_argument("--demo", action="store_true", help="open The Office in demo mode after checking")
    ap.add_argument("--no-gce", action="store_true", help="skip installing the gce command")
    ap.add_argument("--check-only", action="store_true", help="report tools without installing anything or opening the demo")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    a = parse_args(argv)
    preset, preset_name = load_preset_arg(a.preset) if a.preset else (None, None)
    required = set(required_commands(preset)) if preset is not None else None
    label = f"Game Creations Engine setup ({(ENGINE / 'VERSION').read_text().strip()}) at {ENGINE}"
    if preset_name:
        label += f" [--preset {preset_name}]"
    print(label + "\n")
    ok = sys.version_info >= (3, 11)
    print(f"  {'OK' if ok else 'MISSING':<9}{'python':<15}{sys.version.split()[0]}"
          + ("" if ok else "   -> winget install Python.Python.3.12"))
    missing_required = 0 if ok else 1
    for cmd, args, default_req, why, how in TOOLS:
        req = (cmd in required) if required is not None else default_req
        v = version(cmd, args)
        if v:
            print(f"  {'OK':<9}{cmd:<15}{v}")
        else:
            missing_required += req
            print(f"  {'MISSING' if req else 'optional':<9}{cmd:<15}{why}\n{'':<26}-> {how}")
    if sys.platform != "win32":
        print("\n  Note: the batch files assume Windows 11; see docs/other_engines.md to adapt.")

    if a.check_only:
        return int(bool(missing_required))
    print(flush=True)
    subprocess.run([sys.executable, str(ENGINE / "skill" / "install_skill.py")], check=False)
    if not a.no_gce:
        install_gce_command()

    print("\nNext steps:")
    if missing_required:
        print(f"  1. Install the {missing_required} missing tool(s) above, then run `python setup.py` again.")
    print("  - Open Claude Code in an empty folder and type /ai-game-studio (or describe the game you want).")
    print("  - Preview the live team view any time: python template/office/server.py --demo")
    if preset is None:
        runnable = ", ".join(runnable_presets()) or "none yet (install a CLI above)"
        print(f"  - Presets you can run now: {runnable}")
    else:
        runnable = ", ".join(runnable_presets()) or "none yet"
        print(f"  - Presets you can run now: {runnable}")
    print("  - Full guide: README.md")
    if a.demo or "--demo" in (argv if argv is not None else sys.argv):
        subprocess.Popen([sys.executable, str(ENGINE / "template" / "office" / "server.py"), "--demo"])
        print("  - Office demo: http://localhost:8765/ and http://localhost:8765/themes/?view=robots")
        print("  - For a live run with dummy agents: python ops/demo_studio.py")
    return 1 if missing_required else 0


if __name__ == "__main__":
    sys.exit(main())
