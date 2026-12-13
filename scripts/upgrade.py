"""Preview reversible updates to generated Office and orchestration files."""
import base64
import hashlib
import json
from pathlib import Path
import re
import uuid

TEMPLATE = Path(__file__).resolve().parents[1] / "template"
LOCK = "orchestrator/template-lock.json"
BACKUP = "project/.gce/last-upgrade.json"
MACHINERY = {"orchestrator/orchestrator.py", "orchestrator/supervisor.py", "project/PROTOCOL.md"}


def files(template):
    for path in sorted((template / "office").rglob("*")):
        if (path.is_file() and "__pycache__" not in path.parts
                and path.suffix in {".js", ".py", ".html", ".css", ".png", ".txt", ".woff2"}):
            yield path.relative_to(template).as_posix()
    yield from sorted(MACHINERY)


def target(root, name):
    path = root / name
    if path.resolve() != root.resolve() / name or path.is_symlink():
        raise ValueError(f"Linked file or folder: {name}")
    return path


def encoded(data):
    return (json.dumps(data, indent=2, sort_keys=True) + "\n").encode()


def hash_bytes(data):
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def initialize(root, template, name, exe, slug):
    hashes = {rel: hash_bytes(target(root, rel).read_bytes()) for rel in files(template)}
    target(root, LOCK).write_bytes(encoded({"game": name, "exe": exe, "slug": slug, "files": hashes}))


def render(template, rel, lock, root):
    data = target(template, rel).read_bytes()
    if rel not in MACHINERY:
        return data
    text = data.decode("utf-8").replace("\r\n", "\n")
    for token, key in (("GAME_NAME", "game"), ("SLUG", "slug"), ("EXE_NAME", "exe")):
        text = text.replace("{{" + token + "}}", lock[key])
    if rel == "project/PROTOCOL.md":
        if __package__:
            from .scaffold import team_table
        else:
            from scaffold import team_table
        cfg = json.loads((root / "orchestrator/config.json").read_text(encoding="utf-8-sig"))
        text = text.replace("{{TEAM_TABLE}}", team_table(cfg))
    if re.search(r"\{\{[A-Z_]+\}\}", text):
        raise ValueError(f"Unresolved placeholders in {rel}")
    return text.encode()


def current(path):
    return path.read_bytes() if path.exists() else None


def preview(root):
    original = current(target(root, LOCK))
    if original is None:
        # For older projects, only replace Office files that match a known engine snapshot.
        lock = json.loads(Path(__file__).with_name("legacy-office.json").read_bytes())
    else:
        lock = json.loads(original)
    hashes = lock["files"]
    changes, conflicts = {}, []
    for rel in files(TEMPLATE):
        if lock.get("office_only") and rel in MACHINERY:
            continue
        before = current(target(root, rel))
        after = render(TEMPLATE, rel, lock, root)
        old = hash_bytes(before) if before is not None else None
        new = hash_bytes(after)
        if old != new:
            if old != hashes.get(rel):
                conflicts.append(rel)
                continue
            changes[rel] = (before, after)
        hashes[rel] = new
    if changes:
        changes[LOCK] = (original, encoded(lock))
    return changes, conflicts, lock.get("office_only", False)


def replace(path, data):
    if data is None:
        path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name("." + uuid.uuid4().hex + ".tmp")
    try:
        tmp.write_bytes(data)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def transact(root, changes):
    done = []
    try:
        for rel, (before, after) in changes.items():
            path = target(root, rel)
            if current(path) != before:
                raise ValueError(f"File changed during upgrade: {rel}")
            replace(path, after)
            done.append(rel)
    except Exception:
        for rel in reversed(done):
            before, after = changes[rel]
            path = target(root, rel)
            if current(path) == after:
                replace(path, before)
        raise


def apply(root, changes):
    entries = {rel: {"before": base64.b64encode(before).decode() if before is not None else None,
                     "after": hashlib.sha256(after).hexdigest()} for rel, (before, after) in changes.items()}
    backup = target(root, BACKUP)
    transact(root, {BACKUP: (current(backup), encoded(entries)), **changes})


def rollback(root):
    backup = target(root, BACKUP)
    raw = backup.read_bytes()
    entries = json.loads(raw)
    allowed = set(files(TEMPLATE)) | {LOCK}
    changes = {}
    for rel, entry in entries.items():
        if rel not in allowed:
            raise ValueError("Backup contains an unmanaged path")
        data = current(target(root, rel))
        if data is None or hashlib.sha256(data).hexdigest() != entry["after"]:
            raise ValueError(f"Changed since upgrade: {rel}. Nothing restored.")
        before = entry["before"]
        changes[rel] = (data, base64.b64decode(before, validate=True) if before is not None else None)
    transact(root, {**changes, BACKUP: (raw, None)})
    return len(changes)

