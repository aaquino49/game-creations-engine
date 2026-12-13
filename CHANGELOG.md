# Changelog

## 1.6.0 Desktop Preview 2 — 2026-12-13

- Choose Quick or Guided creation for browser games and Godot projects. Guided suggests a genre locally and adapts gameplay questions to your selection.
- Save creative drafts, define a first playtest and review the brief, destination and team before approval.
- Choose Economy, Balanced or Quality for browser games. Local only restricts browser builds to Ollama.
- New Godot teams created with the wizard or `gce init` stop at v1 by default. The wizard also offers an earlier stop at M1.

- The desktop wizard suggests visual direction from your selections and accepts optional notes after the gameplay idea. Choose Pixel art, Paper cutout, Neon grid or Ink sketch, then set camera and motion.
- Browser builds send the brief to planning, coding and QA and keep it in `build.json`. Godot projects record it in `ART_GUIDE.md` or `project/KICKOFF.md`.
- The home and project screens link to the separate Godot download. Browser play and bundled Windows samples need no editor.

### Native AI game preview

- Connect directly to a cloud provider or local Ollama. Optionally remember keys with Windows DPAPI.
- Assign individual models, choose one to four coding lanes and approve a design before generation.
- Generate and revise a standalone browser game. Save the plan, usage and reusable team in build.json.
- Configure work lane counts for the separate Godot team workflow.

## Playable starter and tester preview

- `gce init --starter glowline --yes` installs a playable puzzle campaign with a shared daily board.
  A starter refuses nonempty folders. The CLI respects `init --project` and omits the private notification topic from its summary.
- `gce check` runs agent-free Godot checks with named scenarios, optional captures, logs and a JSON report.
  Startup checks now catch missing screenshots, script errors and missing test summaries.
- `ops/package_preview.py` creates separate engine and game source ZIPs and an optional tested Windows build.

## Studio floor additions (in development)

- Mushroom Grove, Deep Sea Lab and Moonbase Cats are available in the dashboard and standalone viewer.
  Each includes a new crew, team portraits, animated scenery and reduced-motion support.

## Release workflow and upgrades (in development)

- Task acceptance now shows per-criterion QA evidence, scenario, automated check status and the current
  attempt's capture. Release review verifies the recorded screenshot digest.
- Record Windows exports and scenario playtests with `gce builds`. Compare records in Office → Release.
  `gce play --build ID` checks the executable and matching data pack before launching.
- `gce release` and the Office review the same project tasks, approvals, owner decisions, QA and build freshness.
- `gce upgrade` previews generated file changes. Apply and single-step rollback detect local edits.
  Legacy projects can update recognized Office files only.

## 1.9 project review (in development)

- Timeline supports filtering by task and comparing screenshots across attempts with a pinned reference.
  Each caption opens its task. Escape stops playback.
- The task board supports local search, combined filters, sorting, progress by milestone and saved views.
  Choose Watch task in the drawer to follow a task across reloads on this device.
- Cards show unmet prerequisites and direct dependents. Missing dependencies and a dependency loop link
  to the affected task. The board uses the same completion rules as the orchestrator for dependencies.
- Export a Markdown project report from the board, or use `gce report` and `gce report --format json`
  without running the Office. Reports and views leave the project files and task queue untouched.

## 1.8 character updates (in development)

- Robot, Cartoon and Food crews walk between desks and assigned lounge seats. They wave when selected,
  blink on independent timers, rest between assignments and celebrate completion. Reduced motion skips travel.
- Robots have colored shells, animated visors and matching portraits in the team list and inspector.
- Classic and Zombie Siege share pixel portraits, work gestures and selection waves. Classic workers
  sip coffee or nap on breaks. Siege workers walk back to their desks when assigned a job.
  Five zombie designs have distinct strides and animated faces.

## 1.7 (in development)

- The management dashboard now includes all five Studio floor environments, an agent inspector for the
  four themed scenes, and saved light and dark appearances. Robot office is the default.
- Status counts open a filtered board. Board cards support keyboard activation. The inspector prioritizes a
  lane assignment when the same agent is also planning.
- Browser checks exercise environment changes, task details, status filters, saved preferences and
  read-only versus manage controls on a temporary project.

## 1.6.1 (unreleased)

- Retry patches preserve raw Git output. The orchestrator verifies snapshots before resetting a checkout and
  checks the restored tree after conflicts. A failed retry recovery or an unexpected error with unsaved lane
  changes requests STOP. Inspect project/runs/_errors and the task's rebase_work.patch before resuming.
- The dummy orchestration test creates a private run directory inside --base and preserves its siblings.
- Office demo tasks, approvals and totals share scene data. Graph Fit shows the entire dependency map with
  tap-to-zoom. Compact navigation, snapping board columns and pinned table labels improve phone layouts.
- Office reads size-limited POST bodies before returning demo or read-only errors to avoid Windows connection
  resets. Run `python ops/test_office_browser.py` with Playwright and Chromium for the optional browser checks.

From the Gambit setup (2026-12-03): silent-agent watchdog. `run_proc(..., silent_kill_s=)` kills an OpenCode agent that
prints nothing for `silent_kill_minutes` (config, default 10); the agent loop logs `HUNG <agent>` and parks it for
`hung_park_minutes` (default 30) so the fallback chain takes over instead of retrying the hung model.
`ops/probe_models.py` kills the whole process tree on its 150 s timeout (a hung OpenCode probe used to block for 27+ min).

## 1.6.0

From the Zombie Siege retrospective (2026-11-17):
- **Owner decisions from the phone.** The planner asks through plan.json `owner_decisions`. The orchestrator sends
  the question as an urgent ntfy alert with one button per option. A tap posts the answer to a private reply topic
  (`notify.reply_topic`), which the orchestrator polls, so no server or open port is needed. Only the tasks the
  decision `blocks` wait. Reminders come every 4 h outside quiet hours, an optional recommended default applies
  after `default_after_hours`, and answers land in decisions.md and OWNER_REQUESTS.md and trigger a plan.
  Also `gce decide`, `orchestrator.py --test-decision`, and `notify.token`/`notify.server` for a protected or
  self-hosted ntfy. State lives in `project/decisions_open.json`.
- **Planner guard rails.** New tasks whose finding codes (A6-002, R17-001) or title match an open task are skipped.
  Similar titles are flagged as "Task lint" in the PLAN prompt. Fix tasks are added to their milestone's
  not-yet-started gates (regression QA, export, release, final report, or `"gate": true`), with cycle protection.
  New `allow_duplicate` and `gate` task fields, and `auto_gate` config.
- **Bounded measurement tasks.** Bot/balance/soak/pacing tasks get a default run budget when their brief has none
  (`run_budget`) and the longer `measure_timeout_minutes` (90).
- **Status without asking.** STATUS.md shows remaining tasks per milestone, the recent pace and an ETA, plus open
  decisions. A digest goes to the phone at `notify.digest_hours` (08:00, 20:00).
- **Capacity in planning.** The PLAN prompt shows usage limits and Codex's 5-hour/weekly usage.
  `gce preflight` checks each role/step's fallback rule, the topics, capacity and the project's engine version.
- **Templates.** GDD Pacing targets and Decision ladder sections, bot-before-balance gate, one concern per task and
  run budgets in the briefs guide and quarterback role, and interview questions for targets, ladder, per-step
  fallbacks and capacity.

## 1.5.0 (unreleased)

From the Zombie Siege resume (2026-11-14): `brief_areas()` gives tests-only briefs their test files as lane areas and
resolves bare file names against the nearest earlier path on the same line, so such tasks no longer block every
other lane (tests/test_brief_areas.py). New preset `muse-workhorse` (Claude QB, Codex QA/art, paid Muse in all lanes,
Gemini and free DeepSeek as coding fallback).

Web games and Gemini. `"checks": "web"` in a project's `orchestrator/config.json` makes `run_checks()` call
`node game/tools/check.mjs build|test|smoke|shot` (TypeScript type-check + Vite build, Vitest with a
`TESTS: N passed, M failed` line, a Playwright smoke run and a scenario screenshot in headless Edge) instead of Godot;
any `error TS####` or `ERROR:` line fails the attempt. Briefs may name `.ts/.tsx/.mjs/.css/.html/.svg/.webmanifest`
files for lane overlap, and `game/src/dev/scenarios/` is a shared folder. New agent kind `agy:<model>` runs Gemini
through the Antigravity CLI (`agy -p ... --print-timeout 50m`). New preset `gemini-web` (Claude QB, Codex QA/art,
Gemini coder, paid Muse cover). First used by Pocket Pals (a Tamagotchi-style PWA); its `game/` skeleton is the
reference web scaffold.
From the Pocket Pals run: usage-limit sleeps yield to RESTART; tasks no agent can start are DEFERred back to ready; lane A
claims only startable work; WAITING event instead of idle alarms; DEFER no longer pins a task to lane A; shared
read-only references (the art style reference) don't count as lane overlap; supervisor reloads itself on code change;
`game/src/assets/ASSET_INDEX.md` merges with union.

## 1.4.0

One command to set up, start and steer a game: `gce` (`gce.py` at the engine root,
installed as `gce.cmd` by `setup.py` into Python's scripts folder or WindowsApps).
`gce init [DIR]` asks 4 questions (name, pitch, team preset with runnable marks,
art `generated`/`placeholder`), scaffolds via `scaffold()`, writes
`project/KICKOFF.md`, and makes the `M0 scaffold (gce init)` commit; it refuses
non-empty folders. `gce start` runs the README section 4 checks (import, tests,
smoke, screenshot unless `--fast`), refuses a dirty tree unless `--commit`,
launches `start.bat`/`supervise.bat` in minimized consoles when their team is down,
and reuses or starts The Office (`project/.gce/office.json`, `project/.gce/`
git-ignored). Day-to-day: `gce stop [--all]` (`--now` explains the hard stop),
`gce status`, `gce office`, `gce ask "TEXT"` (Office-format `OWNER_REQUESTS.md` +
`PLAN_NOW`), `gce play`, `gce demo [args]`, `gce doctor`, `gce go` (approve the
kickoff plan). README Quick start is the 4-line `setup.py`/`gce init`/`gce start`
block plus `ask`/`stop`/Themes; the skill scaffolds with `gce init`/`gce start`.

gce-2: the AI writes the kickoff plan; adopt an existing Godot game. The
orchestrator runs a kickoff plan first when `project/KICKOFF.md` exists
(`kickoff: turn project/KICKOFF.md into the game plan` + extra prompt section),
writes `GDD.md`/`ART_GUIDE.md` (from new `GDD_TEMPLATE.md`/`ART_GUIDE_TEMPLATE.md`),
fills `ARCHITECTURE.md` SETUP sections, and queues M1 (adopt mode reads the existing
game first); `board["kickoff"]` goes `waiting` then `done` behind the `kickoff_review`
gate (`project/KICKOFF_OK`, `gce go`, 10 s steps honouring STOP/RESTART). The Office
shows `kickoff` planning/waiting banners (manage-mode Approve button posts
`kickoff_ok`), lists the new docs in Notes, and demos `?scene=kickoff`.
`test_harness/setup_test.py --kickoff` + `dummy_agent` kickoff stubs and
`ops/demo_studio.py --kickoff` exercise it. `gce init` adopts Godot folders (up to 2
levels, one `project.godot` only) onto `--branch` (`ai-team`, `--git-init` for
non-repos) via `git mv` to `game/`, template copy minus `game/`, `.gitignore` merge,
engine test runner + `default.gd` + `DevTools` fallback (`game/gce/dev_tools.gd`,
`DevTools`/`GCEDevTools` autoload, byte-identical `project.godot` edit), and the
"Adopt into the Game Creations Engine" commit. README gains "Adopt an existing game";
the skill offers adoption. `dev_tools.gd` quits without the `Game` autoload.

## 1.3.0 (2026-10-24)

Themes carry live data now: the themed page (`/themes/`) polls The Office through
`live.js` (`mapState` + `startLive`), the `themes.js` registry holds the Cartoon,
Robot and Food offices, and adding a theme is two steps (renderer module + one
registry entry). The themes README is rewritten for its new home under The Office.

Teams anyone can run: `presets/claude-only.json` (one Claude subscription, 2 lanes)
and `presets/free.json` (OpenCode free tier only, 2 lanes), each with cost/trade-off
`_about` and a `notes` line about image-generated art waiting without Codex.
`scaffold.py` takes bare preset names, `--list-presets` prints each name with its
first `_about` sentence, and unknown names list what exists.

Demo studio: `python ops/demo_studio.py` runs a real orchestrator with dummy agents
and fake Godot on a realistic 24-task demo board (no accounts, no models, no Godot),
with The Office open read-only (`/` and `/themes/?view=robots`). The scaffold +
harness prologue lives in `test_harness/setup_test.py` now (`prepare_harness`,
`--tasks N`, `--titles demo`), shared with `test_orchestrator.py`; `dummy_agent.py`
sleeps scale with `DUMMY_AGENT_SLOW`.

Setup per preset: `python setup.py --preset NAME` requires only git, Godot (unless
the preset opts out) and the CLIs the preset's agent kinds use; without `--preset`
the check is unchanged plus a final "Presets you can run now: ..." line. `--demo`
also prints the `/themes/` URL and the `demo_studio.py` hint.

Portability guard: `tests/test_portable.py` fails tracked text files with absolute
per-user paths or personal Gmail addresses.

## 1.2.1 (unreleased)

Office zones: the work floor, planning office and break room are separate zones with
glass/partition walls and doorways (`template/office/layout.js` with BFS routing, loaded
before `office.js`). Working agents sit at lane desks, `PLAN_SPOT` or the supervisor seat;
idle/napping/benched agents stay in the break room; pets never enter planning. Routes never
cross walls except through door gaps, the planning lights fade off when nobody plans, and
`tests/office_layout.test.js` (+ Python wrapper) covers zones, overlaps and routing.

Phone-alert topics stay out of git: `scaffold.py` writes the ntfy topic to
`orchestrator/config.local.json`, which the template's `.gitignore` excludes, and leaves
`notify.ntfy_topic` empty in `config.json`. The orchestrator, supervisor, Office notify test and
`ops/sync_from_project.py` read the local file first and still accept a topic in `config.json`
for older projects. The generated game README no longer prints the topic. Added an MIT `LICENSE`.

## 1.2.0 (2026-10-18)

The Office grows a manage mode (`office-manage.bat` / `office/server.py --manage`): token-URL auth
plus a localhost-only host check, a header control bar (Plan now, Restart, Stop, Start, cancellable
flag chips), a Requests panel writing to `project/OWNER_REQUESTS.md`, and a Health panel (model
probes grouped by account, test phone notification, supervisor start). Without `--manage` the
server is read-only exactly as before; `--demo` shows the new UI but rejects every write.

Phase 2: task drawer (Brief/Acceptance/Attempts + Live tail of `.live.log`), screenshot timeline,
Board and dependency-graph views, and manage-mode task actions via `project/commands/` (priority,
status, retry, add-task, with pending chips). The orchestrator streams live logs and runs a command
inbox watcher; the Office fixes the 390 px horizontal scroll.

Phase 3: Stats and Notes views (Office | Board | Graph | Stats | Notes, `?view=` deep links),
incidents, build and polish, demo coverage. Stats (`/api/stats?hours=6|24|72|168`, 30 s cache,
offline hand-drawn SVG): agent scorecards/leaderboard with this-window toggle, DONE-per-hour and
burndown charts with ETAs, lane Gantt with account-limit naps and a now line (bars open the drawer),
FALLBACK routing flow, quota/Codex-meters/OpenCode-spend tables, and a paired supervisor incident log.
Notes (`/api/notes` + `/api/file` extended to the notes docs and milestone reports only) shows every
PLAN pair with duration plus the team reasoning docs. Build (`/api/build`, exe from `play.bat` else
newest `builds/*.exe`, `git describe` tag) adds a manage-mode ▶ Play button that launches `play.bat`
while the team runs. Polish: drawer ✕ is a small top-right icon, one shared button style (danger
variant for Drop/Stop), done/in-progress drawers show the real disabled status with no Drop, graph
nodes show id + ~18 chars of title. `--demo` returns seeded data (30 tasks, growing tail, 3 days of
stats, notes, spend) for every Phase 2/3 read endpoint while keeping the timeline empty and POSTs 409.

Phase 4: Settings, approvals and spend cap. The manage-mode header gains a **Settings** view
(Team, Fallbacks, Lanes, Approval gate, Spend cap; `?view=settings`) backed by `GET`/`POST
/api/config` (stale-write 409, `config.backups/` newest 20, atomic write, `OFFICE config changed`
event; model edits only replace the value after `-m`/`--model`). `bench`/`unbench` inbox
commands park positions live (no restart; 🪑 lounge bubble, fallback cover, `BENCH`/`UNBENCH`
events, persisted to config.json). The approval gate (`approval_gate` + per-task
`needs_approval` via `set_approval`) pauses lane commits on `APPROVAL WAIT`, waits on
`project/approvals/T-x.json` with STOP-aware polling (`await_approval`, auto-approve on
`timeout_minutes`), and records `APPROVAL`/`APPROVAL TIMEOUT` events; the Office adds an ✋
badge with an Approvals modal (`GET /api/approvals` read-only, `POST /api/approval`) and a
"Require my approval" drawer checkbox. The spend cap (`spend_cap`, `opencode stats --days 1
--models` cached 5 min) parks pay-per-use accounts until midnight with one `SPEND CAP` event
per day (💸 bubble, amber/red meter in Stats → Quota and cost). Polish: throughput 0 at the
baseline with gridlines (≤220 px), burndown axes/legend/ticks, lane timeline without the stray
header and "now" on top, content-sized curved routing ribbons, demo spend rows that sum to the
total, inline ▶ Play, left→right graph layers with edge-to-edge routing and fit-to-width, and
deterministic tests (deadline polling, explicit `os.utime`).

## 1.1.0 (2026-10-18)

Positions are roles now, not models. Agents are `quarterback` / `qa_lead` / `coder_1..5`;
the model under each is one swappable field, two positions may share a model as long as
they share its `account`, and `roles` maps the appointed quarterback/QA (legacy
`claude`/`codex` ids and owner tags still resolve). Fallback chains are documented as
the priority order per position. The office shows a Subscriptions panel (one badge per
usage-limit bucket, worst state first) and each agent's model; `probe_models.py` probes
once per account. The office also collapses task and lane bubbles until hovered/tapped,
click to pin.

## 1.0.0 (2026-10-18)

First capture of the engine, taken from Grim Haven while its v2.0 overhaul was running.

- Template: orchestrator (3 lanes, background planner, PLAN_NOW, fallback chains, account-shared limits, OpenAI preemptive handoff, OpenCode live rate-limit abort, PROVIDER DOWN / MODEL GONE parking, `stop_after_milestone`), supervisor (relaunch, stall detection, headless fixer chain), role guides (art = image generation only), Godot 4 scaffold (test runner, DevTools scenarios/screenshots, GameData, Dice).
- Agent tables are config-driven (`label`, `account` per agent) instead of hard-coded.
- `presets/default.json`: the Grim Haven team (Claude plans/reviews, paid Muse codes, Codex QA + art with no art fallback, Codex Luna and free OpenCode models as fallbacks).
- `scripts/scaffold.py` uses the default preset unless told otherwise.
- Ops: `status.py`, `probe_models.py`, `test_orchestrator.py` (dummy-agent end-to-end test), `sync_from_project.py`.
- Docs: README how-to, PLAYBOOK with lessons log, supervising guide with the check-in prompt.
- Examples from Grim Haven. Claude Code skill (`/ai-game-studio`) now reads from this folder.
