# Office themes (served by The Office at `/themes/`)

The Office offers Classic, Cartoon, Robot, Food, Mushroom Grove, Deep Sea Lab, Moonbase Cats and Zombie Siege. Changing a Studio floor changes the view of the team. It has no effect on the game's graphics brief, artwork or camera.

The Office serves this page itself: open the **Themes** button in the header, or go directly to `/themes/?view=...` with `cartoon`, `robots`, `food`, `grove`, `reef`, `moon`, `siege` (or `original`, which goes back to the Office). `?view=` deep-links and persists the choice in local storage. The views are read-only: they poll `/api/state` and render it, and never write to the project.

## Live adapter (`live.js`)

`startLive(target, {fetchImpl, intervalMs, onSource})` polls `/api/state` every 3 s, maps it with `mapState(api)` and drives `window.siegeEngine`:

- `mapState` turns Office jobs/lanes/events/milestones into `{agents, milestone}`: working jobs become `coding`/`testing`/`reviewing`/`planning`, benched agents become `break`, limited/down/gone accounts become `break`/`error`, and the current milestone becomes `{id, title, description, status, progress, agentIds}`.
- `startLive` calls `target.connect(snapshot, milestone)` once, then sends `{type: 'snapshot', agents, milestone}` on each poll and `{type: 'disconnected'}` when the Office goes away. Commands open the Office task drawer (`/?task=T-123`) instead of mutating live data.

## Registry (`themes.js`) and adding a theme in two steps

`themes.js` is the registry: `OFFICE_THEMES = {cartoon: {...}, robots: {...}, food: {...}}`, each with `drawOffice/drawDesk/drawPerson/drawFront`, `label`, `kicker`, `title`, `toggleText`, `ariaName`, `background` and `tagline`.

To add a theme:

1. Add a renderer module (e.g. `forest.js`) exporting `drawOffice(s)`, `drawDesk(s, x, y, agent, color)`, `drawPerson(s, x, y, agent, i, behavior, color)` and `drawFront(s)` in the same scene coordinates as `cartoon.js`.
2. Import it in `themes.js` and add one entry to `OFFICE_THEMES`. The view picker, deep links (`?view=forest`), persistence and the siege toggle pick it up automatically.

## Included behavior

- Cartoon, Robot and Food offices share the same rectangular floor plan, desks, lounge, selection, milestone, agent state, tasks and logs. Siege adds pixel artwork, boarded windows, exterior defenses and zombies.
- The scene whiteboard displays the current milestone. Click it or the whiteboard strip below the scene to open the milestone description, status, reported progress and linked assignments. Selecting an assignment opens its agent in the inspector. Milestone progress is shown only when reported by the engine.
- Working agents keep their workstation actions. Off-duty agents run through the front entrance to firing positions in an exterior east-side yard. A new assignment interrupts defense immediately.
- Long-running tests/builds remain engaged. Waiting, errors, blocked work and disconnections have attention indicators.
- Click a scene character, nameplate, desk or roster card to inspect its task and recent output. Hover feedback and persistent name labels keep characters discoverable. Filter the roster, open the first attention request and use contextual task actions. Keyboard access is available through the roster and whiteboard button.
- The initial roster and its task actions are a clearly labeled **local demo**. They simulate state changes and do not execute code or contact an AI service.
- Bright green zombies advance from the east and walk into the yard before they can be targeted. Shots create a small blood impact and knock them over. After landing, bodies stay fully visible for two seconds, then fade over 0.65 seconds. Crew travel speed is 290 scene pixels/second; zombies move at 47–72 pixels/second. Shooters stand still at their posts. Automated defenses cover the yard if all agents are working or still moving into position.
- Occasional random horde bursts add 6–10 extra zombies. Defenders mix single shots with machine-gun bursts and arcing grenades that explode across nearby groups. Reinforcements continue arriving from the right.
- Combat is a bounded local simulation: no AI calls, real task penalties, agent deaths or gameplay-driven scheduling. At most 26 live zombies, 64 fallen bodies, 60 shots and 4 grenades exist at once. The visible tally counts local knockdowns; it is reset when siege is disabled.
- Pause and reduced-motion controls affect animation only. System reduced-motion preferences are respected. Hidden tabs suspend animation.
- The speaker icon enables or mutes gunfire, hit, horde, grenade and explosion effects. Sound starts muted each page load and uses locally synthesized Web Audio effects. Pausing, hiding the tab, reduced motion and disabling siege silence effects immediately; enabling sound requires a click or keyboard activation.
- No external image assets or runtime packages are required. Optional web fonts fall back to installed fonts when offline.

## Connect a development engine

`live.js` already connects this page to The Office. To drive it from another backend, use the same adapter contract through `window.siegeEngine`:

```js
window.siegeEngine.connect({
  milestone: {
    id: 'prototype-03',
    title: 'Milestone 03 · Playable prototype',
    description: 'Integrate the core gameplay systems.',
    status: 'in-progress',
    progress: 65,       // optional; omit when no actual percentage is reported
    agentIds: ['agent-1'],
  },
  snapshot: [
    {
      id: 'agent-1',
      name: 'Atlas',
      role: 'Developer',
      status: 'coding',
      available: false,
      task: 'Implement the inventory system',
      detail: 'Editing inventory components',
      progress: 25,       // optional; omit when actual progress is unavailable
      version: 12,        // optional monotonic sequence for each agent
      logs: ['Task accepted', 'Editing inventory components'],
    },
  ],
  subscribe(receive) {
    // Subscribe once; map your existing engine events to this contract.
    const onUpdate = event => receive({type: 'agent', agent: event.agent});
    engine.on('agent-updated', onUpdate);
    return () => engine.off('agent-updated', onUpdate);
  },
  async command({type, agentId}) {
    // Open the engine's existing UI or dispatch its authorized command.
    // Supported intents: assign, resolve-input, retry, open-task.
    await engine.handleUICommand({type, agentId});
  },
});
```

The `command` handler is optional; without it the connection is read-only. Commands never optimistically alter live agent data; display changes come from engine events. After a disconnect, supply a new full snapshot through `connect`.

### Event contract

| Event | Payload | Purpose |
| --- | --- | --- |
| `agent` | `{type: 'agent', agent: {id, status, ...fields}}` | Merge one agent update; unknown IDs are added |
| `snapshot` | `{type: 'snapshot', agents: [...]}` | Replace all agents, including removals; preserve valid selection |
| `milestone` | `{type: 'milestone', milestone: {...}}` | Set the current milestone and update both whiteboards |
| `disconnected` | `{type: 'disconnected'}` | Mark agents offline and revoke defense availability |

Statuses: `planning`, `coding`, `reviewing`, `testing`, `building`, `waiting`, `idle`, `break`, `completed`, `error`, `blocked`, `disconnected`, `unknown`. Any other status displays as unknown. Agent IDs must be unique nonempty strings.

A milestone requires nonempty `id` and `title` strings. Optional fields are `description`, `status` (`planned`, `in-progress`, `blocked`, `completed`), `progress` (0–100), and `agentIds`. An agent can also link to the milestone with `milestoneId`. Whiteboard rows use those linked agents' actual tasks and statuses. Send a complete milestone object on update; send `null` to clear it. Connecting a new engine without a milestone clears any demo or previous-connection milestone. Disconnection retains the last reported milestone with an offline label.

An explicit `break` is sufficient for defense. An `idle` or `completed` agent also needs `available: true`. Work and attention states take precedence over availability. Aggregate multiple real tasks into an authoritative agent status before sending it to the view. Quiet event streams never imply idle status.

If you provide versions, use monotonic per-agent versions consistently. Duplicate or older versioned updates are ignored. Unversioned partial updates are accepted; reconnect snapshots establish the new baseline. A snapshot must include the full current state and must be delivered in order with subsequent updates.

The adapter guards callbacks from superseded connections, unsubscribes previous connections, rejects invalid snapshots atomically, retains at most 100 log lines per agent and caps visual characters at 12 while keeping the entire roster accessible. Supply sanitized user-facing log messages; never pass secrets to a browser dashboard.

### Mode API

```js
window.siegeEngine.setSiegeMode(true);  // enable and persist
window.siegeEngine.setSiegeMode(false); // disable and persist
window.siegeEngine.getSiegeMode();
window.siegeEngine.setViewMode('original'); // back to the Office
window.siegeEngine.setViewMode('cartoon');  // rounded cartoon renderer
window.siegeEngine.setViewMode('robots');   // robot renderer
window.siegeEngine.setViewMode('food');     // food renderer
window.siegeEngine.setViewMode('siege');    // zombie combat renderer
window.siegeEngine.getViewMode();
window.siegeEngine.getState();          // detached snapshot and selected agent ID
window.siegeEngine.disconnect();
```

Disabling siege removes the horde and combat rendering immediately. One shared scene renderer owns all animation, with no siege background timers or backend subscriptions. Engine updates continue in either mode. If canvas is unsupported or drawing fails, the roster and task controls remain available and siege is disabled.

## Files

- `index.html`, `styles.css`: dashboard structure and responsive appearance.
- `app.js`: controls, task inspector, persisted preferences and public engine adapter.
- `engine.js`: normalized agent/milestone store and behavior rules.
- `scene.js`: shared selection, hover targets, scene whiteboard, siege artwork and animation lifecycle.
- `cartoon.js`, `robots.js`, `food.js`: office renderers registered in `themes.js`.
- `themes.js`: theme registry (`OFFICE_THEMES`, `themeIds`).
- `live.js`: Office `/api/state` adapter (`mapState`, `startLive`).
- `combat.js`: exterior movement, targeting, horde bursts, machine guns, grenades, blood impacts and falling bodies.
- `audio.js`: lazy, muted-by-default audio context, synthesized effects, voice limits and immediate muting.
- `tests/`: behavior, state reconciliation, persistence and animation lifecycle checks.
