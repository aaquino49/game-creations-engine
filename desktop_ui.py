import tkinter as tk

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
