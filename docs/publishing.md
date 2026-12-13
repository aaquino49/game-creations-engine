# Publish a GitHub download

## Release the Windows app

Publish the [source](../README.md) at the repository root. Attach **Game-Creations-Engine-Windows.zip** and its matching checksum as assets to a GitHub Release for the same source revision. Users who choose Code → Download ZIP receive source. The release download includes the application, both games and notices. Keep the license files alongside the unsigned executable.

To rebuild, use Windows x64 with Python 3.14 including Tk, PyInstaller 6.22.3, Git, Godot 4.7.2 and its Windows export templates installed. Run `python ops/build_desktop.py --out C:\Games\DesktopBuild` with a fresh output directory. The build exports and tests both games, freezes the application and runs its offline self-test. Zip the output with the notices. Test the ZIP on a clean Windows account, then generate a new SHA-256 checksum before attaching it to the release. Avoid committing the binary to the source tree.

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

1. Confirm the README renders with both screenshots and working links.
2. Download **Code → Download ZIP** into a fresh folder. Extract it without cloning or running setup.
3. With Python 3.11+ run **Start Here.bat → Open Office demo**. Confirm the dashboard opens and the demo changes scenes.
4. With Godot and Git, test **Play** and **Make a copy** with a team preset. Open the saved project and run the fast check in [First run](../START-HERE.md).
5. Confirm no AI authentication was needed for these steps. Test on a second Windows account or machine before announcing broad support.

## Optional release assets

Attach `Glowline-Source.zip` separately for Godot users. For a standalone Windows game, install matching Godot export templates and run the packaging command with `--windows` in a fresh output directory. It verifies the exported game and bundles notices. Attach the generated ZIPs and matching `SHA256SUMS.txt` to the release. The Windows game is separate from the Python toolkit.
