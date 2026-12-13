# First run on Windows 11

## 1. Open the app

**Windows release** • Extract Game-Creations-Engine-Windows.zip, open the folder and double-click Game Creations Engine.exe. The initial launch can take a few seconds while Windows loads the bundled games. Keep the app open while playing. The release is unsigned. Follow your computer's software policies.

**GitHub source** • Extract the full Code ZIP, install Python 3.11+ with Tcl/Tk and open Start Here.bat. Run `py -3 desktop.py` from PowerShell for diagnostics, or `py -3 launcher.py` for the classic text menu without Tk. The source version needs Godot to play the samples.

**[Download Windows Desktop Preview 2](https://github.com/aaquino49/game-creations-engine/releases/tag/v1.6.0-desktop-preview.2)** for Quick and Guided creation. Preview 1 has the sample games and Office demo but lacks browser generation.

To verify the ZIP, run `Get-FileHash ./Game-Creations-Engine-Windows.zip -Algorithm SHA256` in the download folder. Compare the result with the Windows entry in `SHA256SUMS.txt` from the same release.

## Create a browser game with an API key (Preview 2)

Use **Create with AI** for direct API access or local Ollama. The [AI game walkthrough](docs/ai-games.md) explains model IDs, role assignments, lane count, optional encrypted storage and costs. The instructions for Godot teams below apply to a separate workflow.

## 2. Try the three starting points

- **Tutorial** lets you rotate the vertical tiles until every tile glows, then guides you to a local copy of Glowline.
- **Play** launches a sample. Escape returns to the launcher. In Star Ferry use the arrows or click lanes to collect twelve stars before losing three shields. In Glowline connect tiles to the star. H gives a hint and D opens the daily puzzle.
- **Open Office demo** opens a browser with simulated workers. Explore the board and Studio floors. Demo writes are disabled. Exit the desktop app to stop the local server.

## 3. Create a game

Select **Make a copy** below a sample or **Start a blank game**. Choose a new name and an existing parent folder. In Preview 1, select **Choose team**. In Preview 2, select **Quick** or **Guided** and **Continue**. Set your first playtest, then **Choose graphics**. Details are optional up to 1,200 characters. Use **Edit graphics** to revise your choices. Select **Choose team → Review project → Approve and create**. Local projects save the brief in `GAME_BRIEF.md` and `ART_GUIDE.md` and teams save it in `project/KICKOFF.md`. The starter artwork stays unchanged until edited.

**Download [Godot Standard](https://godotengine.org/download/windows/) separately to run or edit a saved Godot project.** The desktop browser game flow does not require Godot. If your chosen project folder already exists, use a new name.

- **Local only** saves the game and license without a team. No Git is needed. Import the new game/project.godot in Godot, then press F5. In Star Ferry, try [changing the ship color](USER-JOURNEY.md#3-make-one-visible-change). In Glowline, edit game/scripts/glow_board.gd. The blank template has a title screen ready for your gameplay.
- **Claude Code**, **OpenCode** and **Mixed team** create a full Git project. In Desktop Preview 2, choose 1–4 work lanes, counting the main project as lane A. Edit model IDs for individual roles, or choose **Reset models** to restore defaults. Each model must be available to the corresponding provider. Model names are saved in plain text. Never enter passwords or keys. Authenticate separately with the provider's CLI. Open **Advanced settings** to see model IDs. Check paid roles and fallback settings before approval. This does not run agents.

## 4. Add tools as needed

Open **Tools** to see PATH detection and download links. Restart the app after installing tools. Check again to refresh the current process's view. A Windows Store Python alias may appear even if Python needs installation.

- [Godot Standard](https://godotengine.org/download/windows/) was tested with 4.7.2. Extract both executables together. For project scripts make both godot.exe and godot_console.exe available on PATH.
- [Git for Windows](https://git-scm.com/download/win) is needed for team projects. Configure a Git author name and email for future commits.
- [Python for Windows](https://www.python.org/downloads/windows/) 3.11 or later is needed to run the generated team tools.

For the command examples below, download the engine source as well and run from its extracted folder. Replace the sample path with a **team project**. Local-only projects use Godot directly.

```powershell
python gce.py check --project "C:\Games\FirstGame" --fast
```

## 5. Optional live team

Read [safety notes](SECURITY.md) and [the operating manual](docs/manual.md) first. Use a disposable project. Inspect the chosen [preset](presets/) and generated `orchestrator/config.json`. Install and sign into the command-line tools for that preset using your own accounts. The default team uses Claude Code, Codex and OpenCode. Confirm model availability and spending limits with each provider.

```powershell
python gce.py doctor --preset default
python gce.py preflight --project "C:\Games\FirstGame"
python gce.py start --project "C:\Games\FirstGame" --dry-run
```

Replace `default` with `claude-only` or `free` for a single-provider project. Doctor reports tools without installing anything. A version check alone cannot verify account access. Resolve missing requirements before launch. Running the last command **without** `--dry-run` starts real work and can incur charges. If prompted for kickoff approval, review the plan before running `python gce.py go --project "C:\Games\FirstGame"`. Request a graceful stop with `python gce.py stop --project "C:\Games\FirstGame"`. Allow the current step to finish.

The optional `python setup.py` installs a Claude Code skill and attempts to register the `gce` shortcut. It does not install missing dependencies. Rerun it if you move the engine and use those shortcuts.

## Troubleshooting

| Symptom | Next check |
| --- | --- |
| Window closes immediately | Open PowerShell in the extracted folder and run `py -3 launcher.py check` to see errors. |
| Python opens the Store | Try `py -3 --version`. Confirm 3.11 or newer and reopen PowerShell. |
| Godot or Git missing | Run `godot --version`, `godot_console --version` and `git --version`. Check PATH and reopen the launcher. |
| Missing files or access denied | Extract the entire ZIP to a short writable local path outside synced folders. Use a fresh destination for the game. |
| Checks fail | Inspect the printed report and logs. Include the failing command and tool versions in a bug report. Remove private paths and credentials. |

[Back to the README](README.md)
