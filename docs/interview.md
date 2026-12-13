# Setup interview

This interview is for Godot teams. In projects created with the graphics wizard, read the owner's brief in `project/KICKOFF.md` first. Reuse the stated choices and ask only about missing details.

Ask with the AskUserQuestion tool, at most 4 questions per call, 2–3 rounds. Put your recommended option first with "(Recommended)". Tailor the options to the pitch: these are the questions that mattered for Grim Haven, generalized. Skip anything the user already answered.

## Choose an interview

**Quick** covers the pitch, build scope, essentials, exclusions and one observable playtest. Ask for any missing team and graphics decisions, then review. **Guided** adds the rounds below. Keep related questions together and skip details already supplied. A survival game might need energy and recovery rules. A puzzle game might need move rules and hints.

## Round 1: the game

1. **Core loop / genre mechanics.** Offer 2–3 concrete interpretations of their pitch, e.g. for "Darkest Dungeon meets XCOM": hybrid (room-graph crawl + grid fights with cover), pure DD (ranked side-view), pure XCOM (grid maps). Describe what each means to play and how hard it is to build.
2. **Setting and tone.** 3–4 options that fit the mechanics.
3. **Signature systems** (multiSelect): the 3–5 systems from their reference games that define the feel (e.g. stress/afflictions, quirks, Death's Door, a light meter).
4. **Session and campaign length / win condition.** e.g. 1–2 h replayable runs vs 3–5 h campaign with a final boss vs open-ended.

### Optional tuning after the first playtest

**Pacing targets and the decision ladder.** For each mode or victory path, a target band (e.g. "a Normal win in
   35-40 min"). Do the arithmetic with the owner on the spot (day length × days to win), so an impossible target
   surfaces now, not after hours of tuning. Then ask what the team may decide alone when a measurement misses
   (recommended: within +3 min accept; +3 to +8 min use data-only levers; beyond that ask). Both go into the GDD's
   Pacing targets and Decision ladder sections. Zombie Siege needed 4 owner pacing calls, and 3 of them would have
   been covered by such a ladder.

### Agree on the look

Ask what the player should notice first. Capture the reference style, camera, movement, character silhouette, palette, environment and interface. For example, “A side-view fox with a white tail against dark pines. Keep the camera still and show health with three cream leaves.” Record one visible acceptance check for the first playable scene. Treat the choice of art source as a separate production decision.

## Round 2: the team and pipeline

1. **Which models do what.** Defaults that worked: Claude quarterback; Codex QA + art; coders = the user's choice (a strong subscription model like Codex GPT-6-Luna is most reliable; free OpenCode models are fine as coders only with a fallback chain).
2. **Fallbacks and money.** Which agent covers when a model is rate-limited; is a paid API allowed, and only as the last resort? Decide it **per role and per step** now (planning, review, QA of code, QA tasks/audits, art): e.g. "audits use Codex, then Claude, never a free coder". Zombie Siege set the audit rule mid-run and redid three shallow audits.
3. **Art source.** CC0 packs + procedural (no image generation; recommend Kenney packs recolored to a palette), Codex image generation, or reuse of an existing library.
4. **Run mode.** Pause for kickoff approval and stop at v1 by default. Offer an earlier stop at M1. Ask about subscription capacity only when scheduling live work.

## Round 3: scope details (only what the GDD needs)

E.g. character/class structure, the base or meta layer, the pressure mechanic (doom clock, upkeep), multiplayer (usually no), engine (default Godot 4 + GDScript; see `other_engines.md` otherwise), lane count (use the preset or the owner's selection).

## Final review

Show the name, folder, pitch, scope, first playtest, deferred features, graphics, model assignments, paid roles, fallback permissions and stopping point. Let the owner edit or save the brief. Get approval before creating files. Confirm live execution separately when it has not been authorized.

## Setup checks

- After project creation, run `gce preflight --project <dir>`. Add `--notify-test` only if the owner wants a test notification sent.
- The engine itself is current: run `python ops/test_orchestrator.py` (e2e) after any engine change, *before* the
  project starts. Machinery fixes belong between projects.

- `godot --version`, `claude --version`, `codex --version`, `opencode --version`, `git --version`, `python --version` (only for the tools the lineup uses).
- `opencode models` for exact model ids (free ones end in `-free`). Benchmark the candidate free models with `scripts/benchmark_models.py` before putting them in a chain.
- The target folder is empty (or ask before using `--force`).
- Worktree lanes go outside OneDrive/Dropbox (default: the user's home folder).
