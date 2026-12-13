# GDD skeleton (write project/GDD.md from this)

Summarize the player's goal separately from the graphics brief. Record the camera, silhouettes, motion constraints and interface cues that affect gameplay. Refer to the art guide for palette and production details. Use the owner's kickoff notes if present.

The GDD is the team's source of truth, and the coders are mid-tier models: write **concrete numbers, formulas, tables and worked examples**, not intentions. Grim Haven's GDD was ~350 lines; aim for 250–450. Only Claude edits it (changes logged in `decisions.md`).

```markdown
# <Game>: Game Design Document

Owner: Claude (product manager). Agents follow this doc. If something is unclear, make the choice most consistent
with it, log it in project/assumptions.md, and keep going.

## 1. Pitch            (2 paragraphs; session length; input; resolution)
## 2. Pillars          (3–4, each one sentence + why)
## 3. Core loop        (ASCII diagram of the layers and how they feed each other)
## 4..N. Systems       one section per system:
                       - the rules as formulas with named data keys
                       - a table of the content (classes, enemies, buildings...) with key numbers
                       - edge cases (ties, zero, death, overflow)
                       - which data file holds the numbers
## N+1. Presentation   screens list, feedback (damage numbers, barks), look (link ART_GUIDE), audio
## N+2. Data files     table: file -> contents (every balance number lives in game/data/*.json)
## N+3. Campaign / progression / win and lose conditions / save
## N+3b. Pacing targets (owner-set; the team may not change them)
                       one row per mode / victory path: target band in minutes (e.g. 35-40), the
                       arithmetic that makes it reachable (day length x days to win + menus), and how it is
                       measured (balance bot, difficulty, number of runs). Check the arithmetic before any code:
                       a win anchored on night 20 of 140-s days can never fit a 35-min band.
## N+3c. Decision ladder (what the team decides alone)
                       pre-authorised rules for results that miss a target, e.g.
                       | Miss            | Team does, without asking                          |
                       | within +3 min   | accept, note it in the milestone report            |
                       | +3 to +8 min    | data-only levers: day length, night count, costs    |
                       | more than +8    | ask the owner (owner_decisions) with 2-3 options    |
                       Anything the ladder doesn't cover goes to the owner as a decision, never a guess.
## N+4. Milestones     table M0..Mn: goal + "done when" (M0 = scaffold, M1 = smallest playable core loop,
                       last v1 milestone = content + balance + audio + Windows export v1.0.0)
                       + "Out of scope for v1 (expansion candidates)" list
## N+5. Glossary
```

Milestone shape that worked (5 milestones to v1): M1 the core interaction playable from the title screen; M2 the signature systems; M3 the next layer out (the dungeon/run/level); M4 the meta layer (base, progression, saves); M5 content, bosses, balance bot + pass, How to Play, audio, credits, export.

**Bot before balance.** The balance bot is its own gate: "the bot wins competently on Normal" (it plays every
mode the way a decent player would) must be done before any pacing or balance task starts. Zombie Siege spent hours
tuning numbers against a bot that played badly, then had to re-measure everything once the bot was fixed.
