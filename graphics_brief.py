"""Shared visual direction step for browser games and Godot projects."""
import tkinter as tk
from tkinter import ttk

from desktop_ui import ACCENT, BG, CARD, GOLD, MUTED, WHITE, button, row, text

STYLES = {
    "Pixel art": ("#524284", "#ffb580", "#e67a83", "#242246"),
    "Paper cutout": ("#ffe5a9", "#ff8859", "#68ada0", "#164a55"),
    "Neon grid": ("#191442", "#ff80be", "#9353f7", "#48e6e0"),
    "Ink sketch": ("#f7edd8", "#e87a57", "#a69c85", "#32313b"),
}
VIEWS = ("Best fit", "Side view", "Top down", "Isometric", "Front view")
MOTION = ("Gentle", "Energetic", "Minimal", "Still scenery")


def landscape(c, style):
    """Show the same sun, ridgeline and foreground in each visual style."""
    sky, sun, far, ink = STYLES[style]
    c.configure(bg=sky)
    if style == "Pixel art":
        for i, width in enumerate([4, 10, 14, 16, 16, 16, 14, 10, 4]):
            c.create_rectangle(135-width, 10+i*4, 135+width, 14+i*4, fill=sun, width=0)
        for x, y in [(20, 18), (68, 10), (94, 24), (162, 12), (38, 32)]:
            c.create_rectangle(x, y, x+3, y+3, fill="white", width=0)
        for x in range(0, 192, 6):
            y = min(60, 23+abs(x-54)*.72, 40+abs(x-145)*.5)
            c.create_rectangle(x, int(y/5)*5, x+6, 90, fill=far, width=0)
            c.create_rectangle(x, 56+(x//30%3)*4, x+6, 90, fill=ink, width=0)
        for x, h in [(12, 3), (32, 5), (152, 3), (171, 4)]:
            for i in range(h):
                y = 63-(h-i)*6
                c.create_rectangle(x-2-2*i, y, x+3+2*i, y+7, fill=ink, width=0)
        return
    c.create_oval(112, 9, 152, 49, fill=sun, outline="")
    if style == "Neon grid":
        for y in range(25, 49, 5):
            c.create_line(110, y, 154, y, fill=sky, width=2)
        c.create_line(0, 49, 28, 24, 56, 43, 79, 29, 110, 51, 170, 32, 194, 45, fill=far, width=2)
        for x in range(-180, 380, 36):
            c.create_line(96+(x-96)*.15, 53, x, 90, fill=ink)
        for y in (53, 56, 61, 69, 82):
            c.create_line(0, y, 192, y, fill=ink)
    elif style == "Paper cutout":
        for x, y, color in [(-10, 39, far), (56, 48, far), (135, 29, far),
                            (-38, 54, ink), (36, 65, ink), (115, 59, ink)]:
            c.create_oval(x, y, x+120, y+80, fill=color, outline="")
        for x, y in [(30, 31), (46, 42), (154, 36)]:
            c.create_line(x, y, x, y+30, fill=ink, width=3)
            c.create_oval(x-8, y-11, x+8, y+12, fill=ink, outline="")
    else:
        for offset, color in [(2, far), (0, ink)]:
            c.create_line(0, 64, 53, 16+offset, 102, 65, 146, 45+offset, 192, 69, fill=color, width=2)
        for x in range(5, 49, 4):
            c.create_line(x, 64-x*.9, x+11, 63-x*.64, fill=far)
        for y in range(69, 87, 4):
            c.create_line(0, y, 86, y-3, 192, y+1, fill=ink if y==69 else far)


class Graphics:
    def __init__(self):
        self.style = tk.StringVar(value="Pixel art")
        self.view = tk.StringVar(value=VIEWS[0])
        self.motion = tk.StringVar(value=MOTION[0])
        self.details = ""

    def brief(self):
        details = self.details.strip()
        if len(details) > 1200:
            raise ValueError("Use up to 1,200 characters.")
        if not details:
            details = f"Use {self.style.get()} with {self.motion.get().lower()} motion and clear contrast."
        return (f"Style: {self.style.get()}\nView: {self.view.get()}\nMotion: {self.motion.get()}\n"
                f"Visual direction: {details}")

    def show(self, app, back, proceed, browser=False, connected=False):
        body = app.body
        tag = "AI GAME   /   GRAPHICS" if browser else "GODOT PROJECT   /   GRAPHICS"
        hint = ("Pick a reference style for the 2D browser game. Your description guides the team. No Godot required."
                if browser else "Your brief is saved with the Godot project. Starter artwork stays unchanged until you or your team edit it.")
        app.page(tag, "How should your game look?", hint)
        cards = row(body, 2)
        frames = {}

        def select(name):
            self.style.set(name)
            for key, (box, caption) in frames.items():
                active = name == key
                box.configure(highlightbackground=ACCENT if active else CARD)
                caption.configure(fg=ACCENT if active else WHITE, text=("✓  " if active else "") + key)

        for name in STYLES:
            box = tk.Frame(cards, bg=CARD, highlightthickness=2)
            box.pack(side="left", padx=(0, 9), expand=True, fill="x")
            c = tk.Canvas(box, height=86, width=190, highlightthickness=0, cursor="hand2")
            c.pack(pady=(5, 0))
            landscape(c, name)
            caption = tk.Button(box, bg=CARD, relief="flat", borderwidth=0, cursor="hand2",
                                font=("Segoe UI", -14, "bold"), command=lambda n=name: select(n))
            caption.pack(fill="x")
            c.bind("<Button-1>", lambda _, n=name: select(n))
            frames[name] = box, caption
        select(self.style.get())
        options = row(body, 9)
        for title, var, values in [("Camera", self.view, VIEWS), ("Motion", self.motion, MOTION)]:
            text(options, title, 15, WHITE, True, side="left", padx=(0, 10))
            ttk.Combobox(options, textvariable=var, values=values, state="readonly", width=15,
                         font=("Segoe UI", -15)).pack(side="left", padx=(0, 26), ipady=3)
        text(body, "Describe the graphics   •   Optional", 15, WHITE, True)
        text(body, "Include colors, characters, scenery and the interface. Your words take priority over the reference.", 14, MUTED)
        edit = tk.Text(body, height=4, wrap="word", font=("Segoe UI", -15), bg=CARD,
                       fg=WHITE, insertbackground=ACCENT, relief="flat", padx=12, pady=8)
        edit.pack(fill="x", pady=6)
        edit.insert("1.0", self.details)
        status = text(body, "", 14, GOLD)
        nav = row(body, 6)

        def update(*_):
            self.details = edit.get("1.0", "end-1c")
            length = len(self.details.strip())
            submit.configure(state="normal" if length <= 1200 else "disabled")
            status.configure(text=f"{length:,} / 1,200 characters" if length else
                             "Example: A teal fox in a misty pine forest, warm lanterns and a cream-colored score panel.")

        submit = button(nav, "Connect a model" if browser and not connected else "Choose team", proceed, True)
        button(nav, "Back", back)
        def changed(_):
            if edit.edit_modified():
                update()
                edit.edit_modified(False)
        edit.edit_modified(False)
        edit.bind("<<Modified>>", changed)
        update()
        edit.focus_set()
