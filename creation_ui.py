"""Local, editable creative brief. No provider or credential state in drafts."""
import json
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from creation import SCOPE_GOALS, defaults, infer, pages, render, SCOPES
from desktop_ui import ACCENT, BG, CARD, WHITE, MUTED, button, row, text
from graphics_brief import STYLES, MOTION, VIEWS


class Creation:
    def __init__(self, app, browser=False):
        self.app, self.browser = app, browser
        self.mode = tk.StringVar(value="Quick")
        self.answers = {}
        self.genre_changed = False
        self.pitch = ""

    def controls(self, advance, save, load):
        line = row(self.app.body)
        for option in ("Quick", "Guided"):
            tk.Radiobutton(line, text=option, variable=self.mode, value=option, bg=BG, fg=WHITE,
                           selectcolor=CARD, activebackground=BG, activeforeground=ACCENT,
                           font=("Segoe UI", -16, "bold")).pack(side="left", padx=(0, 15))
        text(line, "Quick sets scope. Guided adds tailored gameplay, story and accessibility.", 14, MUTED, side="left")
        nav = row(self.app.body)
        button(nav, "Continue", advance, True)
        button(nav, "Save draft", save)
        button(nav, "Load draft", load)

    def begin(self, pitch, back, next_step, save):
        if not self.answers:
            self.answers = defaults(pitch)
        elif self.answers.get("Genre") == infer(self.pitch) and not self.genre_changed:
            self.answers["Genre"] = infer(pitch)
        self.pitch, self.back, self.next_step, self.save = pitch, back, next_step, save
        self.show(0)

    def brief(self):
        return render(self.mode.get(), self.pitch, self.answers, self.browser)

    def show(self, index):
        sections = pages(self.mode.get(), self.pitch, self.answers, self.browser)
        if index < 0:
            return self.back()
        if index == len(sections):
            return self.next_step()
        title, fields = sections[index]
        self.app.page(f"{self.mode.get().upper()}   /   {index + 1} OF {len(sections)}", title,
                      "Choose a suggestion or type your own. Leave a field blank to delegate it. Suggestions are generated locally.")
        for label, options in fields:
            line = row(self.app.body, 8)
            text(line, label, 15, WHITE, True, side="left").configure(width=26)
            var = tk.StringVar(value=self.answers.get(label, ""))
            values = options.split("|") if options else []
            fixed = label in ("Genre", "Build scope")
            box = ttk.Combobox(line, textvariable=var, values=values if fixed else [""] + values,
                               state="readonly" if fixed else "normal", width=48, font=("Segoe UI", -15))
            box.pack(side="left", ipady=5)
            hint = text(self.app.body, SCOPE_GOALS.get(var.get(), ""), 14, ACCENT) if label == "Build scope" else None

            def update(*_, key=label, value=var, help_text=hint):
                self.answers[key] = value.get()
                if help_text:
                    help_text.configure(text=SCOPE_GOALS.get(value.get(), ""))
                if key == "Genre":
                    self.genre_changed = True
            trace = var.trace_add("write", update)
            box.bind("<Destroy>", lambda _, v=var, token=trace: v.trace_remove("write", token))
            box.variable = var
        text(self.app.body, "One screen with keyboard or pointer input. No audio, external files or network."
             if self.browser else "These choices guide future work. Project creation saves the brief and starter files.", 14, MUTED, pady=8)
        nav = row(self.app.body)
        button(nav, "Choose graphics" if index == len(sections)-1 else "Next", lambda: self.show(index+1), True)
        button(nav, "Back", lambda: self.show(index-1))
        button(nav, "Save draft", self.save)

    def last(self):
        self.show(len(pages(self.mode.get(), self.pitch, self.answers, self.browser))-1)

    def draft(self, load, name, pitch, graphics, starter="", secrets=()):
        options = dict(filetypes=[("Game idea", "*.json")])
        path = (filedialog.askopenfilename(**options) if load else
                filedialog.asksaveasfilename(defaultextension=".json", **options))
        if not path:
            return
        path = Path(path)
        try:
            if not load:
                data = dict(version=1, browser=self.browser, starter=starter, name=name.get(), pitch=pitch,
                            mode=self.mode.get(), answers=self.answers, style=graphics.style.get(),
                            view=graphics.view.get(), motion=graphics.motion.get(), details=graphics.details)
                raw = json.dumps(data, ensure_ascii=False, indent=2)
                if any(k and k in raw for k in secrets) or len(raw.encode()) > 64000:
                    raise ValueError
                path.write_text(raw, encoding="utf8")
                return
            if path.stat().st_size > 64000:
                raise ValueError
            data = json.loads(path.read_text(encoding="utf8"))
            if (not isinstance(data, dict) or data["version"] != 1 or data["browser"] is not self.browser
                    or data["starter"] != starter or data["mode"] not in ("Quick", "Guided")
                    or not all(isinstance(data[k], str) and "\0" not in data[k]
                               for k in ("name", "pitch", "style", "view", "motion", "details"))
                    or data["style"] not in STYLES or data["view"] not in VIEWS or data["motion"] not in MOTION
                    or not isinstance(data["answers"], dict)
                    or not all(isinstance(v, str) and "\0" not in v for v in data["answers"].values())
                    or data["answers"].get("Build scope", "Playable demo") not in (SCOPES[:3] if self.browser else SCOPES)):
                raise ValueError
            self.answers = data["answers"]
            self.genre_changed = "Genre" in self.answers
            self.mode.set(data["mode"])
            name.set(data["name"])
            graphics.style.set(data["style"])
            graphics.view.set(data["view"])
            graphics.motion.set(data["motion"])
            graphics.details = data["details"]
            return data["pitch"]
        except (ValueError, KeyError, OSError, TypeError, RecursionError):
            messagebox.showerror("Draft unavailable", "Use a small, credential-free draft for this same game type and starter.")

    def review(self, name, content, approve, edit, graphics, team, save):
        self.app.page("FINAL REVIEW   /   " + self.mode.get().upper(), name,
                      "Approval sends the selected content to the listed models. Cloud calls may cost money."
                      if self.browser else "Approval creates files only. Start any live team separately after checking costs and permissions.")
        nav = row(self.app.body)
        button(nav, "Approve and start build" if self.browser else "Approve and create", approve, True)
        button(nav, "Edit idea", edit)
        button(nav, "Edit graphics", graphics)
        button(nav, "Edit team", team)
        button(nav, "Save draft", save)
        summary = ScrolledText(self.app.body, wrap="word", bg=CARD, fg=WHITE, font=("Segoe UI", -16),
                               padx=16, pady=12, relief="flat")
        summary.pack(fill="both", expand=True, pady=8)
        summary.insert("1.0", content)
        summary.configure(state="disabled")
