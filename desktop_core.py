"""Local desktop operations. No agent execution or credential collection."""
from pathlib import Path
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading

from ops.package_preview import ROOT, GAMES, read_files, starter

TEAMS = {"Local only": "", "Claude Code": "claude-only", "OpenCode": "free",
         "Mixed team": "default"}
TOOLS = {
    "godot": ("Godot 4.7", "Edit and run projects", "https://godotengine.org/download/windows/"),
    "git": ("Git", "Create team projects", "https://git-scm.com/download/win"),
    "python": ("Python 3.11+", "Run a live team later", "https://www.python.org/downloads/windows/"),
    "claude": ("Claude Code", "Anthropic agent", "https://claude.com/product/claude-code"),
    "codex": ("Codex", "OpenAI agent", "https://developers.openai.com/codex/cli/"),
    "opencode": ("OpenCode", "Multi-provider agent", "https://opencode.ai/"),
}


def detect():
    # PATH visibility is separate from authentication and model access.
    return {key: shutil.which(key) or (shutil.which("godot_console") if key == "godot" else None)
            for key in TOOLS}


def agents(preset):
    if not preset:
        return {}
    if preset not in TEAMS.values():
        raise ValueError("Choose a listed team.")
    return json.loads((ROOT / "presets" / (preset + ".json")).read_text(encoding="utf-8"))["agents"]


def check_destination(parent, name, pitch):
    if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,47}", name)
            or name != name.strip() or (os.path.isreserved(name) if hasattr(os.path, "isreserved") else Path(name).is_reserved())):
        raise ValueError("Use 1–48 letters, digits, spaces, hyphens or underscores. Start with a letter or digit.")
    if not pitch.strip() or len(pitch) > 220 or any(c in pitch for c in '"\\{}\r\n'):
        raise ValueError("Enter a short pitch without double quotes, braces or backslashes.")
    if not str(parent).strip() or not Path(parent).is_absolute() or not Path(parent).is_dir():
        raise ValueError("Choose an existing parent folder.")
    dest = Path(parent).resolve() / name
    if dest.is_relative_to(ROOT) or dest.exists() or dest.is_symlink():
        raise ValueError("Pick a new name outside the engine. Existing folders are never replaced.")
    return dest


def create(parent, name, pitch, key, preset="", models=None, lanes=None, graphics="", design="", fallback=True, stop_first=False):
    dest = check_destination(parent, name, pitch)
    if key and key not in GAMES:
        raise ValueError("Unknown starter.")
    specs = agents(preset)
    # Build next to the destination so the final rename stays on one volume.
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix="gce-") as work:
        project = Path(work) / name
        if specs:
            import gce
            if not detect()["git"]:
                raise ValueError("Install Git for a team project or select Local only.")
            args = ["init", "--project", str(project), "--name", name, "--pitch=" + pitch,
                    "--preset", preset, "--yes"]
            if key:
                args += ["--starter", key]
            options = gce.build_parser().parse_args(args)
            if graphics or design:
                brief = Path(work) / "graphics.md"
                brief.write_text(pitch + "\n\n" + design + "\n\n### Owner's graphics brief\n\n" + graphics, encoding="utf-8")
                options.brief = str(brief)
            if lanes is not None and (type(lanes) is not int or not 1 <= lanes <= 4):
                raise ValueError("Choose 1 to 4 lanes.")
            options.lanes = lanes
            options.fallback_enabled = fallback
            options.stop_first = stop_first
            options.models = {k: v for k, v in (models or {}).items() if k in specs and v != specs[k]["model"]}
            if gce.cmd_init(options):
                raise RuntimeError("Project creation failed. Check Git, folder permissions and free space.")
        else:
            for rel, content in starter(read_files(), key, name, pitch).items():
                path = project / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content)
            if design:
                (project / "GAME_BRIEF.md").write_text(f"# {name}\n\n{pitch}\n\n{design}\n", encoding="utf8")
            if graphics:
                (project / "ART_GUIDE.md").write_text("# Graphics brief\n\n" + graphics + "\n", encoding="utf-8")
        if dest.exists():
            raise FileExistsError(dest)
        project.rename(dest)
    return dest


def office():
    from template.office import server
    sys.path.insert(0, str(server.HERE))
    server.DEMO = True
    http = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    return http


def game_path(key):
    return ROOT / "games" / (GAMES[key][0].replace(" ", "") + ".exe")


def play(key, smoke=False):
    exe = game_path(key)
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    with tempfile.TemporaryDirectory(prefix="gce-play-") as work:
        if exe.is_file():
            cmd = [str(exe)]
        else:
            godot = detect()["godot"]
            if not godot:
                raise ValueError("Source mode requires Godot. Open Tools for the download link.")
            for rel, data in starter(read_files(), key).items():
                path = Path(work) / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            cmd = [godot, "--path", str(Path(work) / "game")]
            subprocess.run(cmd + ["--headless", "--import"], check=True, timeout=180, creationflags=flags)
        if smoke:
            log = Path(work) / "run.log"
            subprocess.run(cmd + ["--headless", "--log-file", str(log), "--", "--scenario=controls",
                                  "--quit-frames=20"], check=True, timeout=60, creationflags=flags)
            text = log.read_text(encoding="utf-8")
            if key.upper() + " CONTROLS PASSED" not in text or "ERROR:" in text:
                raise RuntimeError(text[-1200:])
        else:
            subprocess.run(cmd, check=True, creationflags=flags)
