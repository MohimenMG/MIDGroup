# MIDGroup tools

Run these commands from the repository root with Python 3.12 or newer. For a local run with Python already installed, use `uv --no-cache run --offline --no-project --python 3.12` if the standard invocation hits a cache permission error. The three active commands use the Python standard library and can also run directly with the installed Python executable.

## Core Pages

Prepare a review CSV with `url,page_type,recommendation,reason,found_from`. Use the homepage as its own discovery source. Include the pages explored with the user, including candidates recommended for exclusion or further review.

```powershell
uv run --no-project --python 3.12 tools/core_pages.py propose --project 01_MidConstrucion_project --proposal path/to/proposal.csv
```

After the user approves the decisions, provide a CSV with `url,decision` for every candidate. Valid decisions are `core`, `not_core`, and `defer`.

```powershell
uv run --no-project --python 3.12 tools/core_pages.py approve --project 01_MidConstrucion_project --run-id core_pages_<timestamp> --decisions path/to/decisions.csv --approval-note "User approved the recorded page decisions"
```

The command maintains one `core_pages.csv` and a run manifest per review. The parent `data/core-pages/manifest.json` records proposals and approvals and points to the latest approved run. Proposals default to the latest completed Discoverability inventory. Use `--source-run-id` to pin the inventory for a test.

## Discoverability

```powershell
uv run --no-project --python 3.12 tools/discoverability.py sitemap --project 01_MidConstrucion_project
```

The sitemap command prints its collection folder. Pass that folder and the status from its `collection.json` to the inventory command. The collector accepts repeatable `--seed` sitemap URLs. Preserve the printed folder if collection is partial.

```powershell
uv run --no-project --python 3.12 tools/discoverability.py inventory --project 01_MidConstrucion_project --spider path/to/internal.csv --spider-status complete --spider-evidence "Spider completed and the crawl cap was not reached" --sitemap-dir path/to/collection --sitemap-status complete --gsc-property https://midconstruction.com/ --gsc-status complete --indexed path/to/indexed.csv --unindexed "Not found=path/to/not-found.csv"
```

Repeat `--indexed` and `--unindexed CATEGORY=PATH` for additional exports. Use `--no-unindexed-examples` when the property explicitly has none. Use `--scope-host` to include approved hostname variants. Stay with the project's configured hostname by default. Use headered UTF-8 CSVs. Screaming Frog's URL column is `Address` and GSC's is `URL`.

Each inventory run snapshots inputs and hashes, then publishes a run directory containing `url_inventory.csv`, `run_manifest.json`, `excluded_urls.csv`, `conflicts.json`, and `discovery_summary.md`. Multi-valued evidence fields hold JSON arrays. Conflicting Screaming Frog observations are recorded separately with ambiguous columns left blank. The original CSVs preserve the full source data. The project registry points to the latest completed run. Consumers should record the run ID and join by `url`. Use an explicitly selected partial run only when the user approves its use. Record that approval with `--partial-approval`.

Exit codes are 0 for completed or approved partial output, 1 for a saved unapproved partial output, and 2 for invalid inputs or a failed command. A verified complete run requires all three sources. If a process stops during publication, verify that the publisher has exited before removing its stale `.publish.lock` directory. The next publish reconciles existing run manifests.

## Discoverability Filter

Filter the latest completed inventory with the latest approved Core Pages decisions. For replay and verification after tool changes, take `--run-id`, `--core-run-id`, and the exclusion prefixes from the earlier filter run's manifest. Compare the output URL sets, decisions, and reason counts with the earlier CSVs.

```powershell
uv run --no-project --python 3.12 tools/discoverability_filter.py --project 01_MidConstrucion_project --exclude-path-prefix /tag/
```

Supply only approved project exclusions. The command reads local Discoverability artifacts and writes one run under the project's `data/discoverability-filter/`. Its three CSVs partition the source inventory into included pages, excluded URLs, and review URLs. An approved core URL missing from discovery is added to the included list with missing status. Each row carries a decision, reason, and evidence. The run manifest records source runs, the inventory checksum, applied prefixes, and counts. The parent `manifest.json` records all completed filter runs and points to the latest one.

`data/keyword-research/` is reserved for the upcoming workflow. `data/archive/` preserves prior run and export trees. The previous workflow code lives in `archive/skills/`. See [one-time tools](one%20time%20use%20tools/README.md) for standalone scripts.
