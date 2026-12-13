"""Guided native API flow. The UI thread owns every Tk variable."""
from pathlib import Path
import json
import os
import queue
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import webbrowser

import ai_game as game
import ai_providers as api
from desktop_core import check_destination
from graphics_brief import Graphics
from creation import TEAMS
from creation_ui import Creation
from desktop_ui import BG, WHITE, MUTED, GOLD, ACCENT, row, text, button, field


def combo(parent, var, values, width=15, change=None):
    box = ttk.Combobox(parent, values=list(values), textvariable=var,
                       state="readonly", width=width, font=("Segoe UI", -15))
    box.pack(side="left", padx=(0, 10), ipady=3)
    if change:
        box.bind("<<ComboboxSelected>>", lambda _: change())
    return box


def note(parent, value, height):
    widget = tk.Text(parent, bg="#19263c", fg=WHITE, insertbackground=ACCENT, wrap="word",
                     height=height, font=("Segoe UI", -15), relief="flat", padx=14, pady=10)
    widget.pack(fill="x", pady=4)
    widget.insert("1.0", value)
    return widget


class AIStudio:
    def __init__(self, app):
        self.app = app
        self.creation = Creation(app, True)
        self.advanced = False
        self.connected = False
        self.local_only = tk.BooleanVar(value=False)
        self.body = app.body
        self.name = tk.StringVar(value="My Arcade")
        self.parent = tk.StringVar(value=str(Path.home()))
        self.provider = tk.StringVar(value="OpenAI")
        self.base = {p: tk.StringVar(value=m) for p, m in api.EXAMPLES.items()}
        self.keys = {p: tk.StringVar() for p in api.ENDPOINTS}
        self.saved = {p: tk.BooleanVar() for p in api.ENDPOINTS}
        self.loaded = set()
        self.catalog = {}
        self.lanes = tk.StringVar(value="2")
        self.limit = tk.StringVar(value="4096")
        self.review = tk.BooleanVar(value=True)
        self.team = {}
        self.idea = ""
        self.graphics = Graphics()
        self.previous = None
        self.events = queue.Queue()
        self.apply_team()

    def apply_team(self):
        p = self.provider.get()
        for role in game.roles(4):
            self.team[role] = (tk.StringVar(value=p), tk.StringVar(value=self.base[p].get().strip()))

    def connect(self, returning=False):
        provider = self.provider.get()
        self.app.page("AI GAME   /   CONNECTIONS", "Connect a model",
                      "Generate an offline browser game. Use one provider for every role or mix providers in Team.")
        line = row(self.body)
        for name in api.ENDPOINTS:
            def pick(value=name):
                self.provider.set(value)
                self.connect(returning)
            button(line, name, pick, name == provider)
        if provider != "Ollama":
            if provider not in self.loaded:
                self.loaded.add(provider)
                try:
                    stored = api.load_key(provider)
                    self.keys[provider].set(stored)
                    self.saved[provider].set(bool(stored))
                except (OSError, api.AIError, KeyError):
                    messagebox.showwarning("Saved key unavailable", "Enter a key for this session.")
            text(self.body, provider + " API key", 15, WHITE, True, pady=(8, 0))
            f = row(self.body)
            field(f, self.keys[provider], 56).configure(show="•")
            button(f, "Forget key", self.forget)
            tk.Checkbutton(self.body, text="Remember on this Windows account (encrypted with DPAPI)",
                           variable=self.saved[provider], bg=BG, fg=MUTED, selectcolor=BG,
                           activebackground=BG, activeforeground=WHITE, font=("Segoe UI", -14)).pack(anchor="w")
        else:
            text(self.body, "Run Ollama locally on port 11434 and choose an installed chat model. No key required.",
                 15, MUTED, pady=12)
        text(self.body, "Model ID   /   Replace the example with a model available to your account.", 14, MUTED, pady=(12, 0))
        line = row(self.body)
        self.model_box = ttk.Combobox(line, textvariable=self.base[provider], font=("Segoe UI", -15),
                                      values=self.catalog.get(provider, []), width=38)
        self.model_box.pack(side="left", padx=(0, 10), ipady=4)
        button(line, "List models", lambda: self.test(True))
        button(line, "Test connection", self.test)
        self.status = text(self.body, "A test sends a short prompt and may incur a charge.", 14, GOLD, pady=5)
        text(self.body, "Only the selected providers receive your brief and drafts. Keep secrets out of project fields.", 14, MUTED)
        nav = row(self.body, 16)
        if returning:
            button(nav, "Keep role choices", lambda: self.accept(True), True)
        button(nav, "Use for all roles", lambda: self.accept(False), not returning)
        button(nav, "Edit graphics", self.art)

    def persist(self, p):
        if p != "Ollama":
            if self.saved[p].get():
                api.validate(p, self.base[p].get().strip(), self.keys[p].get().strip())
            api.save_key(p, self.keys[p].get().strip() if self.saved[p].get() else "")

    def forget(self):
        p = self.provider.get()
        try:
            api.save_key(p, "")
        except OSError:
            messagebox.showerror("Key unavailable", "Windows could not remove the saved key.")
            return
        self.keys[p].set("")
        self.saved[p].set(False)
        self.status.configure(text="Key cleared.")

    def accept(self, keep):
        p = self.provider.get()
        try:
            api.validate(p, self.base[p].get().strip(), self.keys[p].get().strip())
            self.persist(p)
        except (api.AIError, OSError) as error:
            messagebox.showerror("Connection settings", str(error))
            return
        if not keep:
            self.apply_team()
        self.connected = True
        self.configure()

    def test(self, listing=False):
        if self.app.busy:
            return
        p = self.provider.get()
        if self.local_only.get() and p != "Ollama":
            messagebox.showerror("Local only", "Choose Ollama or disable Local only in team presets.")
            return
        model, key = self.base[p].get().strip(), self.keys[p].get().strip()
        try:
            api.validate(p, "list" if listing else model, key)
        except api.AIError as error:
            self.status.configure(text=str(error))
            return
        self.status.configure(text="Checking provider…")
        self.app.busy = True
        future = (self.app.pool.submit(api.models, p, key) if listing else
                  self.app.pool.submit(api.complete, p, model, key, "Reply with OK.", 128))
        status = self.status

        def poll():
            if not future.done():
                self.app.root.after(100, poll)
                return
            self.app.busy = False
            error = future.exception()
            if status.winfo_exists():
                if listing and not error:
                    names = future.result()
                    self.catalog[p] = names
                    self.model_box.configure(values=names)
                    status.configure(text=f"{len(names)} IDs returned. Pick a chat model and test it." if names
                                     else "No models found. Install a model or check provider access.")
                    return
                status.configure(text=str(error) if isinstance(error, api.AIError) else
                                 "Test failed." if error else f"{p} responded using {model}.")
        self.app.root.after(100, poll)

    def brief(self):
        self.app.page("AI GAME   /   GAME IDEA", "What should the player do?",
                      "Describe the goal, controls and how a round ends. Choose your scope next. No Godot required.")
        text(self.body, "Game name", 14, MUTED)
        field(row(self.body), self.name, 48)
        text(self.body, "Try “Run a rooftop garden. Click to plant, collect rain and grow ten flowers before sunset.”", 14, ACCENT)
        edit = note(self.body, self.idea, 3)
        edit.bind("<KeyRelease>", lambda _: setattr(self, "idea", edit.get("1.0", "end-1c")))
        text(self.body, "Save a new game folder inside", 14, MUTED)
        line = row(self.body)
        field(line, self.parent, 60)
        button(line, "Browse", self.browse)

        def advance():
            self.idea = edit.get("1.0", "end-1c").strip()
            try:
                check_destination(self.parent.get(), self.name.get().strip(), "Game")
                if not 1 <= len(self.idea) <= 3000:
                    raise ValueError("Enter a game idea of 1–3000 characters.")
            except (OSError, ValueError) as error:
                messagebox.showerror("Check the brief", str(error))
                return
            self.creation.begin(self.idea, self.brief, self.art, self.draft)

        def save():
            self.idea = edit.get("1.0", "end-1c")
            self.draft()
        self.creation.controls(advance, save, lambda: self.draft(True))
        nav = row(self.body, 2)
        button(nav, "Remove previous game" if self.previous else "Revise existing game", self.revise)
        if self.previous:
            text(nav, "Shares game.js with the team. Original stays unchanged.", 14, GOLD, side="left")

    def draft(self, load=False):
        pitch = self.creation.draft(load, self.name, self.idea, self.graphics,
                                    secrets=[v.get().strip() for v in self.keys.values()])
        if pitch is not None:
            self.idea, self.previous = pitch, None
            self.brief()

    def browse(self):
        folder = filedialog.askdirectory(mustexist=True)
        if folder:
            self.parent.set(folder)

    def revise(self):
        if self.previous:
            self.previous = None
        else:
            path = filedialog.askopenfilename(title="Choose a previous game.js", filetypes=[("Game script", "game.js")])
            if not path:
                return
            self.previous = Path(path)
            self.name.set(self.previous.parent.name[:38] + " Remix")
        self.brief()

    def art(self):
        self.graphics.show(self.app, self.creation.last, self.configure if self.connected else self.connect, browser=True, connected=self.connected)

    def configure(self):
        count = int(self.lanes.get())
        self.app.page("AI GAME   /   TEAM", "Assign roles and coding lanes",
                      "The planner defines the game. Coders work in parallel. QA integrates their drafts into a single game.")
        def toggle():
            self.advanced = not self.advanced
            self.configure()

        if not self.advanced:
            line = row(self.body)
            for name, settings in TEAMS.items():
                def choose(pair=settings):
                    self.lanes.set(str(pair[0]))
                    self.limit.set(str(pair[1]))
                    self.configure()
                button(line, name, choose, settings == (count, int(self.limit.get())))
            button(line, "Advanced settings", toggle)
            text(self.body, "Economy uses one coder. Balanced uses two. Quality uses four and allows longer drafts.", 15, MUTED)
            text(self.body, "Models   /   " + ", ".join(sorted({self.team[r][0].get() for r in game.roles(count)})), 15, WHITE, pady=8)
            tk.Checkbutton(self.body, text="Local only • block cloud builds and use Ollama roles only",
                           variable=self.local_only, bg=BG, fg=WHITE, selectcolor=BG,
                           activebackground=BG, activeforeground=WHITE, font=("Segoe UI", -15)).pack(anchor="w")
            button(row(self.body), "Connections", lambda: self.connect(True))
        else:
            self.role_settings(count, toggle)
        cap = 1536 + (count + 1) * int(self.limit.get())
        text(self.body, f"{count+2} calls  /  up to {cap:,} output tokens requested. Input is extra. Rates depend on your models.", 14, GOLD, pady=(9, 2))
        tk.Checkbutton(self.body, text="Pause for plan approval after the first call", variable=self.review,
                       bg=BG, fg=WHITE, selectcolor=BG, activebackground=BG, activeforeground=WHITE,
                       font=("Segoe UI", -15)).pack(anchor="w")
        nav = row(self.body, 9)
        button(nav, "Review build", self.start, True)
        button(nav, "Edit idea", self.brief)
        button(nav, "Edit graphics", self.art)
        button(nav, "Reset roles", lambda: (self.apply_team(), self.configure()))
        button(nav, "Load team", self.load_team)

    def role_settings(self, count, toggle):
        options = row(self.body, 3)
        text(options, "Coding lanes  ", 15, WHITE, True, side="left")
        combo(options, self.lanes, range(1, 5), 4, self.configure)
        text(options, "  Output cap per coder / QA  ", 15, WHITE, True, side="left")
        combo(options, self.limit, [2048, 4096, 8192], 7, self.configure)
        button(options, "Connections", lambda: self.connect(True))
        button(options, "Presets", toggle)
        duties = ["Design"] + [" + ".join(parts) for parts in game.assignments(count)] + ["Review + repair"]
        for role, duty in zip(game.roles(count), duties):
            provider, model = self.team[role]
            line = row(self.body, 3)
            text(line, role, 15, ACCENT, True, side="left").configure(width=10)
            ids = ttk.Combobox(line, textvariable=model, width=33, font=("Segoe UI", -15),
                               values=self.catalog.get(provider.get(), []))
            def change(p=provider, m=model, box=ids):
                m.set(self.base[p.get()].get())
                box.configure(values=self.catalog.get(p.get(), []))
            combo(line, provider, api.ENDPOINTS, 13, change)
            ids.pack(side="left", padx=(0, 10), ipady=3)
            text(line, duty if len(duty) < 25 else "All game functions", 14, MUTED, side="left")

    def load_team(self):
        selected = filedialog.askopenfilename(title="Reuse the team from a previous build.json",
                                              filetypes=[("Game build report", "build.json")])
        if not selected:
            return
        try:
            path = Path(selected)
            if path.stat().st_size > 500000:
                raise ValueError
            report = json.loads(path.read_text(encoding="utf8"))
            lanes, cap = report["lanes"], report["output_limit"]
            team = report["team"]
            if type(cap) is not int or cap not in (2048, 4096, 8192) or set(team) != set(game.roles(lanes)):
                raise ValueError
            for provider, model in team.values():
                api.validate(provider, model, "validation-only")
        except (OSError, TypeError, KeyError, AttributeError, ValueError, api.AIError):
            messagebox.showerror("Invalid team", "Choose a build.json from an AI game you created.")
            return
        self.connected = True
        self.lanes.set(str(lanes))
        self.limit.set(str(cap))
        for role, (provider, model) in team.items():
            self.team[role][0].set(provider)
            self.team[role][1].set(model)
        self.configure()

    def start(self):
        if self.app.busy:
            return
        if not self.idea.strip():
            self.brief()
            return
        if len(self.graphics.details.strip()) > 1200:
            self.art()
            return
        team = {r: tuple(v.get().strip() for v in self.team[r]) for r in game.roles(int(self.lanes.get()))}
        try:
            if self.local_only.get() and any(p != "Ollama" for p, _ in team.values()):
                raise ValueError("Local only is enabled. Assign every role to Ollama or return to Presets.")
            name = self.name.get().strip()
            self.dest = check_destination(self.parent.get(), name, "Game")
            if self.previous and (self.previous.name != "game.js" or self.previous.stat().st_size > 60000):
                raise ValueError("Choose a previous game.js under 60 KB.")
            prior = self.previous.read_text(encoding="utf8") if self.previous else ""
            self.events = queue.Queue()
            self.build = game.Build(name, self.idea, team, {p: k.get().strip() for p, k in self.keys.items()},
                                    int(self.limit.get()), self.events.put, prior, self.graphics.brief(), self.creation.brief())
        except (ValueError, api.AIError, OSError) as error:
            messagebox.showerror("Check team and project", str(error))
            return
        build = self.build
        pause = self.review.get()
        roles = "\n".join(f"{r}   /   {p}   /   {m}" for r, (p, m) in team.items())
        cap = 1536 + (len(team)-1) * build.limit
        summary = (f"Save to {self.dest}\n{len(team)} calls maximum • {cap:,} requested output tokens plus input. "
                   "No automatic fallback or dollar cap. Stops after QA.\n"
                   f"Plan approval: {'Required' if pause else 'Skipped'} • Local only: {self.local_only.get()}\n{roles}\n"
                   f"Shared for generation: idea, brief, graphics, plan and drafts. Previous script: {self.previous or 'None'}\n\n"
                   f"{self.idea}\n\n{build.brief}\n\n{build.graphics}")
        self.creation.review(name, summary, lambda: self.generate(build, pause), self.brief,
                             self.art, self.configure, self.draft)

    def generate(self, build, pause):
        def generate():
            plan = build.design()
            return plan if pause else build.finish(self.dest)
        self.run(generate)

    def run(self, fn):
        self.app.busy = True
        self.app.page("AI GAME   /   BUILD", "Creating " + self.build.name,
                      "Stopping prevents later steps. Calls already in flight can still complete and incur charges.")
        log = note(self.body, "", 14)
        nav = row(self.body)
        stop = button(nav, "Stop after current calls", self.build.stopped.set)
        future = self.app.pool.submit(fn)

        def poll():
            log.configure(state="normal")
            while not self.events.empty():
                log.insert("end", self.events.get_nowait() + "\n")
                log.see("end")
            log.configure(state="disabled")
            if self.build.stopped.is_set():
                stop.configure(state="disabled", text="Stopping…")
            if not future.done():
                self.app.root.after(120, poll)
                return
            self.app.busy = False
            if future.exception():
                self.build.keys.clear()
            try:
                result = future.result()
            except Exception as error:
                stop.destroy()
                text(self.body, str(error) if isinstance(error, api.AIError) else
                     "Build failed. Check write access and model compatibility.", 14, GOLD)
                button(nav, "Return to team", self.configure)
                return
            if isinstance(result, str):
                self.approve(result)
            else:
                self.done(result)
        poll()

    def approve(self, plan):
        self.app.page("AI GAME   /   REVIEW", "Review the plan", "Edit the plan before continuing. Approving sends it to the coders and QA.")
        editor = note(self.body, plan, 15)
        def proceed():
            self.build.plan = editor.get("1.0", "end-1c").strip()
            if not 1 <= len(self.build.plan) <= 12000:
                messagebox.showerror("Check the plan", "Use 1–12,000 characters.")
                return
            self.run(lambda: self.build.finish(self.dest))
        nav = row(self.body)
        button(nav, "Approve and build", proceed, True)
        def discard():
            self.build.keys.clear()
            self.brief()
        button(nav, "Discard plan", discard)

    def done(self, folder):
        self.build.keys.clear()
        self.app.page("AI GAME   /   SAVED", "Ready for your playtest", str(folder))
        total = sum(x["input"] + x["output"] for x in self.build.usage.values())
        text(self.body, f"{len(self.build.usage)} calls   /   {total:,} tokens reported by providers", 16, ACCENT)
        text(self.body, "QA reviewed the code. Playtest the controls and win conditions yourself. Generated code can contain errors.", 14, MUTED, pady=10)
        text(self.body, "Open Play.html in Chrome or Edge. Share that file alone. The build report contains your brief.", 14, MUTED)
        def remix():
            self.previous = folder / "game.js"
            self.name.set(folder.name[:38] + " Remix")
            self.idea = ""
            self.brief()
        nav = row(self.body, 18)
        button(nav, "Play game", lambda: webbrowser.open((folder / "Play.html").as_uri()), True)
        button(nav, "Open folder", lambda: os.startfile(folder))
        button(nav, "Request changes", remix)
        button(nav, "Home", self.app.home)
