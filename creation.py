"""Shared offline interview for the desktop and gce init."""
import re

SCOPES = ("Quick prototype", "Playable demo", "Polished demo", "Full game")
SCOPE_GOALS = {
    "Quick prototype": "Demonstrate the core action with minimal presentation.",
    "Playable demo": "Complete one playable loop with instructions and feedback.",
    "Polished demo": "Refine gameplay, presentation and balance for a tested demo.",
    "Full game": "Plan multiple milestones through content, testing and release.",
}
TEAMS = {"Economy": (1, 2048), "Balanced": (2, 4096), "Quality": (4, 8192)}
GENRES = {
    "Survival": ("survive|survival|stranded|battery|abandoned", "Biggest threat", "Energy depletion|Hostile creatures|Weather", "How to recover", "Gather supplies|Return to base|Craft tools"),
    "Puzzle": ("puzzle|rotate|match|logic|lights|mountain valleys", "Puzzle rule", "Connect paths|Match patterns|Arrange pieces", "Hint system", "Show next move|Highlight errors|No hints"),
    "Platformer": ("platformer|jump|leap", "Movement", "Double jump|Wall jump|Glide", "Obstacle", "Moving platforms|Gaps|Timed gates"),
    "Strategy": ("strategy|defend|tactics|tower", "Main decision", "Allocate resources|Position units|Choose upgrades", "Pacing", "Turn based|Real time|Waves"),
    "Simulation": ("farm|garden|plant|grow|simulation|manage", "Main resource", "Water|Time|Money", "Growth", "Harvest cycles|Unlock tools|Expand territory"),
    "Racing": ("race|racing|drive|drift", "Race goal", "Beat the clock|Win laps|Reach checkpoints", "Handling", "Drift|Precise steering|Momentum"),
    "RPG": ("rpg|quest|dungeon", "Character growth", "Skills|Equipment|Levels", "Encounter type", "Dialogue|Tactical battles|Exploration"),
    "Adventure": ("explore|exploration|adventure|discover", "Exploration", "Open map|Linked rooms|Hidden paths", "What unlocks areas", "Keys|Clues|New abilities"),
    "Action": ("dodge|dodging|catch|collect|arcade|action|stars|storms", "Main action", "Dodge hazards|Collect items|Time each move", "Rising challenge", "Speed|More obstacles|Shorter timer"),
    "Other": ("", "Main action", "Explore|Build|Solve|Compete", "Main challenge", "Time|Resources|Decisions"),
}


def infer(pitch):
    return next((g for g, (words, *_) in GENRES.items()
                 if words and re.search(r"\b(" + words + r")", pitch, re.I)), "Other")


def pages(mode, pitch, answers, browser):
    """Keys are stable labels. Only active questions are emitted in the brief."""
    scope = ("Build scope", "|".join(SCOPES[:3] if browser else SCOPES))
    success = ("First playtest passes when", "Goal, challenge, ending and restart work|A new player can finish a round unaided")
    if mode == "Quick":
        return [("First playable build", [scope, ("Must include", ""), success, ("Leave out", "")])]
    genre = answers.get("Genre") or infer(pitch)
    _, action, choices, challenge, options = GENRES.get(genre, GENRES["Other"])
    vision = [("Genre", "|".join(GENRES)), ("Audience", "All ages|Children|Teens|Adults"),
              ("Feeling", "Relaxed|Excited|Curious|Tense|Amused"), ("Inspiration", ""), ("Signature feature", "")]
    play = [(action, choices), (challenge, options), ("Controls", "Keyboard|Pointer|Keyboard and pointer" + ("" if browser else "|Controller")),
            ("Success", "Complete objectives|Survive|High score|Open-ended"),
            ("On failure", "Restart|Checkpoint|Lose resources|No failure")]
    pacing = [("Progression", "Levels|Unlocks|Skills|Story|None"), ("Difficulty", "Casual|Balanced|Hard|Adaptive"),
              ("Session length", "1–5 min|5–15 min|15–30 min|30+ min"), ("Tutorial", "On-screen tips|Interactive|None"),
              ("Accessibility", "Large text|Reduced motion|High contrast|Color-independent cues")]
    style = [("Atmosphere", "Bright|Dark|Cozy|Mysterious|Futuristic"), ("Palette", "Warm dusk|Ocean blues|Earth tones|Monochrome"),
             ("Avoid visually", ""), ("Story", "None|Light|Dialogue|Story driven")]
    result = [("Your vision", vision), ("Gameplay", play), ("Player experience", pacing), ("Art and story", style)]
    if not browser:
        result.append(("Godot production", [("Target device", "Desktop|Mobile|Web"), ("Players", "Solo|Local multiplayer|Online multiplayer"),
                                            ("Music", "None|Ambient|Upbeat|Orchestral"), ("Sound effects", "None|Feedback only|Environmental and feedback"),
                                            ("Existing asset notes", "")]))
    return result + [("Build boundaries", [scope, ("Must include", ""), ("Save for later", ""), ("Leave out", ""), success])]


def defaults(pitch):
    return {"Genre": infer(pitch), "Build scope": "Playable demo",
            "First playtest passes when": "Goal, challenge, ending and restart work"}


def render(mode, pitch, answers, browser):
    lines = [f"{mode} creation", "Target: offline, one-screen 2D browser game" if browser else "Target: Godot project"]
    for _, fields in pages(mode, pitch, answers, browser):
        for label, _ in fields:
            if value := answers.get(label, "").strip():
                lines.append(f"{label}: {value}")
                if label == "Build scope" and value in SCOPE_GOALS:
                    lines.append(SCOPE_GOALS[value])
    return "\n".join(lines + ["Keep deferred and excluded features out. Stop at the agreed scope."])


def interview(mode, name, pitch, preset, art, notes, target):
    answers = defaults(pitch)
    for i in range(len(pages(mode, pitch, answers, False))):
        title, fields = pages(mode, pitch, answers, False)[i]
        print("\n" + title + " (Enter accepts the suggestion or delegates)")
        for key, choices in fields:
            if choices:
                print(" / ".join(choices.split("|")))
            value = input(f"{key} [{answers.get(key, '')}]: ").strip()
            if value:
                answers[key] = value
    brief = (notes + "\n\n" + render(mode, pitch, answers, False)).strip()
    print(f"\nReview project: {name}\n{target}\n{pitch}\nTeam: {preset}\nArt: {art}\n{brief}")
    print("Creates project files only. Live agents may incur costs. Review the plan before coding. Stop at v1.")
    return brief if input("Approve project creation? [y/N] ").strip().lower() in ("y", "yes") else None
