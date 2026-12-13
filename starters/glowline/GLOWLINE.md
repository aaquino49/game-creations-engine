# Glowline

The packaged Windows sample runs without an editor. To change your own copy, [download Godot Standard](https://godotengine.org/download/windows/) separately, import `game/project.godot` and press F5. A visual brief from the graphics wizard describes future changes. Saving a copy keeps the original art.

A single-player puzzle game for Godot 4.7. Restore twelve mountain valleys by connecting every node to the gold star. There is no timer. A glowing line carries power, and a hollow circle is unlit.

- Click a tile or tap it to rotate clockwise. Right-click to rotate back.
- Use the arrow keys to move, Space or Enter to turn, and Shift for reverse.
- U undoes a move. R restarts. H marks a misplaced tile. Move to another puzzle with the chevrons or Page Up and Page Down.
- Enter advances after a win. M toggles sound. The Motion button freezes scenery and transitions. Escape exits.
- Select Daily or press D for a shared 5×5 puzzle seeded by the UTC date. Compare turns with friends on the same game version. Press D again to return to your campaign. Daily bests are separate.

Progress, best scores and preferences are stored under Godot's user data folder for this game. Automated scenarios skip saving.

## Extend the game

The board model lives in game/scripts/glow_board.gd. Puzzle names, seeds and sizes determine the campaign. The renderer and input handlers live in game/scripts/ui/title_screen.gd. The automated tests solve every puzzle using normal tile turns.

Run from the project root with Godot 4.7 and its console executable on PATH.

```
godot_console --headless --path game --import
godot_console --headless --path game --script res://tests/run_tests.gd
godot --path game
```

For visual QA use default, daily, summit and restored. The controls scenario checks input and persistence. For a guided playthrough use `godot --path game --fixed-fps 30 -- --scenario=tour --quit-frames=420`. The planner can extend the game after you configure your own AI providers. Playing requires no sign-in or network access.
