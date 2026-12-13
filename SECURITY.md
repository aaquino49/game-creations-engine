# Using the engine safely

In the graphics preview, the [AI game flow](docs/ai-games.md) sends your idea, graphics brief, plans and code to selected providers. Enter secrets only in the masked key field. Optional Windows DPAPI storage is tied to your user account. Other software running under that account may also decrypt it. Keep personal details out of the visual description. Review `build.json`, `ART_GUIDE.md` and `project/KICKOFF.md` before sharing project folders. Use **Forget key** to remove a saved key from this account and revoke it at its provider if exposed. Treat generated scripts as untrusted. Review code and use a current browser when opening Play.html.

The Office demo simulates activity locally. Live projects have a different risk profile. Agents execute external programs with your user's access. Some presets skip interactive permission prompts. A provider can charge for a run even if a task fails.

- Review the source, preset, commands, project files and provider settings before launching. Use an isolated development account or disposable environment without sensitive files or credentials. Set provider limits and keep backups.
- Keep the Office on the local machine. Treat management links, notification topics, local configuration and run logs as private. Avoid sharing screenshots containing them.
- Before distributing a snapshot, inspect its contents using [the publishing checklist](docs/publishing.md). A filename allowlist cannot detect a secret pasted into a permitted file.
- Report sensitive issues privately to the repository owner. For public bug reports include sanitized reproduction steps, versions and expected behavior. Revoke any exposed credentials through their provider.
