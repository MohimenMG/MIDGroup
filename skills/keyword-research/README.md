# Keyword research tools

## Rank reviewed strong keywords

`rank_strong_keywords.py` takes a reviewed, one-row-per-keyword queue and writes the strong matches sorted by search volume descending, then estimated traffic descending. Use `--sort traffic` to put existing traffic first. Missing metrics sort last. The command prints counts and ranges from the current snapshot.

```powershell
uv run skills/keyword-research/rank_strong_keywords.py --queue <reviewed-queue.csv> --output <ranked-strong-keywords.csv>
```

## Keyword intent annotations

Have the agent review distinct keywords against the business context and save `keyword,intent_match` decisions. The script validates and joins those supplied decisions. It preserves source rows and columns and leaves unreviewed keywords blank.

```powershell
uv run skills/keyword-research/keyword_intent_review.py --export <positions-csv> --review <review-decisions-csv> --output <analysis-dir> --include 'Strong match'
```

The command writes an annotated copy and, with `--include`, a filtered copy. Repeat `--include` to retain multiple reviewed labels. The raw export remains the source of record.

## Keyword research analysis

Supply saved decisions with `--intent-review <decisions.csv>` to add the agent's label to the full inventory and generate `keyword-top-50.csv`. Repeat the flag for successive review batches in order. Later reviewed decisions take precedence. Pass the project file with `--core-topics <core-keyword-topics.csv>` to include and flag its stable offering seeds in the full inventory even when metrics are unavailable.

Use `keyword_research.py` with the approved seed CSV, unified page inventory, and saved reports. Supply comparable Semrush reports for one database and snapshot. Keep separate national and local runs when their metrics differ.

```powershell
uv run skills/keyword-research/keyword_research.py --seeds <seed-csv> --inventory <page-inventory-csv> --positions <positions-csv> --expansion <keyword-magic-csv> --gap <keyword-gap-csv> --gsc <query-page-csv> --targets <reviewed-targets-csv> --output <run-analysis-dir>
```

Repeat `--expansion` and `--gap` for multiple exports. Use CSV with `Keyword, Position, URL, Search Volume` for Positions, `Keyword, Volume` for expansion, `Keyword` plus the report columns for Gap, and `query, page, clicks, impressions, position` for Search Console. The optional reviewed targets CSV has `keyword,intended_url,priority`. Leave the intended URL blank for a reviewed page-gap candidate.

The command exports a deduplicated `keyword-inventory.csv`, source fields in `keyword-evidence.csv`, and a `page-review.csv` driven by reviewed targets and crawl evidence. With seed inputs alone, metrics stay blank. An empty page-review CSV means target decisions have yet to be supplied. Confirm the export schemas against the live reports before relying on the analysis.

## Keyword research page inventory

Run from the repository root:

```powershell
uv run skills/keyword-research/keyword_page_inventory.py --project projects/01_MidConstrucion_project
```

The Python command selects the newest timestamped audit manifest and reads the run's Search Console cross-reference and pinned Spider and List exports. It writes `analysis/keyword-research-page-inventory.csv` under that run and prints the exact output path and URL count. Pass `--run-id` to reproduce a specific audit. Use the CSV as the first lookup for keyword research. It contains one row per candidate page URL with headings, discovery, indexation, and page-level search performance.
