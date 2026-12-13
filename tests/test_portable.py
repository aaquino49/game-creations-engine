"""Portability guard: no absolute per-user paths or personal emails in tracked text files.

Over `git ls-files` text files, fail on an absolute per-user path
([A-Za-z]:[\\/]Users[\\/]<name> where name is not <you>, you, me, Public)
and on any personal Gmail address. Use Path.home(), paths relative to the
engine, or <you> in docs.
"""
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USER_PATH_RE = re.compile(r"[A-Za-z]:[\\/]Users[\\/]([^\s\"'<>:/\\|?*]+)")
ALLOWED_NAMES = {"<you>", "you", "me", "Public"}
GMAIL_RE = re.compile(r"@gmail\.com", re.IGNORECASE)
# Binary / generated artefacts that are never scanned as text.
SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".woff", ".woff2", ".ttf",
                 ".otf", ".exe", ".dll", ".zip", ".pyc", ".gd", ".tscn", ".import", ".mp3", ".wav", ".ogg"}


def tracked_files() -> list[Path]:
    manifest = ROOT / "ops" / "preview-files.txt"
    if not (ROOT / ".git").exists() and manifest.is_file():
        return [ROOT / line for line in manifest.read_text(encoding="utf-8").splitlines() if line]
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True)
    return [ROOT / line for line in out.stdout.splitlines() if line.strip()]


def check_file(path: Path) -> list[str]:
    if path.suffix.lower() in SKIP_SUFFIXES:
        return []
    try:
        text = path.read_text(encoding="utf-8", errors="strict")
    except (OSError, ValueError, UnicodeDecodeError):
        return []
    hits = []
    for i, line in enumerate(text.splitlines(), 1):
        for m in USER_PATH_RE.finditer(line):
            if m.group(1) not in ALLOWED_NAMES:
                hits.append(f"{path.relative_to(ROOT)}:{i}: per-user path {m.group(0)}")
                break
        if GMAIL_RE.search(line):
            hits.append(f"{path.relative_to(ROOT)}:{i}: personal Gmail address")
    return hits


class PortableTest(unittest.TestCase):
    def test_no_per_user_paths_or_gmail(self):
        problems = []
        for f in tracked_files():
            problems.extend(check_file(f))
        self.assertEqual(problems, [], f"portability violations:\n" + "\n".join(problems[:30]))


if __name__ == "__main__":
    unittest.main()
