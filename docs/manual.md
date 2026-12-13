# Game Creations Engine operating manual

This manual covers **Godot team projects**. For the graphics preview's direct API workflow, use the [browser game guide](ai-games.md). For a local copy without an orchestrator, import `game/project.godot` in Godot. You can edit that copy without starting a team.

### Creation and approval

Use `python gce.py init MyGame --mode guided` for the full interview or `--mode quick` for scope and playtest criteria. Enter accepts suggestions. Declining or closing input at approval cancels before writing files. Automation can supply an approved `--pitch` and optional `--brief` with `--yes` to skip the interview. Guided mode requires interaction.

New teams created by the wizard or `gce init` pause for kickoff review and stop at v1. Existing projects keep their settings. Desktop **Stop after M1** marks the first milestone as final. Turning off **Allow preset fallbacks** leaves primary roles intact, including pay-per-use coder_1 on Mixed team. Check provider billing controls before a live run.

### Desktop project choices

- **Desktop Preview 1** goes from name and pitch to **Choose team**. The graphics preview adds **Choose graphics** between these steps. Pick a style, camera and motion setting and optionally enter your own visual direction. **Edit graphics** returns to the brief.
- **Local only** creates a game folder without a Git team. The graphics preview records visual direction in the project's root `ART_GUIDE.md`.
- **Team presets** create a Git project. The graphics preview writes the owner's direction to `project/KICKOFF.md`. At kickoff, check the resulting `project/ART_GUIDE.md` against that direction. Selecting a style does not redraw the starter.
- **Lanes** in the graphics preview count the main checkout plus extra worktrees. Choose 1–4. Lane A works in the project, and B through D work in separate directories as needed. The browser game generator uses parallel model calls instead of Git worktrees.
- **Model IDs** for a Godot project go into `orchestrator/config.json`. Sign into the provider CLIs separately. Never paste keys into role fields. An API key saved for a browser game is separate from the CLI login.

[First run](../START-HERE.md) | [Home](../README.md)

Commands below assume the optional `gce` shortcut. Without it, use `python gce.py` from the engine folder with `--project` and the path to your game. See [safety notes](../SECURITY.md) before running live teams.

## Contents

1. [How it works](#1-how-it-works)
2. [Prerequisites](#2-prerequisites)
3. [Start a new game (the easy way: ask Claude)](#3-start-a-new-game-the-easy-way-ask-claude)
4. [Start a new game by hand](#4-start-a-new-game-by-hand)
5. [Running, watching and steering](#5-running-watching-and-steering)
6. [Models, money and the default team](#6-models-money-and-the-default-team)
7. [Themes](#7-themes)
8. [Teams (presets)](#8-teams-presets)
9. [Troubleshooting](#9-troubleshooting)
10. [Keeping the engine up to date](#10-keeping-the-engine-up-to-date)
11. [What's in this folder](#11-whats-in-this-folder)

---

## 1. How it works

```
orchestrator.py (plain Python, no AI) ── owns the task board (project/board.json) and git
  lane A (main checkout) ─┐
  lane B (git worktree) ──┼─ each task: WORK (coder) → CHECKS (Godot import, tests, smoke run, screenshot)
  lane C (git worktree) ──┘             → QA (Codex) → CHECKS → REVIEW (Claude) → commit / merge to main
  planner thread ──────────── PLAN (Claude): writes briefs, promotes tasks, closes milestones, re-plans blocked work
supervisor.py (plain Python) ─ every 2 min: relaunch a dead orchestrator; on a stall, phone alert + headless AI fixer
```

| Role | Default agent | Does |
|---|---|---|
| Quarterback | Claude Opus | Plans milestones, writes task briefs, reviews every change, design and data tasks |
| Coders | Paid Muse Spark 1.3 (OpenCode), one per lane | Implements briefs, runs tests |
| QA + art | Codex (GPT-6.1-Sol) | Tests and playtests changes; makes all art with image generation |
| Fallbacks | Codex Luna, then free OpenCode models | Take over automatically when a model hits a limit or goes down |
| Fixer | Claude → Codex → paid Muse | Called by the supervisor when the team stalls |

Agents never commit and never touch the board; they write a JSON result. A task gets up to 3 attempts, with feedback from checks, QA and review fed into the next one. After 3 failures the work is saved as a patch and the planner rewrites or splits the task. Two tasks run side by side only when their briefs name different files.

The full story (why each piece exists, the failure modes that shaped it) is in [docs/PLAYBOOK.md](PLAYBOOK.md).

## 2. Prerequisites

Windows 11 (the batch files and process handling assume it; see [docs/other_engines.md](other_engines.md) for adapting).

| Tool | Check | Notes |
|---|---|---|
| Python 3.11+ | `python --version` | Standard library only |
| Git | `git --version` | |
| [Godot Standard](https://godotengine.org/download/windows/) (tested on 4.7.2) | `godot --version` and `godot_console --version` | Download the editor separately. Keep both executables together on PATH. Use `godot_console` for checks. |
| Claude Code | `claude --version` | The quarterback. Logged in to your plan |
| Codex CLI | `codex --version` | QA + art (needs built-in image generation). Logged in to your ChatGPT plan |
| OpenCode | `opencode --version`, `opencode models` | Coders. Paid models need the provider key configured in OpenCode |
| ntfy app (optional) | | Phone alerts: subscribe to the topic the scaffold prints |

Put this folder anywhere. Put **game projects anywhere**, but the worktree lanes (`--lane-root`) must be in a short path **outside OneDrive** (e.g. `C:\Users\<you>`), because of Windows' 260-character path limit and OneDrive file locking.

## 3. Start a new game (the easy way: ask Claude)

1. Once per machine, install the Claude Code skill that points at this folder:
   ```
   python "<this folder>\skill\install_skill.py"
   ```
2. Open Claude Code in an **empty folder** for the new game and type either:
   ```
   /ai-game-studio
   ```
   or just describe it: *"Build me a new game with the game creations engine: a cozy farming roguelike..."*
3. Claude will:
   1. **Interview you** (design, setting, length, art style, which models and what you're willing to pay for). Answer the questions; recommended options come first.
   2. Check your tools and probe the models.
   3. Scaffold the project from this engine using the default team (or the one you chose).
   4. Write the game design document, art guide and first backlog of 10–15 tasks.
   5. Verify that Godot imports, tests pass, the smoke run is clean, and a screenshot renders.
   6. Commit, launch `start.bat` and `supervise.bat` in their own windows, and watch the first tasks go through.
   7. Hand over: how to watch, steer and stop. Offer a 20-minute check-in.

From then on the team runs without the chat. You can close Claude Code.

## 4. Start a new game by hand

Prefer `gce init` + `gce start` (see [First run](../START-HERE.md)). The manual path below does the same steps by hand.

```powershell
$E = "<this folder>"
python "$E\scripts\scaffold.py" --target "C:\Games\My Game" --name "My Game" `
    --pitch "One sentence about the game." --lane-root C:\Users\<you>
```

- With no `--agent` flags it uses [presets/default.json](../presets/default.json) (the Grim Haven team). Use `--preset <file>` for another preset, or `--no-preset` plus `--agent`/`--coders`/`--fallback`/`--paid` flags to define a team from scratch. `python scripts/scaffold.py --help` lists everything.
- It prints the push-alert topic and fails if any template placeholder is left unfilled.

Then, in the new folder:

1. Write `project/GDD.md` (start from [docs/gdd_template.md](gdd_template.md). Include numbers, formulas, tables, milestones with "done when").
2. Write `project/ART_GUIDE.md` ([docs/art_guide_template.md](art_guide_template.md)), fill in the SETUP sections of `project/ARCHITECTURE.md`, and record your choices in `project/decisions.md`.
3. Write the first backlog as a JSON list and load it: `python "$E\scripts\write_board.py" . tasks.json`. How to write briefs: [docs/briefs.md](briefs.md). **Every brief must name every file it touches**; that's how lanes run in parallel.
4. Verify (all must pass):
   ```
   godot_console --headless --path game --import
   godot_console --headless --path game --script res://tests/run_tests.gd
   godot_console --headless --path game -- --quit-frames=300
   godot_console --path game --resolution 1280x720 -- --scenario=default --screenshot=C:\tmp\shot.png --frames=60
   python "$E\ops\probe_models.py" .
   ```
 5. `git init -b main`, `git add -A`, `git commit -m "M0 scaffold"`, `git tag M0`.
 6. Double-click `start.bat` and `supervise.bat` (or `explorer.exe start.bat` from a terminal).

## Adopt an existing game

`gce init DIR` in a folder with a `project.godot` (DIR itself or up to 2 levels down) adopts it
instead of scaffolding: it needs a git repo with a clean tree (or `--git-init` to init + commit
as-is), refuses when `orchestrator/`, `office/` or `project/` already exist, when the target branch
(`--branch`, default `ai-team`) exists, when more than one `project.godot` is found, or when
`game/tests/run_tests.gd` is taken. On a new branch from the current HEAD it `git mv`s the Godot
project's contents into `DIR/game/` (skipped when already there), copies the engine's non-game
template files, writes the config and `KICKOFF.md` (mode `adopt`), merges `.gitignore` (owner's
kept), and adds the checks without touching owner code (`game/tests/run_tests.gd` +
`test_case.gd`, `game/dev/scenarios/default.gd`, the DevTools autoload as `game/gce/dev_tools.gd`
registered in `project.godot` as `DevTools` or `GCEDevTools`). It commits as
"Adopt into the Game Creations Engine (gce init)": `main` is untouched, the team runs on the
branch, and the kickoff plan reviews the existing code before tasking. How to undo:
`git switch main && git branch -D ai-team`. Approve the plan with `gce go`.

## 5. Running, watching and steering

| `gce` command | Does |
|---|---|
| `gce init [DIR]` | scaffold a new game (Quick or Guided review, first git commit) or adopt an existing Godot game |
| `gce start [--fast] [--no-checks] [--commit]` | checks, team + supervisor + Office, open browser |
| `gce stop [--all]` | stop after the current step (`project/STOP`) |
| `gce status` | one-screen health view (`ops/status.py`) |
| `gce check [--fast] [--scenario NAME] [--out NEW_DIR]` | run Godot import, tests, smoke and optional scenario captures independently of agents |
| `gce report [--format json]` | read-only milestone progress, blocked work, ready tasks and dependency checks. Defaults to Markdown. |
| `gce office` | start or reuse The Office and open it |
| `gce ask "TEXT"` | owner request → `OWNER_REQUESTS.md` + `PLAN_NOW` |
| `gce decide [D-4 B]` | list the team's open questions, or answer one (same as tapping the button on your phone) |
| `gce preflight [--notify-test] [--probe] [--e2e]` | before a run or a heavy milestone: fallback rule per step, alert and reply topics, Codex capacity, engine version; `--notify-test` sends a test decision to your phone |
| `gce play` | run `play.bat` |
| `gce builds` | list recorded Windows builds and playtest counts |
| `gce play --build ID` | verify and launch the selected local Windows executable |
| `gce release [--build ID] [--json]` | review release readiness without publishing |
| `gce upgrade [--apply \| --rollback]` | preview, apply or undo the last generated-file update |
| `gce demo [args]` | live demo (`ops/demo_studio.py`) |
| `gce doctor` | `setup.py` checks |
| `gce go` | approve the kickoff plan (`project/KICKOFF_OK`) |

### Review a project

Open **Board** and pick a milestone or search by ID, title, owner or prerequisite. On phones, tap
**Filters** for status, milestone, owner, type and sorting. **Waiting** shows open work with unmet
prerequisites. **Ready to start** shows ready tasks with satisfied dependencies. Capacity, approvals
and other scheduling gates still apply. **Most dependents** counts direct open dependents only.
**Retried** finds tasks with more than one attempt. **Reset filters** restores all six columns.

Choose **Watch task** in a task drawer, then **Watching** on the board. **Save view** remembers the
current search, filters and sort. Both lists live in this browser under the current site and project
name. They don't send alerts. Removing a saved view leaves the underlying tasks alone.

**Export project report** downloads a Markdown summary of the full board, including tasks hidden by
filters. From a game folder, run `gce report` for Markdown or `gce report --format json` for automation.
Pass `--project "path/to/game"` from elsewhere. Reports exclude dropped tasks from completion totals
and count them as satisfied prerequisites. Fix the reported dependency loop and rerun to find any
remaining loops. Reports omit briefs, logs and credentials. Review project names and task titles before sharing.

Open **Timeline**, filter by task or milestone and choose **Compare** to pin a reference screenshot.
Step through later attempts or change filters while the reference stays fixed. Select either caption
to inspect its task. **End comparison** releases the reference. Escape closes Timeline and stops playback.

See the [feature guide and milestones](feature-guide.md) for build recording, release checks and upgrade examples.

| I want to… | Do this |
|---|---|
| See how it's going | `python "<engine>\ops\status.py" "<game>"`, or open `project/STATUS.md` (lanes, planner, milestones) and `project/events.log` |
| Get phone alerts | Subscribe to the ntfy topic in `orchestrator/config.local.json` → `notify.ntfy_topic`. That file is git-ignored on purpose: anyone who knows the topic can read and send your alerts |
| Ask for a change | Add a line under **Open** in `project/OWNER_REQUESTS.md`. Then create an empty file `project/PLAN_NOW` so it's planned within ~30 seconds instead of at the next routine plan |
| Stop after the current step | `stop.bat` (creates `project/STOP`). Delete `project/STOP` and run `start.bat` to resume |
| Stop at a milestone | Set `"stop_after_milestone": "M8"` in `orchestrator/config.json`, commit, create `project/RESTART` |
| Reload changed orchestrator code or config | Commit, then create `project/RESTART` (reloads between tasks) |
| Change which models code | Edit `coders` / `fallback` in `orchestrator/config.json`, commit, create `project/RESTART` |
| Play the current build | `play.bat` |
| Have Claude watch it | In a Claude Code chat: *"Set a 20-minute check-in for `<game>` using the engine's docs/supervising.md"* |

**Never** edit `project/board.json` while the orchestrator runs, and never start a second orchestrator in the same project.

**Manage mode (the Office).** `office.bat` is read-only. Double-click `office-manage.bat` (or `python office/server.py --manage`) for controls: the console prints a token URL like `http://localhost:8765/?token=...` — open that (the page keeps the token for the session). The header bar offers **Plan now** (plans within ~30 s), **Restart** (reloads orchestrator code between tasks), **Stop** (finishes the current step then stops; **Start** re-launches via `start.bat` when the team is offline), each pending flag shown as a chip you can cancel; the **Requests** panel sends a line to `project/OWNER_REQUESTS.md` for the next plan; the **Health** panel probes each model, sends a test phone notification, and can start the supervisor. Security: every write needs the token header and only `localhost` may call — `--lan` (phone on the same Wi-Fi) additionally allows the machine's LAN IP, which exposes the controls to your Wi-Fi, so keep the token URL private.

**Settings, approvals and spend cap.** In manage mode the header has a **Settings** view (Team, Fallbacks, Lanes, Approval gate, Spend cap) and an **✋ approvals** badge. Team edits (model/account/label, coder and paid toggles, add/remove positions, coder order ▲▼), fallback chains (chips with ▲▼ ✕, paid-last kept at the end, per-row preview), lane count (1–6; lane A is the main checkout, the rest are worktree lanes), the approval gate (enabled, types, workers, timeout) and the spend cap (daily USD, agents) all save through `POST /api/config` with a stale-write check (409), a `config.backups/` copy (newest 20) and an atomic write; lane additions and most roster changes print "Saved. Restart the team to apply" with a **Restart now** button. **Bench** / **Unbench** (Team panel, Settings cards, or `bench`/`unbench` commands) parks a position live with no restart — benched workers sit in the lounge with a 🪑 bubble and fallbacks cover their steps. When review approves a task that needs approval, the lane waits (✋ on its plate, "waiting for owner approval" in the header) until you **Approve** or **Request changes** in the Approvals modal (`GET /api/approvals` is read-only; timed-out waits auto-approve). The Stats → Quota and cost section shows today's OpenCode spend against the cap (amber at 80%, red at 100%, "parked until 00:00" when capped); capped accounts nap with a 💸 bubble. Free-form `cmd` editing is never allowed: a model change only replaces the value after `-m` / `--model`.

**Views, drawer, task actions.** The header switches **Office | Board | Graph | Stats | Notes | Settings** (Settings is manage-only; remembered locally, deep-linkable as `?view=settings` / `?view=stats` / `?view=notes`). Click any task — a lane plate, worker bubble, board card, graph node, or ticker `T-123` — to open the task drawer: header (status, milestone, type, owner, priority, attempts, depends-on chips), tabs **Brief / Acceptance / Attempts** (per-attempt worker, verdict badges, review summary, QA bugs, screenshot thumbnails, log/patch links with a patch-coloured file viewer), plus a **Live** tab when the task runs on a lane (tails the agent's `.live.log`, auto-scrolls, Watch via the lane plate). **Timeline** plays every `project/runs` screenshot in mtime order with slider, ▶/◀, arrow keys, Play (700 ms loop) and a milestone filter. **Board** groups by Backlog/Ready/In progress/Blocked/Done/Dropped with milestone filter (Done collapses after 20). **Graph** draws the dependency DAG (layers by longest chain, cycles ignored, pan/zoom; nodes show id plus ~18 chars of title). In manage mode the drawer offers priority/status selects, **Retry** (blocked only) and **Drop**, and Board has **+ Add task**; all go through `project/commands/` for the orchestrator (pending ⏳ chips; a 90 s stale warning means the orchestrator predates 1.2).

**Stats, Notes, Play.** **Stats** (`/api/stats?hours=6|24|72|168`, read-only, offline hand-drawn SVG) has a 6 h / 24 h / 3 d / 7 d selector: agent scorecards + leaderboard (all-time, with a "this window" toggle, 🏆 for the top row), DONE-per-hour bars and open-tasks-per-milestone lines with milestone/whole-board ETAs, a lane Gantt (bars START → DONE/BLOCKED/RECOVER/now, click opens the drawer; hatched account-limit rows; now line), a FALLBACK routing flow + per-agent incident counters, per-account quota/limits plus Codex usage meters and OpenCode spend tables (paid models flagged, "spend unavailable" with reason otherwise), and a newest-first incident log pairing each `SUPERVISOR-AI called` with its outcome. **Notes** pairs every `PLAN start/done` with duration and summary alongside `decisions.md`, `assumptions.md`, `PM_NOTES.md` and `project/milestones/*.md` (served through the existing `/api/file`, which still refuses everything else under `project/`). **Play**: the header shows a **▶ Play** button (manage mode only, when the exe exists; tooltip e.g. "Build from 14:02, v1.0") that launches `play.bat` via `POST /api/control {"action":"play"}` — allowed while the team runs; read-only mode shows the build time as text. The exe is the `builds\X.exe` named in `play.bat` (else the newest `builds/*.exe`), tagged with `git describe`.

**Office zones.** The office has three zones so working vs resting reads at a glance: the **planning office** (top-left glass room with whiteboard and meeting table) holds only the planner at `PLAN_SPOT`; the **work floor** (blue planks, lane desks, supervisor corner with the fixer's seat and the corgi's bed) holds `work`/`qa`/`review` at lane desks and `fix` with the supervisor; the **break room** (warm wood, lounge rug, couches, vending/cooler/fridge/coffee) holds everyone idle, napping or benched, with pets wandering the work floor and break room but never entering planning. Walkers route through the planning door and the two partition doorways and never cross walls. The planning office's lights are on only while someone is planning, fading dark over 400 ms otherwise (instant under reduced motion).

More on supervising, including the check-in prompt: [docs/supervising.md](supervising.md).

## 6. Models, money and the default team

[presets/default.json](../presets/default.json) is the Grim Haven lineup as of 2026-10-18.
Positions are roles; the model under each is one swappable field:

| Position | Model | Used for | Cost |
|---|---|---|---|
| `quarterback` | Claude Opus 5.5 | plan, review, design | your Claude plan |
| `qa_lead` | GPT-6.1-Sol | QA, all art | your ChatGPT plan |
| `coder_2` | GPT-6-Luna | first coding fallback | same ChatGPT plan (shares its limit) |
| `coder_1` | Muse Spark 1.3 Contributor (OpenCode) | coding, all lanes | **pay per use** |
| `coder_3`, `coder_4`, `coder_5` | free OpenCode models | coding fallbacks | free, often rate-limited |

Rules baked into the preset (each one learned the hard way):

- **Art has no fallback** (`"qa_lead:work-asset": []`). Models without image generation will "paint" portraits with code and they look terrible. Art tasks wait for the QA lead instead.
- **Paid positions go last** in every chain (`paid_agents`), except where you deliberately make one a coder.
- **QA avoids the model that wrote the code.**
- **Shared accounts share limits.** `qa_lead` and `coder_2` both draw on one OpenAI plan; the orchestrator hands work off early at 97% / 98% usage. The office sidebar shows every subscription's state.
- **Free models are unreliable.** Benchmark them before relying on them (`python scripts/benchmark_models.py`), and never make one the only option for a role.
- **Priority order = fallback chains.** Each `"position:step"` list in `fallback` is tried in order when a subscription runs out (e.g. quarterback falls back to `qa_lead`, then `coder_1`). Edit them in `orchestrator/config.json`, commit, create `project/RESTART`.

To make your own lineup, copy `presets/default.json` to `presets/<name>.json`, edit it, and scaffold with `--preset presets/<name>.json`. Agent specs are `claude:<model>`, `codex:<model>`, `opencode:<provider/model>` or `cmd:<JSON argv with {prompt}>`, each optionally `@account`, or a `{"kind", "model", "account"?, "label"?}` dict. Model ids change; check `opencode models` and `ops/probe_models.py` before a new game. To swap a model, edit its position's `model` (and `cmd` follows automatically on next scaffold — for a running project, edit both `model` and the `-m` in `cmd`).

## 7. Themes

Use the **Studio floor** selector in The Office to switch between **Robot** (default), **Classic**, **Cartoon**, **Food**, **Mushroom Grove**, **Deep Sea Lab**, **Moonbase Cats** and **Zombie siege**. Your browser remembers the environment and light or dark appearance. Changing environments keeps the same project, permissions and controls.

Select a worker or choose an agent below the scene to inspect their assignment. **Open task** shows the task drawer. In Classic, you can also open a task from a worker's name tag. Classic and Zombie Siege use matching crew portraits. Select any status count above the floor to open the matching board cards. Set **Status** to **All** to restore the full board.

The **Themes** link opens the separate read-only page at `/themes/`. Use `/themes/?view=robots` or set `view` to `cartoon`, `food`, `grove`, `reef`, `moon` or `siege`. **Original office** returns to Classic in the main dashboard.

![Cartoon office](screenshots/themes-cartoon.png)
![Robot office](screenshots/themes-robots.png)
![Food office](screenshots/themes-food.png)
![Zombie siege](screenshots/themes-siege.png)

## 8. Teams (presets)

| Name | Needs | Cost | Best for |
|---|---|---|---|
| `default` | Claude, Codex, OpenCode + paid Muse | subscriptions + pay per use | the full Grim Haven team: strongest models, image-generated art, 3 lanes |
| `claude-only` | Claude only | one Claude subscription | trying the engine on a single login; slower (2 lanes, shared limit), no generated art |
| `free` | OpenCode only | nothing | zero-cost experiments; weakest and most rate-limited, no generated art |

List them with `python scripts/scaffold.py --list-presets`, scaffold with `python scripts/scaffold.py --preset <name> ...`, and check a team's tools with `python gce.py doctor --preset <name>`. Presets without Codex have no image generation, so `"qa_lead:work-asset": []` stays empty and asset tasks wait for the QA lead (add art by hand or bring Codex back).

## 9. Troubleshooting

| Symptom | Likely cause → fix |
|---|---|
| `status.py` says orchestrator down | Crashed or stopped. If `project/STOP` exists, that's why. Otherwise `supervise.bat` relaunches it within 2 minutes; check it's running |
| Lots of `USAGE LIMIT` / `FALLBACK` lines | Normal: a model hit its limit and the next in its chain took over. If the paid agent is doing everything for hours, run `ops/probe_models.py` |
| `PROVIDER DOWN` / `MODEL GONE` | A provider is erroring (parked 30 min) or a model was withdrawn (parked 12 h; remove it from the config) |
| A lane is idle while tasks are ready | Usually the ready tasks depend on unfinished ones, or name the same files as running tasks. A real bug if it lasts 20+ min with independent work available; the supervisor will flag it |
| Art tasks waiting a long time | They're waiting for Codex (by design). Check your ChatGPT usage |
| `BLOCKED T-###` | 3 attempts failed. The planner will rewrite or split it. Read `project/runs/T-###/a3/` to see why |
| `RESTART` file sits there for an hour | The reload waits for every lane to finish its current task; a long task delays it |
| Changed the orchestrator and want to know it still works | `python ops/test_orchestrator.py "<game>" --orchestrator <your copy>` (dummy agents, throwaway clone, ~3 min) |

Deeper diagnosis: everything an agent saw and produced is in `project/runs/<task>/a<attempt>/` (prompt, logs, check output, screenshots, result JSON). The failure-mode table in [docs/PLAYBOOK.md §4](PLAYBOOK.md) lists every problem we've hit and its fix.

## 10. Keeping the engine up to date

### Build a local tester preview

For the complete Windows app, follow the [desktop release checklist](publishing.md). The commands below package the source and standalone Glowline.

Run `python ops/package_preview.py --out C:\Releases\Preview --windows` with Godot 4.7.2 and matching
Windows export templates. Omit `--windows` for the two source archives only. Use a dedicated destination.
The command creates a studio source ZIP, a separate editable Glowline project and SHA-256 checksums.
The Windows option also tests the extracted starter, exports an x64 game, gathers engine notices and
checks the executable in isolation. It does not sign or publish the build. Review
`ops/preview-files.txt` when adding runtime files. Only listed files ship in the studio preview.

Each game improves the machinery as problems come up (the supervisor and the check-ins fix the orchestrator live). Bring those fixes home so the next game starts with them:

```powershell
cd "<this folder>"
python ops\sync_from_project.py "<game folder>"            # dry run: what would change
python ops\sync_from_project.py "<game folder>" --apply    # copy machinery in, turning names back into placeholders
python ops\test_orchestrator.py                            # scaffold a fresh game and run it with dummy agents
git diff                                                   # review
git commit -am "Sync from <game>: <what improved>"
```

Then add what you learned to the lessons log at the bottom of [docs/PLAYBOOK.md](PLAYBOOK.md), bump [VERSION](../VERSION) and note it in [CHANGELOG.md](../CHANGELOG.md).

**Upgrade between projects, not during one.** Zombie Siege needed about 12 live orchestrator fixes. Each one interrupted the team, and one hard restart cost 30 minutes. Before the next kickoff: sync, run the e2e test, and run `gce preflight --notify-test` on the new project.

Only machinery is synced (orchestrator, supervisor, batch files, role guides, test runner, DevTools, core helpers). Game code and content never are. `project/PROTOCOL.md`, `ARCHITECTURE.md`, `README`/`CLAUDE`/`AGENTS` templates are owned by the engine: improve them here directly.

The Claude skill reads everything from this folder, so there's nothing to re-install after an update.

## 11. What's in this folder

```
README.md                 first run and download instructions
START-HERE.md             installation, PATH and provider troubleshooting
USER-JOURNEY.md           first playable edit and optional live team
desktop.py                Windows launcher and Godot project wizard
docs/ai-games.md          browser generation guide for builds with Create with AI
VERSION, CHANGELOG.md     engine version history
presets/                  teams: default.json (full team), claude-only.json, free.json
template/                 the project skeleton scaffold.py copies ({{PLACEHOLDERS}} filled in)
  orchestrator/           orchestrator.py, supervisor.py (config.json is generated)
  office/themes/          themed live views served by The Office at /themes/ (cartoon, robots, food, siege, grove, reef, moon)
  project/                PROTOCOL.md, ARCHITECTURE.md, OWNER_REQUESTS.md, decisions.md, roles/*.md
  game/                   Godot 4 scaffold: test runner, DevTools (scenarios, screenshots, failsafe), GameData, Dice
  *.bat                   start / stop / supervise / play
scripts/
  scaffold.py             create a game project from the template + a preset (--list-presets, bare names)
  write_board.py          load the first backlog (board.json + briefs) from a JSON list
  benchmark_models.py     can this model actually fix a bug right now?
ops/
  status.py               one-screen health view of a running game
  probe_models.py         is each agent answering, rate-limited, down or gone?
  test_orchestrator.py    end-to-end orchestrator test with dummy agents on a throwaway clone
  demo_studio.py          live demo: real orchestrator + dummy agents + Office, no accounts needed
  sync_from_project.py    pull machinery improvements from a game back into template/
test_harness/             dummy agent (DUMMY_AGENT_SLOW) + fake Godot used by test_orchestrator.py and demo_studio.py
tests/test_portable.py    portability guard: no per-user paths or personal Gmail addresses in tracked files
docs/
  PLAYBOOK.md             how the machine works, failure modes and fixes, tuning knobs, lessons log
  supervising.md          supervising a running game; the 20-minute check-in prompt
  interview.md            questions to ask the owner before a new game
  briefs.md               how to write task briefs that cheap models can execute
  gdd_template.md, art_guide_template.md, other_engines.md
skill/
  SKILL.md                master copy of the Claude Code skill (/ai-game-studio)
  install_skill.py        installs it to ~/.claude/skills/ai-game-studio, pointing at this folder
```

## License

MIT; see [LICENSE](../LICENSE). The bundled Office art (CC0) and font (SIL OFL 1.1) keep their own licences, included in `template/office/assets/`.
