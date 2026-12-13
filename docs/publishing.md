# Publish a GitHub download

## Match the guide to the build

Check the application you intend to distribute before describing it. The public Desktop Preview 1 has sample games, a tutorial, the Office demo and Godot project creation. The graphics preview adds direct AI generation, model catalogs, coding lane selection and the required graphics step. Keep those features marked as unreleased until the corresponding source and Windows app are available.

| Command | Output |
| --- | --- |
| `python ops/build_desktop.py --out C:\Games\DesktopBuild` | Full Windows desktop app with both playable samples and license notices |
| `python ops/package_preview.py --out C:\Games\SourceBuild` | Engine source ZIP, standalone Glowline source ZIP and checksums |
| Same packaging command with `--windows` | Also exports the standalone Glowline game. Use the first command for the full application. |

## Release the Windows app

Publish the [source](../README.md) at the repository root. Attach **Game-Creations-Engine-Windows.zip** and its matching checksum as assets to a GitHub Release for the same source revision. Users who choose Code → Download ZIP receive source. The release download includes the application, both games and notices. Keep the license files alongside the unsigned executable.

To rebuild, use Windows x64 with Python 3.14 including Tk, PyInstaller 6.22.3, Git, Godot 4.7.2 and its Windows export templates installed. Run `python ops/build_desktop.py --out C:\Games\DesktopBuild` with a fresh output directory. The build exports and tests both games, freezes the application and runs its offline self-test. Include the notices and [Windows start instructions](windows-start.txt) as `START HERE.txt` in the ZIP. For graphics builds also include `docs/ai-games.md` and the matching `docs/screenshots/ai-team.png` and `docs/screenshots/graphics.png`. Preserve the relative paths. Zip the output with these files. Test the ZIP on a clean Windows account, then generate a new SHA-256 checksum before attaching it to the release. Avoid committing the binary to the source tree.

## Prepare the source

If you have the prepared **Game-Creations-Engine-GitHub.zip**, extract it and open the inner folder containing `README.md`. Skip to the upload step.

For a new snapshot, review [the file list](../ops/preview-files.txt). Add any required new assets, source files and tests there. Run from the engine root with a fresh destination outside the checkout.

```powershell
python -m unittest tests.test_launcher tests.test_preview tests.test_portable
python ops/package_preview.py --out "C:\Games\Release01"
```

Extract **GCE-Preview.zip**. Its inner folder is the repository root. Review its contents, including dotfiles, licenses and configuration. Exclude custom presets, local settings, account data, logs, generated games and build outputs. A source snapshot omits Git history.

## Upload the contents

Put **README.md, Start Here.bat, template, scripts and the other files directly at the repository root**. Uploading just the ZIP would force every user to unpack twice.

For a new repository, create an empty repository on GitHub. Leave the initial README, license and ignore file unchecked. Use GitHub Desktop to create a repository from the extracted folder and publish it, or run these commands inside the clean extracted folder with Git installed. Replace the remote URL with yours.

```powershell
git init -b main
git add --all
git status --short
git diff --cached --stat
```

Check the staged list against `ops/preview-files.txt`, including `.gitignore`, `.gitattributes` and their template copies. After review, commit and push.

```powershell
git commit -m "Publish Game Creations Engine preview"
git remote add origin https://github.com/OWNER/REPOSITORY.git
git push -u origin main
```

For an **existing repository**, start with a clean clone and a new branch. Copy in the extracted contents, review additions, changes and files left over from the previous version, and open a pull request. Existing history remains visible to repository readers. Review it before making a private repository public. Avoid force pushes.

## Verify the user experience

1. Check the release tag, README, screenshot captions, relative links and version-specific instructions. Run `python -m unittest tests.test_launcher` on the extracted files.
2. Download **Code → Download ZIP** into a fresh folder. Extract it without cloning or running setup.
3. With Python 3.11+ run **Start Here.bat → Open Office demo**. Confirm the dashboard opens and the demo changes scenes.
4. With Godot and Git, test **Play** and **Make a copy** with a team preset. Open the saved project and run the fast check in [First run](../START-HERE.md).
5. Confirm those steps needed no AI authentication. Test on a second Windows account or machine before announcing broad support.
6. For builds with **Choose graphics**, verify that blank input blocks progress. Return from the team page and confirm style, camera, motion and description persist. Check `ART_GUIDE.md` for a local copy, `project/KICKOFF.md` for a team, and `build.json` for browser output.
7. In a graphics source checkout, run `python -m unittest tests.test_ai_game` and `python ops/test_ai_player.py` with Pillow, Playwright and Chrome installed. These use simulated responses. Record live provider testing separately. Review credentials, project data and billing before any live test.
8. Extract the finished desktop ZIP in a fresh directory and run `& '.\Game Creations Engine.exe' --self-test` from PowerShell. Verify all SHA-256 values against the exact files to upload.

## Optional release assets

Attach `Glowline-Source.zip` separately for Godot users. For a standalone Windows game, install matching Godot export templates and run the packaging command with `--windows` in a fresh output directory. It verifies the exported game and bundles notices. Attach the generated ZIPs and matching `SHA256SUMS.txt` to the release. The Windows game is separate from the Python toolkit.
