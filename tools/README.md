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

`data/archive/` preserves prior run and export trees. The previous workflow code lives in `archive/skills/`. See [one-time tools](one%20time%20use%20tools/README.md) for standalone scripts.

## Keyword Research

```powershell
uv --no-cache run --offline --no-project --python 3.12 python tools/keyword_research.py 01_MidConstrucion_project --gsc-pages path/to/page/metadata.json --gsc-queries path/to/query/metadata.json
uv --no-cache run --offline --no-project --python 3.12 python tools/keyword_research.py 01_MidConstrucion_project --resume <run-id> --review path/to/review.json
```

Pass a project folder, business name or website. The first command accepts optional GSC evidence and an optional `--review`. On resume, the page report and previously imported query reports reuse their checksummed snapshots. Repeat `--gsc-queries` to add new reports gathered with the same scope. Supply an updated cumulative review bundle. `--cancel <run-id>` closes a partial run and retains its files. A single writer per project can publish at a time. Each successful invocation writes a complete revision. Resume keeps prior revisions and input pins. The per-run manifest points to the active revision, and the parent manifest's `latest_completed_run_id` advances only for a completed run. Invalid evidence fails the command before publishing a revision. A saved partial run returns exit code 0 and explicitly prints its status.

GSC metadata follows the existing saved export layout. Include `property`, `raw_file`, `dimension: "page"` or `dimensions: ["query", "page"]`, `start_date`, `end_date`, `search_type`, and where known `country`, `device`, `data_state` and `api_rows`. CSV columns are `url,clicks,impressions,ctr,avg_position` plus `query` for query reports. CTR is a fraction. Match the page URL exactly after shared normalization, preserving GSC fragments separately. Preserve page totals independently of query rows. Missing data yields empty fields. Query rows outside the filtered URL set remain in the flat export with empty URL IDs.

### Review bundle

The cumulative UTF-8 JSON object has top-level `shortlist_approved`, `scope_approved` and `saved_evidence_approved` boolean checkpoints, `budget`, `market`, `language`, `limitations`, `batches`, `stop_reason`, and a `urls` object keyed by exact inventory URL. Use approvals only once recorded by the user. Include source scope and limitations when historical exports do not cover the full intended scope. A review can omit unfinished sections.

- Per URL, use `shortlisted`, `reason` for excluding a page, `page_type`, approved numeric `business_value`, and `research_approved` for the final research scope.
- Set `page_content` to an object with `path` relative to the bundle, `fetch_status` of `success` or `failed`, and optional `main_id` or `main_attribute` to select the main HTML region. For example, `"main_attribute":{"name":"data-elementor-type","value":"wp-page"}` selects a unique Elementor page container. Add `content_summary`, `services`, `target_locations`, `target_audiences`, and `search_intent` based on the extracted evidence. For unsuccessful fetches, the path can point to the saved error evidence. Provide `content_keywords` as an array of original terms and `query_relevance` as a keyword-to-score object using 0 for irrelevant and positive values up to 100 for relevant. Query and judgment keys use case-folded, whitespace-normalized keywords.
- Use `seed`, `seed_approved` and a `judgments` object keyed by keyword. Each judgment can include numeric `business_relevance`, `search_intent_alignment`, `content_alignment`, the booleans `geographic_compatible`, `service_compatible`, and `keyword_family` and `rationale`. Record `primary`, `secondary` and `mapping_approved` after review. A different primary from the highest-ranked eligible candidate requires `override_reason`.
- Attach original Semrush exports in the top-level `semrush_exports` array of paths relative to the bundle. Add normalized `related_keywords` records with `seed`, `keyword`, `volume`, `keyword_difficulty`, `intent`, `market`. Include the seed's own row where available. Add `competitor_rankings` records with `seed`, `domain`, `ranking_url`, `keyword`, `position`, `competitor_type` (`direct`, `directory`, `publisher`, `other`) and `market`. The `keyword` identifies the actual SERP queried.
- Scoring uses the pinned [global defaults](../config/keyword-research/scoring_defaults.json). Page priority requires approved business value. Keyword eligibility requires documented service and geography compatibility and both business relevance and intent alignment above their configured minimums. Score coverage reports the available weight. Use coverage in approval review without a separate numeric cutoff. Position uses continuous upper bounds (e.g. 3.5 scores 90). Content alignment uses the configured anchors and stays null without successful saved content. Rows without approved business values have no page rank.

Each revision contains the shortlist, content and GSC keyword tables, scored candidates, Semrush terms, competitor evidence, final mapping and summary. `keyword_mapping.csv` has one row per approved research URL. JSON-valued fields encode arrays and objects, with empty CSV cells for unavailable data and `[]` for known-empty lists. `url_id` is a run-local display number. Use `url` for cross-run joins.

### Core queue and collection

The command prints `batch_state` and saves `research_queue.csv`. Core URLs enter first. Set `next_batch_size` to preview a user-requested size. Store each batch as `{"urls": ["https://example.com/"], "size": 10, "reviewed": false}` in the cumulative `batches` array. Core batches may omit `size` for the default. Optional batches require the user's size. Keep previous batches in order, update `reviewed` after user review, and put each researched URL's decision under `urls`. Record the user's stop decision in `stop_reason` after the core queue and current batch are reviewed. Shared terms across URLs are valid.

```powershell
uv --no-cache run --offline --no-project --python 3.12 python tools/keyword_gsc.py 01_MidConstrucion_project --report pages --start-date 2026-09-07 --end-date 2026-12-05 --output path/to/page-export
uv --no-cache run --offline --no-project --python 3.12 python tools/keyword_gsc.py 01_MidConstrucion_project --report queries --url https://midconstruction.com/ --start-date 2026-09-07 --end-date 2026-12-05 --output path/to/batch-query-export
```

Repeat `--url` for batch members. `--probe` sends a single request limited to five rows and saves a probe-marked export for access verification. The research command accepts full exports. Each collection directory has `usage.json` with Search Analytics request counts via its entries, timing, pagination, rows and quota-related HTTP failures. Google load-quota consumption is not reported as a numeric value by this tool. Keep the dates, property, country, device and search type aligned across batches.

A signed-in Keyword Magic CSV can be supplied directly as a `semrush_exports` entry `{"path": "export.csv", "format": "keyword_magic_csv", "seed": "adu builder", "market": "US"}`. The importer reads Keyword, Intent, Volume and Keyword Difficulty (or the legacy KD %). For a reviewed SERP with no relevant competitor, record `no_relevant_competitor_reason` on the URL and retain the SERP evidence with the exports.

Import a structured Keyword Overview **SERP Analysis → URL → CSV** report with a second `semrush_exports` entry such as `{"path":"serp.csv","format":"serp_urls_csv","seed":"adu builder","keyword":"adu builder near me","market":"US","competitor_types":{"backyardadus.com":"direct"}}`. Set keyword to the report query and seed to the page's research seed. Omit competitor_types where classification is pending. The importer keeps Organic rows at their observed positions and snapshots the complete CSV with its other result types and metrics.
