"""Local first-run menu. No global installation or agent launch."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def tools():
    return {"Godot 4.7": shutil.which("godot_console") or shutil.which("godot"),
            "Git": shutil.which("git")}


def check():
    print("Python", sys.version.split()[0], " /  Office demo ready")
    for name, path in tools().items():
        if path:
            proc = subprocess.run([path, "--version"], capture_output=True, text=True, timeout=20)
            print(name, (proc.stdout or proc.stderr).strip() if not proc.returncode else "version check failed")
        else:
            print(name, "missing. See START-HERE.md")
    print("Glowline needs Godot. Editable projects also need Git.")


def play():
    from ops.package_preview import starter
    godot = tools()["Godot 4.7"]
    if not godot:
        print("Install Godot 4.7.2 and put godot_console on PATH. See START-HERE.md.")
        return 1
    with tempfile.TemporaryDirectory(prefix="glowline-") as tmp:
        # Read only the game files. A source download needs no Git metadata.
        files = {"LICENSE": (ROOT / "LICENSE").read_bytes()}
        names = (ROOT / "ops/preview-files.txt").read_text(encoding="utf-8").splitlines()
        for name in names:
            if name.startswith(("template/game/", "starters/glowline/")):
                path = (ROOT / name).resolve()
                if not path.is_relative_to(ROOT) or ".." in Path(name).parts:
                    raise ValueError("Invalid starter path")
                files[name] = path.read_bytes()
        for name, data in starter(files).items():
            path = Path(tmp) / name
            if not path.resolve().is_relative_to(Path(tmp).resolve()):
                raise ValueError("Invalid starter destination")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        game = [godot, "--path", str(Path(tmp) / "game")]
        print("Preparing Glowline. Close the game to return.", flush=True)
        subprocess.run([*game, "--headless", "--import"], check=True, timeout=180)
        return subprocess.run(game).returncode


def run(choice):
    if choice == "demo":
        print("Close this terminal or press Ctrl+C to stop the demo.", flush=True)
        return subprocess.run([sys.executable, str(ROOT / "template/office/server.py"), "--demo"]).returncode
    if choice == "check":
        check()
        return 0
    if choice == "play":
        return play()
    if not tools()["Git"]:
        print("Install Git for Windows first. See START-HERE.md.")
        return 1
    dest = input("New project folder (leave blank to cancel): ").strip().strip('"')
    if not dest:
        return 0
    folder = Path(dest).expanduser().resolve()
    if folder.is_relative_to(ROOT):
        print("Choose a folder outside the downloaded engine.")
        return 1
    cmd = [sys.executable, str(ROOT / "gce.py"), "init", "--project", str(folder)]
    if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        print("Choose a new or empty directory.")
        return 1
    if choice == "starter":
        cmd.extend(["--starter", "glowline", "--yes"])
    result = subprocess.run(cmd, cwd=ROOT)
    if not result.returncode:
        print("Project folder:", folder)
        print("Open game/project.godot in Godot. See START-HERE.md before starting agents.")
    return result.returncode


def main():
    if sys.version_info < (3, 11):
        print("Python 3.11 or newer is required.")
        return 1
    choices = ["demo", "play", "starter", "new", "check"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", nargs="?", choices=choices)
    args = parser.parse_args()
    while True:
        try:
            mode = args.mode
            if not mode:
                print("\nGAME CREATIONS ENGINE\n"
                      "  1  Explore the Office demo\n  2  Play Glowline\n"
                      "  3  Create an editable Glowline project\n  4  Create a new game project\n"
                      "  5  Check local tools\n  0  Exit")
                key = input("Choose 0-5: ").strip()
                if key == "0":
                    return 0
                if key not in ("1", "2", "3", "4", "5"):
                    continue
                mode = choices[int(key)-1]
            code = run(mode)
        except (EOFError, KeyboardInterrupt):
            return 0
        except (OSError, subprocess.SubprocessError, ValueError) as error:
            print("Could not finish:", error, "\nSee START-HERE.md for help.")
            code = 1
        if args.mode:
            return code


if __name__ == "__main__":
    sys.exit(main())
