# Game Creations Engine

A Windows toolkit for building Godot games. Start with a playable puzzle game, create a project from a blank template, or watch a simulated development team in a browser. Optional AI agents can plan tasks, edit files and run tests while you review the work in the Office.

## Windows 11 • Start here

**New here?** [Follow the user journey](USER-JOURNEY.md) to play a sample, make your first change, and decide whether to set up an AI team.

**For the easiest first run**, look under GitHub **Releases** for **Game-Creations-Engine-Windows.zip**. Extract the ZIP, then open **Game Creations Engine.exe**. Choose **Tutorial** to light a path, **Play** to try either game, or **Make a copy → Local only** to create your own project.

The packaged app includes both playable games and the Office simulator. No installation, AI login, Python, Git or Godot is needed for these activities. The preview executable is unsigned. Download only from a trusted release and check its published hash.

![Desktop launcher with Glowline and Star Ferry](docs/screenshots/desktop.png)

## Running the source download

If there is no release yet, choose **Code → Download ZIP**, then **Extract All**. Install [Python 3.11+ for Windows](https://www.python.org/downloads/windows/) with Tcl/Tk and the launcher or PATH option enabled. Open **Start Here.bat**. You can also run `python desktop.py` from the extracted folder.

| Goal | What you need |
| --- | --- |
| Try the tutorial or create a local project | Desktop app or Python with Tk |
| Explore the Office demo | A browser |
| Play either game | Packaged app, or Godot 4.7.2 in source mode |
| Edit a local game | Godot 4.7.2 |
| Create a project with provider settings | Git for Windows |
| Run live agents | Git, Godot, Python and configured provider CLIs |

Open **Tools** for automatic PATH detection and provider setup links. **Found** means the program is on PATH. Verify versions and account access before running a team.

**Star Ferry** is a five-lane arcade game. Collect gold stars, avoid pink storms and deliver your cargo. [Controls and source guide](starters/starferry/STARFERRY.md)

![Star Ferry](docs/screenshots/starferry.png)

**Glowline** has 12 campaign puzzles and a daily board. Rotate tiles to connect the lights. [Controls and source guide](starters/glowline/GLOWLINE.md)

![Glowline puzzle in the Windows build](docs/screenshots/glowline.png)

## Run from PowerShell

Open PowerShell in the extracted folder. Run one command at a time. You can substitute `py -3` for `python`.

```powershell
python launcher.py check
python launcher.py demo
```

To make a permanent copy, use a new folder outside the engine. The following commands need Git and Godot on PATH.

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

**Before starting live agents**, read [the safety notes](SECURITY.md). Some presets permit unattended commands. Agents can change files and incur charges. The wizard saves model selections to the new team project. It never starts live agents or requests API keys.

## License

The engine uses the [MIT license](LICENSE). Bundled Office art and fonts retain their own [notices](template/office/assets/).
