# {{GAME_NAME}}

{{PITCH}}

Read [the architecture](project/ARCHITECTURE.md) and, if present, the brief in `project/KICKOFF.md`. The graphics wizard records your visual direction there. During planning the team prepares `project/GDD.md` and `project/ART_GUIDE.md`. Until then, see the [design template](project/GDD_TEMPLATE.md) and [art template](project/ART_GUIDE_TEMPLATE.md).

## Play

- [Download Godot Standard for Windows](https://godotengine.org/download/windows/) to edit the project. We tested 4.7.2. Import `game/project.godot` and press F5 to run your current changes.
- Double-click `play.bat` to run `builds/{{EXE_NAME}}.exe` if present. Otherwise it runs `godot --path game`, which requires Godot on PATH.
- **Windows build** (from the release milestone): `builds/{{EXE_NAME}}.exe`.

## The AI team

The Python orchestrator assigns the roles below. Review `orchestrator/config.json` and authenticate the provider CLIs before starting. Agents may execute commands and incur charges.

{{TEAM_TABLE}}

Each task goes **work → automatic checks (import, tests, smoke, screenshot) → QA → review → commit**, up to 3 attempts, in the configured work lanes (lane A in this folder, the others in git worktrees). Planning runs in the background. `orchestrator/supervisor.py` relaunches a dead orchestrator and calls a headless AI fixer when the team stalls.

## Running it

| What | How |
|---|---|
| Start the team | `start.bat` (auto-restarts on crashes) |
| Keep it alive and unstuck | `supervise.bat` |
| Stop after the current step | `stop.bat` (creates `project/STOP`) |
| Reload orchestrator code between tasks | create an empty `project/RESTART` |
| Plan right now (after adding an owner request) | create an empty `project/PLAN_NOW` |
| Live status | `project/STATUS.md` |
| Full event log | `project/events.log` |
| Phone alerts | subscribe in the ntfy app to `notify.ntfy_topic` in `orchestrator/config.local.json` (untracked: anyone who knows the topic can read and send alerts). Set the app's notification priority so "urgent" (decisions) can break through Do Not Disturb |
| Decisions | the team asks only what the GDD's decision ladder doesn't cover. The question arrives on your phone with one button per option; a tap answers it. Or `gce decide` (list) / `gce decide D-4 B`. Only tasks the decision holds wait; reminders every 4 h (not 23:00-07:00) |
| Morning/evening update | a short digest at 08:00 and 20:00: tasks done, what's left, ETA, open decisions, usage limits (`notify.digest_hours`) |
| ETA | top of `project/STATUS.md`: tasks left per milestone, recent pace and a finish estimate |
| Steer the team | write a request under **Open** in `project/OWNER_REQUESTS.md` |
| Change models | edit `coders` / `fallback` in `orchestrator/config.json`, commit, create `project/RESTART` |

One-offs: `python orchestrator/orchestrator.py --plan` (one planning step), `--once` (one task), `--task T-007`.
