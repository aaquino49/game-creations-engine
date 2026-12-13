"""Offline acceptance test for a source or frozen desktop build."""
from pathlib import Path
import json
import tempfile
import time
import traceback
import tkinter as tk
import urllib.request

import desktop_core as core


def check_ai(app, tmp, click, fit):
    """Exercise the real wizard and build pipeline without credentials or provider traffic."""
    import ai_providers
    from tests.test_ai_game import SAMPLE

    ai = app.ai
    ai.provider.set("Ollama")
    ai.lanes.set("4")
    ai.name.set("AI test")
    ai.parent.set(tmp)
    ai.idea = "Click to move a square"
    ai.graphics.details = "Use a green square on a dark blue background."
    original = ai_providers.complete

    def wait():
        deadline = time.monotonic() + 10
        while app.busy and time.monotonic() < deadline:
            app.root.update()
            time.sleep(.02)
        assert not app.busy

    try:
        ai_providers.complete = lambda *args: (SAMPLE, 1, 1)
        for action in ["Create with AI", "Continue", "Choose graphics", "Connect a model", "Test connection",
                       "Use for all roles", "Quality", "Advanced settings", "Review build", "Edit team",
                       "Review build", "Approve and start build", "Approve and build"]:
            if action == "Approve and start build":
                assert not ai.build.usage and not ai.dest.exists()
            click(action)
            wait()
            fit()
        result = Path(tmp) / "AI test"
        assert (result / "Play.html").is_file()
        report = json.loads((result / "build.json").read_bytes())
        assert len(report["usage"]) == 6
        assert ai.graphics.details in report["graphics"]
    finally:
        ai_providers.complete = original
    click("Home")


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
                raise RuntimeError("Control clipped on " + w.winfo_class() + str(w.cget("text") if isinstance(w, tk.Button) else w))

    app.root.withdraw()
    try:
        app.root.geometry("900x640")
        app.root.deiconify()
        app.root.update()
        fit()
        with tempfile.TemporaryDirectory() as tmp:
            check_ai(app, tmp, click, fit)
        click("Tutorial")
        for _ in range(3):
            click("┃")
        click("Next step")
        click("Make my first game")
        fit()
        with tempfile.TemporaryDirectory() as tmp:
            app.parent.set(tmp)
            app.creation.mode.set("Guided")
            click("Continue")
            for _ in range(5):
                fit()
                click("Next")
            click("Choose graphics")
            fit()
            submit = next(w for w in widgets(app.root) if isinstance(w, tk.Button) and w["text"] == "Choose team")
            editor = next(w for w in widgets(app.root) if isinstance(w, tk.Text))
            editor.insert("1.0", "   ")
            app.root.update()
            assert submit["state"] == "normal"
            editor.insert("end", "Blue mountains")
            app.root.update()
            assert submit["state"] == "normal"
            click("Choose team")
            for title in core.TEAMS:
                click(title)
                fit()
            click("Mixed team")
            click("Advanced settings")
            fit()
            click("Local only")
            click("Review project")
            fit()
            assert not (Path(tmp) / app.name.get()).exists()
            click("Approve and create")
            while app.busy:
                app.root.update()
            assert "Guided creation" in (Path(tmp) / app.name.get() / "GAME_BRIEF.md").read_text(encoding="utf8")
            for key in ["", *core.GAMES]:
                dest = core.create(tmp, key or "Blank", "Sample game", key, graphics=app.graphics.brief())
                assert "Blue mountains" in (dest / "ART_GUIDE.md").read_text(encoding="utf-8")
                assert (dest / "game/project.godot").is_file()
                assert not (dest / "orchestrator").exists()
                if key:
                    core.play(key, smoke=True)
            if core.detect()["git"]:
                project = core.create(tmp, "Team", "My game", "starferry", "claude-only", {"qa_lead": "sample-id"}, 4,
                                      app.graphics.brief(), "First playtest passes", False, True)
                assert "Blue mountains" in (project / "project/KICKOFF.md").read_text(encoding="utf-8")
                data = json.loads((project / "orchestrator/config.json").read_text(encoding="utf-8"))
                assert not data["expansion_after_v1"] and not data["fallback"]
                assert data["stop_after_milestone"] == "M1"
                assert "sample-id" in data["agents"]["qa_lead"]["cmd"]
                assert [lane["name"] for lane in data["lanes"]] == ["B", "C", "D"]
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
