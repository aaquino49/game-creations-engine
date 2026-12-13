"""Produce a single Windows x64 app from the reviewed source and two verified exports."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from package_preview import GAMES, ROOT, read_files, starter, windows_package, write_zip


def build(output, godot):
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    files = read_files()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        bundle = work / "bundle"
        for name, content in files.items():
            path = bundle / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        games = bundle / "games"
        games.mkdir()
        for key, (title, _) in GAMES.items():
            job = work / key
            job.mkdir()
            archive = job / "game.zip"
            write_zip(archive, title.replace(" ", ""), starter(files, key))
            for name, data in windows_package(job, archive, godot, key).items():
                (games / name).write_bytes(data)
        shutil.copyfile(Path(sys.base_prefix) / "LICENSE.txt", bundle / "PYTHON-LICENSE.txt")
        shutil.copyfile(Path(sys.base_prefix) / "tcl/tk8.6/license.terms", bundle / "TK-LICENSE.txt")
        subprocess.run([sys.executable, "-m", "PyInstaller", "--onefile", "--windowed", "--noupx",
                        "--clean", "--name", "Game Creations Engine", "--distpath", str(output),
                        "--paths", str(bundle / "template/office"), "--add-data", f"{bundle};.",
                        str(bundle / "desktop.py")], cwd=work, check=True)
        for path in [bundle / "PYTHON-LICENSE.txt", bundle / "TK-LICENSE.txt", games / "GODOT-NOTICES.txt",
                     bundle / "LICENSE", *sorted((bundle / "template/office/assets").glob("LICENSE*"))]:
            shutil.copy2(path, output)
    exe = output / "Game Creations Engine.exe"
    subprocess.run([str(exe), "--self-test"], cwd=output, check=True, timeout=180)
    isolated = dict(os.environ, PATH=str(Path(os.environ["SystemRoot"]) / "System32"))
    isolated.pop("PYTHONPATH", None)
    subprocess.run([str(exe), "--self-test"], cwd=output, env=isolated, check=True, timeout=180)
    print("Desktop smoke checks passed with regular and system-only PATH", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--godot", default="godot_console")
    args = parser.parse_args()
    build(args.out, args.godot)
