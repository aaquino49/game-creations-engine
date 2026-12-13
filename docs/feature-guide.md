# Game Creations Engine feature guide

Use the table below to find the files and tools for your project. Use the [setup and operating guide](../README.md) for prerequisites and command options.

## Choose the right project

| Workflow | Where visual direction goes in the graphics preview | How to play | What to share |
| --- | --- | --- | --- |
| Create with AI | Each model's prompt and `build.json` | Open `Play.html` in Chrome or Edge | Tested `Play.html` |
| Local only | `GAME_BRIEF.md` and `ART_GUIDE.md` in the project root | Import `game/project.godot` and press F5 | A tested Godot export |
| Godot team | `project/KICKOFF.md`, then the team's art guide | Godot or the recorded build | The verified export and its required files |

The [browser game workflow](ai-games.md) has a separate progress log. Its QA step reviews code and requires a human playtest. The Office demo is simulated. The rest of this guide covers live Godot projects.

## From idea to playable build

| Stage | Available tools | What to check before moving on |
|---|---|---|
| Set up | `gce doctor`, `gce init`, team presets, existing Godot project adoption | Confirm the project path, engine, source control and agent commands. |
| Define the game | [Interview](interview.md), [design document](gdd_template.md), [art guide](art_guide_template.md), kickoff plan, Notes, `gce go` | The owner agrees on the playable goal and acceptance criteria. |
| Start production | `gce preflight`, `gce start`, parallel lanes, planner, review, QA and fallback agents | The active jobs and milestone match the plan. Check capacity and cost controls. |
| Observe | Eight Studio floor environments, agent inspector, lane and task details, live logs | Confirm who is working on what. Scene changes affect presentation only. |
| Triage | Board, saved views, watchlist, dependency warnings, Graph, task history | Identify the first unmet prerequisite or repeated failure. Read its latest attempt. |
| Steer | Owner requests, decisions, approvals, priority changes, team settings, stop and restart | Verify the command result and the next assignment. Write actions require management access. |
| Evaluate | Stats, incidents, usage, milestone progress, screenshots, Timeline, Play | Compare playtest results with the acceptance criteria. Record remaining issues. |
| Hand off | Board export, `gce status`, `gce report`, Notes and Git history | Share the current goal, working build, blockers and next decision after reviewing exported content. |

## Useful views to save

- **Release blockers**. Choose the target milestone, select Blocked and sort by Most dependents.
- **QA queue**. Select the QA task type and Ready to start. The queue still respects scheduling constraints.
- **Repeated failures**. Combine Retried with Blocked status and sort by Most attempts.
- **Owner review**. Watch tasks from the drawer and select Watching. Save the view without a milestone to follow tasks across milestones.

The Office refreshes a saved view against current data. A report is a point-in-time summary of the full board.
For historical comparisons, keep separate dated exports. Browser settings are local to the origin and project
name. They are not synchronized across computers.

## Milestones and how to verify them

### 1. Playtest evidence

Open a task and choose **Acceptance**. The latest numbered attempt supplies the scenario, QA verdict,
automated check summary and screenshot. New QA reports pair each exact criterion with a result and
reproduction notes. Missing, duplicated or obsolete criteria never inherit an overall pass. Older checks
without a scenario or screenshot hash need fresh evidence for release. The task screenshot shows the
worker's game scenario, independent of any exported executable.

### 2. Build history

Commit the game changes and export a Windows build into the project's `builds` folder. Use a unique
filename for each version you want to keep. Record it immediately after export. From the game folder run

```powershell
gce builds --record TinyGame-01.exe
gce builds
```

Use the printed ID in place of BUILD_ID. Launch only trusted local exports.

```powershell
gce play --build BUILD_ID
gce builds --test BUILD_ID --scenario menu --result pass --note "Enter starts level one"
gce builds --test BUILD_ID --scenario menu --result fail --note "Escape loses focus" --task T-1 --criterion 2
```

Use the last command when testing a specific task. Number criteria from 1 in the order shown in **Acceptance**.
The drawer shows the build ID, scenario and result under that criterion for the current attempt. A general
scenario pass cannot clear a failed criterion. Record actual manual results, including failures.
The **Release** view compares two records by file name,
size, recording time, revision and test history. The command checks the executable and optional same-stem
Godot .pck against their recorded SHA-256 hashes. Other DLLs, external content and other platforms are outside
this check. Records live in `project/.gce/builds` on this computer. They do not include binary copies.
Recording captures the current Git revision. It cannot prove which sources produced a pre-existing binary.

### 3. Release review

Open **Release** and select **Recheck**, or run `gce release --build BUILD_ID`. Omitting the ID reviews the
newest record. Add `--json` for automation. Exit code 0 means all recorded checks passed, 1 means review
is needed, and 2 indicates a command or data error. Nothing is published.

The checklist covers all non-dropped tasks, open decisions, pending approvals, completed-task check
results and screenshot hashes, and criterion-level QA on code tasks requiring QA. It checks for a clean
Git game tree matching the recorded tree and an unchanged executable and data pack. At least one manual
playtest is required. The latest result for each recorded scenario and linked criterion must pass. Untested scenarios outside
that list are not inferred, so include every required release scenario in the playtest plan.
A release review is a snapshot. Recheck after changes.

### 4. Project upgrades

Run `gce upgrade` from the game folder for a read-only file list. New projects track generated files in
`orchestrator/template-lock.json`. Keep that file with the project. The managed scope covers the Office,
orchestrator and supervisor scripts, and the rendered protocol. Earlier projects without this file use
the recognized Office snapshot from engine commit `b9f5c4a`. They stay Office-only after upgrading.
Engine changes outside that scope need a separate migration.

Stop the team, supervisor and Office before applying. Review local edits first. A conflict blocks the
whole upgrade. Game files, settings and board history are outside its write set.

```powershell
gce upgrade --apply
gce upgrade
```

Review the diff and restart the Office to verify the update. To undo it, stop the processes again and
run `gce upgrade --rollback`. Only the latest successful apply has a local backup, stored at
`project/.gce/last-upgrade.json`. Rollback refuses to overwrite subsequent edits. Keep a separate project
backup for longer-term recovery.

## Regression checks

For builds with **Choose graphics**, verify that a blank description generates a usable brief. Enter a description, choose a camera and motion setting and return with **Edit graphics**. Check that all selections persist. Confirm the saved output matches the table above. For a browser game, check the result against the brief in addition to playing a round.

From the engine checkout, run `python -m unittest tests.test_release_review tests.test_upgrade`.
These tests use disposable projects and mock game launch. With Playwright installed, run
`python ops/test_office_browser.py` to exercise both Office modes, build comparison and task evidence.

