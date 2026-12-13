"""Game Creations Engine desktop wizard for Windows."""
from pathlib import Path
from tkinter import filedialog, messagebox
import tkinter as tk
import webbrowser
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import desktop_core as core

BG, CARD, ACCENT = "#0d1424", "#19263c", "#7ce5c9"
WHITE, MUTED, GOLD = "#f0f6ff", "#b0c3dc", "#ffcf78"


def panel(parent, color=CARD):
    return tk.Frame(parent, bg=color)


def text(parent, value, size=15, color=WHITE, bold=False, **pack):
    label = tk.Label(parent, text=value, fg=color, bg=parent["bg"], anchor="w", justify="left",
                     font=("Segoe UI", -size, "bold" if bold else "normal"))
    label.pack(**({"anchor": "w"} | pack))
    return label


def button(parent, title, action, primary=False, **pack):
    b = tk.Button(parent, text=title, command=action, font=("Segoe UI", -14, "bold"),
                  bg=ACCENT if primary else "#2c3d59", fg=BG if primary else WHITE,
                  activebackground="#acf4de", activeforeground=BG, relief="flat",
                  borderwidth=0, padx=17, pady=9, cursor="hand2", highlightthickness=1)
    b.pack(**({"side": "left", "padx": (0, 9)} | pack))
    return b


def field(parent, var, width=50):
    e = tk.Entry(parent, textvariable=var, font=("Segoe UI", -16), width=width,
                 bg="#243550", fg=WHITE, insertbackground=WHITE, relief="flat")
    e.pack(side="left", ipady=7, padx=(0, 9))
    return e


def row(parent, pad=6):
    f = panel(parent, parent["bg"])
    f.pack(fill="x", pady=pad)
    return f


class Studio:
    def __init__(self, root):
        self.root = root
        root.title("Game Creations Engine")
        root.configure(bg=BG)
        root.geometry("960x670")
        root.minsize(900, 640)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.busy = False
        self.http = None
        self.images = {}
        self.team = ""
        self.key = "glowline"
        self.models = {}
        self.name, self.pitch = tk.StringVar(), tk.StringVar()
        self.parent = tk.StringVar(value=str(Path.home()))
        top = panel(root)
        top.pack(fill="x", ipady=8)
        text(top, "  ◈   GAME CREATIONS ENGINE", 16, ACCENT, True, side="left", padx=15)
        for title, fn in [("Tools", self.tools), ("Tutorial", self.tutorial), ("Home", self.home)]:
            button(top, title, lambda go=fn: self.navigate(go), side="right")
        self.body = panel(root, BG)
        self.body.pack(fill="both", expand=True, padx=32, pady=(18, 10))
        self.home()

    def navigate(self, fn):
        if not self.busy:
            fn()

    def page(self, tag, title, hint):
        for w in self.body.winfo_children():
            w.destroy()
        text(self.body, tag, 13, ACCENT, True)
        text(self.body, title, 28, WHITE, True, pady=(3, 0))
        text(self.body, hint, 15, MUTED, pady=(3, 12))

    def home(self):
        self.page("START HERE", "What would you like to make?",
                  "Play a sample or create your own copy. No AI account required.")
        tiles = row(self.body)
        for i, (key, (title, desc)) in enumerate(core.GAMES.items()):
            box = panel(tiles)
            box.pack(side="left", expand=True, fill="both", padx=(0, 8) if i == 0 else (8, 0))
            if key not in self.images:
                photo = tk.PhotoImage(file=str(core.ROOT / "docs/screenshots" / (key + ".png")))
                self.images[key] = photo.subsample(4)
            tk.Label(box, image=self.images[key], bg=CARD).pack(pady=(14, 6))
            text(box, title, 21, WHITE, True, padx=18)
            text(box, desc, 14, MUTED, padx=18)
            actions = panel(box)
            actions.pack(fill="x", padx=18, pady=15)
            button(actions, "Play", lambda k=key: self.play(k), True)
            button(actions, "Make a copy", lambda k=key: self.start(k))
        actions = row(self.body, 13)
        button(actions, "Start a blank game", lambda: self.start(""))
        button(actions, "Open Office demo", self.demo)
        button(actions, "Take the tutorial", self.tutorial)
        text(self.body, "The Office opens in your browser and runs locally while this window stays open.", 14, MUTED)

    def task(self, title, run, success, retry):
        if self.busy:
            return
        self.busy = True
        self.page("IN PROGRESS", title, "Keep this window open until the operation finishes.")
        future = self.pool.submit(run)

        def poll():
            if not future.done():
                self.root.after(100, poll)
                return
            self.busy = False
            try:
                result = future.result()
            except (Exception, SystemExit) as error:
                messagebox.showerror("Could not finish", str(error))
                retry()
            else:
                success(result)
        poll()

    def play(self, key):
        self.task("Close the game to return here", lambda: core.play(key), lambda _: self.home(), self.home)

    def demo(self):
        try:
            if self.http is None:
                self.http = core.office()
            url = f"http://127.0.0.1:{self.http.server_port}/"
            if not webbrowser.open(url):
                messagebox.showinfo("Open in your browser", url)
        except OSError as error:
            messagebox.showerror("Office unavailable", str(error))

    def tutorial(self):
        self.page("TUTORIAL   /   1 OF 2", "Light your first path",
                  "Click a tile to rotate it. Connect the gold source on the left to the receiver on the right.")
        line = panel(self.body)
        line.pack(fill="x", ipady=22, pady=14)
        text(line, "   ✦   ", 45, GOLD, side="left", padx=(60, 5))
        self.tiles = [False, True, False, True, False]
        controls = []
        end = tk.Label(line, bg=CARD, font=("Segoe UI", -40))
        hint = text(self.body, "", 18, ACCENT, True, pady=12)
        actions = row(self.body)

        def turn(i=None):
            if i is not None:
                self.tiles[i] = not self.tiles[i]
            lit = True
            for b, flat in zip(controls, self.tiles):
                lit = lit and flat
                b.configure(text="━━" if flat else "┃", fg=GOLD if lit else MUTED)
            end.configure(text="●" if lit else "○", fg=GOLD if lit else MUTED)
            hint.configure(text="Connected! Now make an editable puzzle." if lit else "Power stops at the first vertical tile.")
            next_button.configure(state="normal" if lit else "disabled")

        for i in range(5):
            b = button(line, "", lambda n=i: turn(n))
            b.configure(width=3, height=2, font=("Consolas", -32))
            controls.append(b)
        end.pack(side="left")
        next_button = button(actions, "Next step", self.lesson, True)
        button(actions, "Try again", self.tutorial)
        turn()

    def lesson(self):
        self.page("TUTORIAL   /   2 OF 2", "Turn the puzzle into your game",
                  "Create a local copy of Glowline. The original sample stays untouched.")
        for n, title in enumerate(("Pick a project name and parent folder.", "Choose Local only and click Create project.",
                                   "Open the editor, then press F5 to play your copy."), 1):
            text(self.body, f"  {n}     {title}", 18, WHITE, True, pady=14)
        text(self.body, "You can save your project now and install Godot later from Tools.", 15, MUTED, pady=12)
        button(row(self.body), "Make my first game", lambda: self.start("glowline"), True)

    def start(self, key):
        self.key = key
        self.team, self.models = "", {}
        title, pitch = core.GAMES.get(key, ("My Game", ""))
        self.name.set(title + " Remix" if key else title)
        self.pitch.set(pitch)
        self.details()

    def details(self):
        self.page("NEW PROJECT   /   1 OF 2", "Name your game",
                  "Choose a parent folder. A new folder with your game's name will be created inside it.")
        for title, var in [("Project name", self.name), ("One-sentence pitch", self.pitch), ("Save inside", self.parent)]:
            text(self.body, title, 15, WHITE, True, pady=(12, 0))
            line = row(self.body)
            field(line, var, 72)
            if var is self.parent:
                button(line, "Browse", self.browse)
        button(row(self.body, 18), "Choose team", self.choose, True)

    def browse(self):
        path = filedialog.askdirectory(mustexist=True)
        if path:
            self.parent.set(path)

    def values(self):
        return self.parent.get(), self.name.get().strip(), self.pitch.get().strip()

    def choose(self):
        try:
            core.check_destination(*self.values())
        except ValueError as error:
            messagebox.showerror("Check project details", str(error))
            return
        self.providers(self.team)

    def providers(self, preset):
        self.team = preset
        self.page("NEW PROJECT   /   2 OF 2", "Choose a team",
                  "Local only creates a Godot project. Other options add Git and agent configuration. No agents will run.")
        options = row(self.body, 3)
        for title, key in core.TEAMS.items():
            button(options, title, lambda k=key: self.providers(k), key == preset)
        specs = core.agents(preset)
        found = core.detect()
        required = sorted({v["kind"] for v in specs.values()} | {"git", "python", "godot"}) if specs else ["godot"]
        missing = [core.TOOLS[k][0] for k in required if not found[k]]
        text(self.body, "Missing from PATH   •   " + ", ".join(missing) if missing else "Tools found on PATH. Account access is unverified.",
             14, GOLD if missing else MUTED, pady=6)
        self.inputs = {}
        if specs:
            text(self.body, "Edit model IDs below. Sign in through each provider's own app. Never paste API keys here.", 14, MUTED)
            grid = row(self.body, 2)
            for i, (role, spec) in enumerate(specs.items()):
                cell = panel(grid, BG)
                cell.grid(row=i // 2, column=i % 2, sticky="w", padx=(0, 16), pady=0)
                text(cell, role + "   /   " + spec["kind"], 13, ACCENT)
                var = self.models.setdefault((preset, role), tk.StringVar(value=spec["model"]))
                self.inputs[role] = var
                field(row(cell, 0), var, 40).pack_configure(ipady=3)
            text(self.body, "Live agents can run unattended commands and incur charges. Review config.json before launch.", 14, GOLD)
        else:
            text(self.body, "No login, Git repository or team files. Install Godot to edit your project.", 16, WHITE, pady=24)
        actions = row(self.body, 6)
        button(actions, "Create project", self.save, True)
        button(actions, "Back", self.details)
        button(actions, "Tool setup", lambda: self.tools(self.choose))
        if specs:
            button(actions, "Reset models", lambda: self.reset_models(specs))

    def reset_models(self, specs):
        for role, var in self.inputs.items():
            var.set(specs[role]["model"])

    def save(self):
        args = (*self.values(), self.key, self.team, {k: v.get().strip() for k, v in self.inputs.items()})
        self.task("Creating " + args[1], lambda: core.create(*args), self.done, self.choose)

    def done(self, dest):
        self.page("PROJECT CREATED", self.name.get(), str(dest))
        text(self.body, "Open game/project.godot and press F5 to test your game.", 18, WHITE, True, pady=10)
        if self.team:
            text(self.body, "Team saved in orchestrator/config.json. Review permissions and costs before running start.bat.", 14, GOLD)
        if self.key:
            script = "glow_board.gd" if self.key == "glowline" else "ui/title_screen.gd"
            text(self.body, "Try your first change in game/scripts/" + script, 15, MUTED, pady=8)
        actions = row(self.body, 16)
        button(actions, "Open folder", lambda: os.startfile(dest), True)
        godot = core.detect()["godot"]
        if godot:
            button(actions, "Open Godot", lambda: subprocess.Popen([godot, "--editor", "--path", str(dest / "game")]))
        else:
            button(actions, "Get Godot", lambda: self.tools(lambda: self.done(dest)))
        button(actions, "Home", self.home)

    def tools(self, back=None):
        self.page("SETUP", "Check your tools", "Detection checks PATH, not versions or sign-in. Download links open the provider's website.")
        found = core.detect()
        for key, (name, use, url) in core.TOOLS.items():
            line = row(self.body, 4)
            for value, width, color in [(name, 18, WHITE), (use, 32, MUTED),
                                        ("Found" if found[key] else "Missing", 13, ACCENT if found[key] else GOLD)]:
                text(line, value, 15, color, True, side="left").configure(width=width)
            button(line, "Setup website", lambda link=url: webbrowser.open(link))
        text(self.body, "Add tools to PATH during installation. Restart the app after changing PATH.", 14, MUTED, pady=8)
        actions = row(self.body)
        button(actions, "Check again", lambda: self.tools(back), True)
        button(actions, "Return", back or self.home)

    def close(self):
        if self.busy:
            messagebox.showinfo("Please wait", "Close any running sample or wait for the project to finish.")
            return
        if self.http:
            self.http.shutdown()
            self.http.server_close()
        self.pool.shutdown(wait=False)
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    studio = Studio(root)
    if sys.argv[1:] == ["--self-test"]:
        from desktop_check import verify
        verify(studio)
    else:
        root.mainloop()
