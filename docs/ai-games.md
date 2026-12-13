# From a prompt to a playable browser game

**Applies to the graphics preview.** Desktop Preview 1 does not include this workflow. Check the home screen for **Create with AI** before setting up a key.

Choose **Create with AI** on the desktop home screen. This flow creates a small, original, single-screen Canvas game. You need a compatible chat model and a recent browser. No Git, game editor or AI command-line client is required. The existing **Start a blank game** and **Make a copy** paths create Godot projects and use a separate team configuration.

## 1. Write a brief

Choose **Quick** for essentials or **Guided** for genre-specific questions. You can [save a draft](../README.md#plan-your-first-build) before connecting. Give the game a new folder name and choose where to save it. Describe the player's action, the goal and the visual style. Try this brief.

> Grow a rooftop herb garden before sunset. Click a pot to plant, collect falling raindrops to water it, and harvest ten plants in 90 seconds. Use warm dusk colors and show the rules on screen.

## 2. Describe the graphics

Select **Choose graphics**. Pick **Pixel art**, **Paper cutout**, **Neon grid** or **Ink sketch**. Camera options are Best fit, Side view, Top down, Isometric and Front view. Motion options are Gentle, Energetic, Minimal and Still scenery. Add up to 1,200 characters or leave this blank. For the rooftop garden you could choose **Paper cutout** and write “Layered peach buildings at dusk, turquoise watering cans, bright gold flowers and a dark score strip with large cream numbers.”

Select **Connect a model**. Browser games use a single offline screen with keyboard or pointer controls. Audio and external assets are unavailable.

Every role receives this direction alongside the plan. The game uses procedural Canvas drawing. The reference cards illustrate the styles and do not guarantee an exact result. Use **Edit graphics** on the team screen to revise the brief. The graphics brief is stored in `build.json`. When revising a game, check the brief again. **Load team** restores provider and model assignments, lane count and output cap. Enter your graphics description separately. Browser games need no Godot download.

## 3. Connect

Pick OpenAI, Anthropic, Gemini, OpenRouter or Ollama. For a cloud provider, enter an API key and a chat model ID available to that account. Model IDs shown are editable examples. A chat subscription alone may not include API access. For Ollama, start the server on this computer, choose an installed model and leave the key out. Use a local model if you want processing to remain on your device.

**List models** requests the provider catalog. Choose a chat model or type an ID directly. The catalog can be partial and can include models that do not support text generation.

**Test connection** sends a short prompt using the selected model. It can cost money. A successful test verifies that this model returned text. It does not test every role or guarantee good game code.

Keys stay in the running app by default. **Remember** saves the selected key with Windows user encryption when you continue with **Use for all roles** or **Keep role choices**. **Forget key** clears that provider's session field and local saved key. Revoke exposed keys with their provider. Never paste credentials into the idea, role fields or game code.

## 4. Assign the team

Choose **Use for all roles** for a first run. **Balanced** starts with two coders and 4,096 output tokens per coder and QA. **Economy** uses one coder and 2,048 tokens. **Quality** uses four and 8,192 tokens. Presets keep model assignments. **Local only** blocks cloud builds and tests. Assign Ollama to all active roles for a local build.

**Advanced settings** opens the role table. Set the provider and model ID independently for each row. To add another key, open **Connections**, enter that provider's credentials, then choose **Keep role choices**. Changing providers in a row resets its model to that provider's example or your edited default. **Load team** imports role choices, lane count and output cap from a previous build.json. Check the assignments before running.

There is no automatic model fallback. Generation stops after QA.

| Coding lanes | Work split | Total requests including planning and QA |
| --- | --- | --- |
| 1 | All four functions together | 3 |
| 2 | Game logic and visuals | 4 |
| 3 | Logic, scene, interface | 5 |
| 4 | Initial state, updates, scene, interface | 6 |

The planner defines the shared design. Each coding lane sends one request in parallel. QA receives the drafts, reconciles them and returns the final code. More lanes increase request volume and can hit rate limits. Start with one or two. The separate Godot team wizard also lets you choose one to four work lanes, including the main checkout.

## 5. Create and review

**Review build** shows your scope, playtest, model assignments, request limits and any previous script. Check them before selecting **Approve and start build**. The brief is saved in `build.json`. Leave plan approval on to edit the proposed design before the coding calls. Turn it off to run through QA automatically. **Stop after current calls** prevents later stages. Submitted requests can still finish and incur charges.

The planner requests up to 1,536 output tokens. Each coding and QA request uses the cap shown in Team. The sum is a requested output limit. Input charges, reasoning costs and provider-specific behavior can vary. Use provider billing controls for a monetary limit. Token totals reflect usage reported by the APIs and may be incomplete.

## 6. Play, revise and share

- **Play game** opens Play.html in your browser. Try moving, scoring, losing, pausing and restarting. QA is a model review. You still need to playtest. Generated code can fail or misinterpret the idea.
- **Request changes** starts a new build using the previous game.js. Or choose **Revise existing game** in the idea screen. Pick a fresh name. Only revise trusted files because the selected providers receive the script.
- **Open folder** shows Play.html, game.js and build.json. Share the self-contained Play.html after testing. Keep the report private if it contains sensitive ideas, plans or team details. Editing game.js directly does not change the copy embedded in Play.html.

The game runs in a browser worker with network requests restricted by the page policy. Treat generated JavaScript as untrusted. Review it before playing or sharing, and use an updated Chrome or Edge browser. The animated Office demo is a simulation. Native builds display progress directly in the wizard.

## If something goes wrong

| Symptom | What to check |
| --- | --- |
| No **Create with AI** on Home | Check the build. Preview 1 only offers the Godot project wizard. |
| Cannot continue from graphics | Shorten the optional description to 1,200 characters or fewer. |
| **List models** is empty | Confirm the provider is configured. For Ollama, start the local server on port 11434 and install a chat model. |
| A role fails after a successful test | Test that role's actual provider and model. Testing one connection does not test other roles. |
| The plan looks wrong | Edit it before approval or discard it and revise your idea and graphics. Starting again can incur new charges. |

Check the model ID, permissions, available credit and rate limits. If the response is truncated, increase the output cap or simplify the idea. If gameplay is broken, request a focused revision with the error or unwanted behavior. A new run can incur additional charges.

[Project home](https://github.com/aaquino49/game-creations-engine)
