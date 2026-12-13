"""Package a reviewed source snapshot and a playable Godot starter without local state."""
import argparse
from hashlib import sha256
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "ops/preview-files.txt"


def read_files(root=ROOT):
    files = {}
    names = (root / MANIFEST).read_text(encoding="utf-8").splitlines()
    for name in names:
        relative = PurePosixPath(name)
        path = root / name
        if (not name or relative.is_absolute() or "\\" in name or ":" in name
                or ".." in relative.parts or name != relative.as_posix()
                or path.resolve() != root.resolve() / name
                or any(p.lower() in {".git", ".gce", "__pycache__", ".godot", ".env", "config.local.json"}
                       for p in relative.parts)):
            raise ValueError(f"Invalid preview path: {name}")
        if name in files:
            raise ValueError(f"Duplicate preview path: {name}")
        files[name] = path.read_bytes()
    return files


def write_zip(dest, prefix, files):
    """Stable timestamps and sorted paths keep source archives reproducible."""
    with zipfile.ZipFile(dest, "w") as out:
        for name, body in sorted(files.items()):
            info = zipfile.ZipInfo(prefix + "/" + name)
            info.external_attr = 0o100644 << 16
            out.writestr(info, body, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    with zipfile.ZipFile(dest) as check:
        if check.testzip():
            raise ValueError("Archive CRC check failed")


GAMES = {
    "glowline": ("Glowline", "Restore light to twelve mountain valleys."),
    "starferry": ("Star Ferry", "Deliver twelve stars while avoiding storms."),
}


def starter(files, key="glowline", name=None, pitch=None):
    title, description = GAMES[key] if key else ("My Game", "My first project")
    name = name or title
    pitch = pitch or description
    result = {"LICENSE": files["LICENSE"]}
    if key:
        result["README.md"] = files[f"starters/{key}/{key.upper()}.md"]
    for prefix in ("template/game/", f"starters/{key}/game/"):
        for path, content in files.items():
            if not path.startswith(prefix):
                continue
            rel = path[len(prefix):]
            if rel in {"export_presets.cfg", "project.godot", "scenes/ui/title_screen.tscn"}:
                content = content.replace(b"{{GAME_NAME_UPPER}}", name.upper().encode())
                content = content.replace(b"{{GAME_NAME}}", name.encode()).replace(b"{{EXE_NAME}}", name.replace(" ", "").encode())
                content = content.replace(b"{{PITCH}}", pitch.encode())
            result["game/" + rel] = content
    return result


def windows_package(work, source, engine, key='glowline'):
    """Build from the extracted archive. Reject script failures even if the engine returns zero."""
    with zipfile.ZipFile(source) as z:
        z.extractall(work)
    title = GAMES[key][0].replace(" ", "")
    marker = key.upper() + " CONTROLS PASSED"
    game = work / title / "game"
    builds = game.parent / "builds"
    builds.mkdir()
    def run(*args, marker=None, executable=engine):
        proc = subprocess.run([str(executable), "--headless", "--path", str(game), *map(str, args)],
                              cwd=work, timeout=180, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
        log = proc.stdout
        if (proc.returncode or "SCRIPT ERROR" in log or "Parse Error" in log
                or ("ERROR:" in log and "res://tests/run_tests.gd" not in args)
                or (marker and marker not in log)):
            raise RuntimeError(log[-3500:] or f"Exit code {proc.returncode}")
        return log

    run("--import")
    tests = run("--script", "res://tests/run_tests.gd", marker=" passed, 0 failed")
    if "TESTS: 0 passed" in tests:
        raise RuntimeError("No Godot tests were discovered")
    print(next(line for line in tests.splitlines() if line.startswith("TESTS:")))
    scenes = ("default", "daily", "summit", "restored", "controls") if key == "glowline" else ("default", "controls")
    for scene in scenes:
        run("--", "--scenario=" + scene, "--quit-frames=20",
            marker=marker if scene == "controls" else f"scenario '{scene}' applied")
    notices = work / "Godot-notices.txt"
    run("--script", ROOT / "ops/godot_notices.gd", "--", notices)
    exe = builds / (title + ".exe")
    log = run("--export-release", "Windows Desktop", exe)
    if not exe.exists() or "ERROR:" in log:
        raise RuntimeError(log[-2800:])
    # Run the exported executable in isolation from the development project.
    standalone = work / "standalone"
    standalone.mkdir()
    shutil.copyfile(exe, standalone / exe.name)
    smoke = subprocess.run([str(standalone / exe.name), "--headless", "--log-file",
                            str(work / "export.log"), "--", "--scenario=controls", "--quit-frames=20"],
                           cwd=standalone, timeout=45, capture_output=True)
    output = (work / "export.log").read_text(encoding="utf-8", errors="replace")
    if smoke.returncode or marker not in output or "ERROR:" in output:
        raise RuntimeError(output[-3000:])
    if key != "glowline":
        return {exe.name: exe.read_bytes(), "GODOT-NOTICES.txt": notices.read_bytes()}
    return {exe.name: exe.read_bytes(), "GODOT-NOTICES.txt": notices.read_bytes(),
            "LICENSE": (game.parent / "LICENSE").read_bytes(),
            "PLAY.txt": ("Extract this folder and open Glowline.exe on Windows x64.\r\n"
                         "Click to rotate. Right-click to reverse. H hints, U undoes, R resets. Esc exits.\r\n"
                         "Progress is saved locally. No account, agent or installer required.\r\n").encode()}


def package(output, windows=False, engine="godot_console"):
    files = read_files()
    names = ["GCE-Preview.zip", "Glowline-Source.zip"]
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        write_zip(work / names[0], "GCE-Preview", files)
        write_zip(work / names[1], "Glowline", starter(files))
        if windows:
            assets = windows_package(work, work / names[1], engine)
            names.append("Glowline-Windows.zip")
            write_zip(work / names[-1], "Glowline", assets)
        hashes = []
        for name in names:
            digest = sha256((work / name).read_bytes()).hexdigest()
            hashes.append(f"{digest}  {name}")
            print(name, digest)
        (work / "SHA256SUMS.txt").write_text("\n".join(hashes) + "\n", encoding="ascii", newline="\n")
        for name in names + ["SHA256SUMS.txt"]:
            shutil.copyfile(work / name, output / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="dedicated destination for preview files")
    parser.add_argument("--windows", action="store_true", help="also test and export the starter on Windows")
    parser.add_argument("--godot", default="godot_console")
    args = parser.parse_args()
    if args.windows and os.name != "nt":
        parser.error("Windows export verification requires Windows")
    package(args.out, args.windows, args.godot)

