"""Offline acceptance test for a source or frozen desktop build."""
from pathlib import Path
import json
import tempfile
import traceback
import tkinter as tk
import urllib.request

import desktop_core as core


def verify(app):
    def widgets(parent):
        for child in parent.winfo_children():
            yield child
            yield from widgets(child)

    def click(title):
        next(w for w in widgets(app.root) if isinstance(w, tk.Button) and w["text"] == title).invoke()

    def fit():
        app.root.update_idletasks()
        for w in widgets(app.root):
            if isinstance(w, (tk.Button, tk.Entry)) and (w.winfo_width() <= 1 or w.winfo_height() < w.winfo_reqheight() or
                    w.winfo_rooty() + w.winfo_height() > app.root.winfo_rooty() + app.root.winfo_height()):
                raise RuntimeError("Control clipped on " + w.winfo_class())

    app.root.withdraw()
    try:
        app.root.geometry("900x640")
        app.root.deiconify()
        app.root.update()
        fit()
        click("Tutorial")
        for _ in range(3):
            click("┃")
        click("Next step")
        click("Make my first game")
        fit()
        with tempfile.TemporaryDirectory() as tmp:
            app.parent.set(tmp)
            click("Choose team")
            for title in core.TEAMS:
                click(title)
                fit()
            for key in ["", *core.GAMES]:
                dest = core.create(tmp, key or "Blank", "Sample game", key)
                assert (dest / "game/project.godot").is_file()
                assert not (dest / "orchestrator").exists()
                if key:
                    core.play(key, smoke=True)
            if core.detect()["git"]:
                project = core.create(tmp, "Team", "My game", "starferry", "claude-only", {"qa_lead": "sample-id"})
                data = json.loads((project / "orchestrator/config.json").read_text(encoding="utf-8"))
                assert "sample-id" in data["agents"]["qa_lead"]["cmd"]
        click("Tools")
        fit()
        app.http = core.office()
        for path in ["/", "/api/state", "/api/board", "/themes/", "/themes/app.js"]:
            with urllib.request.urlopen(f"http://127.0.0.1:{app.http.server_port}{path}", timeout=8) as r:
                assert r.status == 200 and len(r.read()) > 50
    except BaseException:
        with tempfile.NamedTemporaryFile(mode="w", prefix="gce-check-", suffix=".log", delete=False) as log:
            traceback.print_exc(file=log)
        raise SystemExit(1)
    finally:
        app.close()
