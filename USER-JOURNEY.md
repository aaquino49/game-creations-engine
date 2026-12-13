# Your first game in Game Creations Engine

Your first goal is to **play a game, save your own copy, and see one change you made on screen**. This walkthrough uses Star Ferry, a game about collecting stars and dodging storms. You can do the whole exercise without an AI account.

| I want to… | Start with | What I'll need |
| --- | --- | --- |
| See what the engine can do | [Explore the app](#1-explore-the-app) | Windows 11 x64 and the packaged app |
| Make something playable | [Copy a game](#2-make-your-own-copy) | The app to save it, Godot to edit it |
| Generate a browser game (graphics preview) | [Describe the game and graphics](docs/ai-games.md) | Chat API key or local Ollama model |
| Develop with a Godot team | [Set up a team](#4-optional-work-with-an-ai-team) | Git, Python, Godot, engine source and provider accounts |
| Come back to my game | [Reopen a project](#5-return-to-your-game-and-share-it) | The project folder you saved |

**Check your launcher.** Desktop Preview 1 goes directly to team selection. Skip the graphics step if it isn't shown. In the newer graphics preview, choose **Create with AI** and follow [the browser game journey](docs/ai-games.md). Describe gameplay and graphics, connect a model, choose how many coding lanes work together, then review and play the result. The rest of this walkthrough focuses on the Godot path.

## 1. Explore the app

1. Open [GitHub Releases](https://github.com/aaquino49/game-creations-engine/releases). Under **Assets**, download **Game-Creations-Engine-Windows.zip**. The **Code → Download ZIP** button gives you source code, which [has different setup steps](START-HERE.md).
2. Choose **Extract All**, open the extracted folder, and double-click **Game Creations Engine.exe**. The Windows preview is unsigned. Use the release from this repository and follow your computer's security policies.
3. Under **Star Ferry**, click **Play**. Press Space to start. Use the arrow keys to catch gold stars and avoid pink storms. Press Escape to return to the launcher.

![Desktop Preview 1 with Play and Make a copy buttons for each game](docs/screenshots/desktop-preview-1.png)

You can also explore two features before making a project.

- **Tutorial** teaches Glowline's puzzle mechanic. Click the vertical tiles until the whole path lights up, then choose **Next step**.
- **Open Office demo** shows a simulated development team in your browser. Explore the board, open a task and switch themes. The workers are demonstrating activity. They can't see or change your game. Exit the launcher to stop the demo.

## 2. Make your own copy

1. Under **Star Ferry**, choose **Make a copy**. For this walkthrough, leave **Start a blank game** for later. A blank game starts with a title screen and needs gameplay added.
2. Name your game **First Flight**. Keep the suggested pitch or write your own. Under **Save inside**, choose a folder you can find again, such as Documents.
3. In the current source choose **Quick → Continue**. Set the playtest to “Deliver twelve stars and restart.” Select **Choose graphics**. Try **Neon grid**, **Front view** and **Gentle**. Describe the look you want, for example “A lavender ship gliding past teal planets, with gold cargo lights.” The brief goes into ART_GUIDE.md. You'll change the starter yourself in the next section.
4. Select **Choose team → Local only → Review project → Approve and create** (Preview 1 uses **Create project**). This makes a new folder called `First Flight`. The original sample stays intact.
5. Choose **Open folder**. Find `game/project.godot` and remember its location. That's the file you'll use to reopen your game.

**You can stop here.** Your project is saved even if you haven't installed Godot yet. A local copy contains the game without an agent team. If you want a team from the beginning, choose a provider in step 4 instead and follow [the team instructions](#4-optional-work-with-an-ai-team).

## 3. Make one visible change

Open **Tools** for the Godot download link if needed. The preview was tested with Godot 4.7.2. Restart the launcher after installation if it doesn't detect Godot.

1. Choose **Open Godot** on the project confirmation screen, or import `First Flight/game/project.godot` in Godot. Press **F5** to play the original version. Notice the mint-colored ship. Press **F8** to stop.
2. In Godot's FileSystem panel, open `res://scripts/ui/title_screen.gd`. Find `const MINT := Color("6bf3db")` near the top.
3. Replace just `6bf3db` with `c79aff`. Save and press **F5** again.

The ship and matching accents should now be lavender. Change the value back to restore the original color. If you still see mint, check that you launched **First Flight** from Godot. **Play** in the launcher always opens the bundled sample.

## 4. Optional work with an AI team

Use this route when you want agents to plan tasks and edit code. **Creating a team saves its settings. Starting it is a separate action that can cost money.** Some presets let agents run commands unattended. Read the [safety notes](SECURITY.md) first.

1. **Create a team project.** Install Git. Start a new copy or blank game and choose **Claude Code**, **OpenCode** or **Mixed team**. Check the model IDs. Sign in through each provider's own tools. Keep credentials out of the model fields. **Found** in Tools means a program was located on PATH. It doesn't confirm account access.
2. **Prepare for a live run.** Install Python and Godot, download the engine source, and follow [the live team setup](START-HERE.md#5-optional-live-team). Run the checks and dry run from the engine source folder, pointing to the new team project. Review the project pitch, provider costs and permissions before starting.
3. **Review the plan.** Start the team using the instructions in that guide. In the project's Office, look at the planned tasks and milestones. If kickoff is waiting for approval, check that the first milestone describes something you can actually play before approving it.
4. **Ask for one change.** For example, “Give the player a three-second countdown before the first star falls.” Use the owner request workflow in the [operating manual](docs/manual.md). Watch the task board for progress or questions.
5. **Playtest the result.** When the work is ready, run your project in Godot. Does the countdown appear? Does the first star wait until it ends? Report what happened and ask for a revision if needed.
6. **Stop deliberately.** Use the stop command in the [live team guide](START-HERE.md#5-optional-live-team) and let the current step finish. Closing the browser tab leaves the live team running.

## 5. Return to your game and share it

Reopen the saved project in Godot's project manager. If it isn't listed, import its `game/project.godot` again. Back up the whole project folder before major changes. Making another copy from the launcher starts over from the bundled sample.

When you're ready to share, export your game from Godot and test the exported build outside the editor. Send players the game build. Keep private configuration, agent logs and management links out of the download. For team projects, the [feature guide](docs/feature-guide.md) covers build history, test evidence and release review.
