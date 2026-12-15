# Playbook

Prefer the installed Windows CLI in Spider Mode. Use the exact path in [Environment Check](../environment-check/SKILL.md) with `--headless --crawl <homepage> --output-folder <directory> --export-format csv --export-tabs Internal:All`. Use the desktop app when CLI execution is unavailable.

Check the log or desktop status for normal completion, URL cap, interruption, or error. Record scope and the evidence for the status. Retain a usable partial CSV. Check for the Address column and confirm at least one in-scope observation when a usable export is expected.

Independent check: headless Spider Mode passed a three-page fixture. MID's full crawl was verified in the desktop app.

On 2026-12-15 headless Spider Mode completed on Windows for MID (407 crawled, 385 Internal All rows, 5m54s) and Canyon (101 crawled, 94 Internal All rows, 27s). Both commands exited zero and logged normal completion. The crawl count and Internal All row count describe different scopes. Keep the scope, crawl settings and CLI version with the evidence. Live crawl content varies as sites and availability change.
