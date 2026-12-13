# Game Creations Engine

Make a game on Windows 11 x64. Generate a browser game from an idea, play two bundled games, edit a copy in Godot, or configure an AI team to develop a Godot project.

**[Download the Windows preview](https://github.com/aaquino49/game-creations-engine/releases/tag/v1.6.0-desktop-preview.2)** · [First-run guide](START-HERE.md) · [Walk through your first game](USER-JOURNEY.md)

Under **Assets**, choose **Game-Creations-Engine-Windows.zip**, extract all files and open **Game Creations Engine.exe**. The preview is unsigned. Check the published SHA-256 digest before running it.

## Windows Desktop Preview 2

Choose **Quick** for a short brief or **Guided** for questions tailored to your game. Save a draft before connecting a model. Review the scope, team and costs before approving generation. Both sample games and local Godot project creation work without an AI account.

If **Create with AI** is missing, you may be running [Preview 1](docs/screenshots/desktop-preview-1.png). Extract Preview 2 into a new folder and launch the executable there.

![Preview 2 home screen with two sample games](docs/screenshots/desktop.png)

## Choose a path

| Goal | Start here | What you need |
| --- | --- | --- |
| Explore without an account | **Play**, **Tutorial** or **Open Office demo** | Packaged app, plus a browser for the Office |
| Edit a sample or start from scratch | **Make a copy** or **Start a blank game**, then **Local only** | Godot to edit and run the saved project |
| Set up a Godot team | Pick a team preset in the project wizard | Git to create the project, then Python, Godot and authenticated provider CLIs for live work |
| Generate a browser game in Desktop Preview 2 | **Create with AI** | A compatible cloud API key or a local Ollama model, plus Chrome or Edge to play |

**[Download Godot Standard for Windows](https://godotengine.org/download/windows/) separately for saved Godot projects.** We tested 4.7.2. Import `game/project.godot` in Godot and press **F5**. The packaged samples and generated browser games run without the editor.

## Plan your first build

Open **Game Creations Engine.exe** from the extracted Windows ZIP. For a source checkout, run `python desktop.py`.

1. Choose **Create with AI**, **Make a copy** or **Start a blank game**. Name the game and describe what the player does.
2. Pick **Quick** to set scope, essentials, a first playtest and exclusions. **Guided** adds genre, audience, gameplay, progression, accessibility, art and story. Godot also supports planning audio, devices and multiplayer. Leave optional fields blank to delegate them.
3. Choose graphics and team settings. **Save draft** stores creative answers and graphics in a local JSON file. Use **Load draft** with the same path and starter. Recheck the destination and team and reattach any revision script. Drafts exclude those settings and credentials. Keep secrets out of free text.
4. Check the destination, scope, models and costs. Edit any section before approval. **Approve and create** saves Godot files. **Approve and start build** starts browser generation. The optional plan review follows the first call.

Try “A stranded robot explores a planet on limited battery power.” Local keyword matching suggests Survival and asks about the biggest threat and how to recover. Change the genre to change the questions. A useful playtest might be “Collect three parts, return to the ship and restart without reloading.”

## Describe the graphics

In Desktop Preview 2, describe gameplay first. Select **Choose graphics**, pick a style, camera and motion, then optionally enter a visual description. For example, “A tiny teal fox crosses a misty pine forest. Use warm lanterns and a cream score panel with leaf icons.”

Leave the description blank to generate direction from the selections.

- **Browser game** — Every model receives the brief. Assign providers and models to the planner, one to four coding lanes and QA. Review the plan, generate the game and open `Play.html`. See [the AI game guide](docs/ai-games.md).
- **Godot project** — The wizard saves your direction in `GAME_BRIEF.md` and `ART_GUIDE.md` for local copies or `project/KICKOFF.md` for teams. A copied starter keeps its artwork until you or your team change it.

## Running the source download

Choose **Code → Download ZIP** for the source of the selected branch. Extract all files, install [Python 3.11+ with Tcl/Tk](https://www.python.org/downloads/windows/) and run **Start Here.bat**. Source mode needs Godot to play the samples. See [setup and troubleshooting](START-HERE.md) for the PATH checks.

**Star Ferry** is a five-lane arcade game. Collect gold stars, avoid pink storms and deliver your cargo. [Controls and source guide](starters/starferry/STARFERRY.md)

![Star Ferry](docs/screenshots/starferry.png)

**Glowline** has 12 campaign puzzles and a daily board. Rotate tiles to connect the lights. [Controls and source guide](starters/glowline/GLOWLINE.md)

![Glowline puzzle in the Windows build](docs/screenshots/glowline.png)

## Run the Godot team tools from PowerShell

Open PowerShell in the extracted folder. Run one command at a time. You can substitute `py -3` for `python`.

```powershell
python launcher.py check
python launcher.py demo
```

To make a permanent Godot team project from the command line, use a new folder outside the engine. The graphics form is part of the desktop wizard. The CLI accepts a longer written brief through `--brief`. The following commands need Git and Godot on PATH.

```powershell
python gce.py init "C:\Games\MyGlowline" --starter glowline --yes
python gce.py check --project "C:\Games\MyGlowline" --fast
python gce.py play --project "C:\Games\MyGlowline"
```

## Go further

- [First run and troubleshooting](START-HERE.md) covers dependencies, project creation and live agents.
- [Operating manual](docs/manual.md) covers team presets, costs, supervision and upgrades.
- [Feature guide](docs/feature-guide.md) covers testing and release review.
- [Publishing guide](docs/publishing.md) explains how to prepare a clean GitHub repository and release downloads.

**Before starting live agents**, read [the safety notes](SECURITY.md). Some presets permit unattended commands. Agents can change files and incur charges. The wizard saves model selections to the new team project. The Godot team wizard does not start agents. The separate browser game flow can incur charges as soon as you test a connection or start generation.

## License

The engine uses the [MIT license](LICENSE). Bundled Office art and fonts retain their own [notices](template/office/assets/).
