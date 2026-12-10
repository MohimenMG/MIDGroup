# Technical audit tools

## Technical & On-Page SEO Audit briefing

Run from the repository root with [uv](https://docs.astral.sh/uv/):

```powershell
uv run skills/technical-on-page-seo-audit/technical_on_page_seo_audit.py --project projects/01_MidConstrucion_project --run-id 2026-12-08T170921Z
```

The command reads `data/runs/<run-id>/manifest.yaml` under the selected project. Input paths are relative to that project's `data/` directory.

- Required keys are `run_id`, `business`, `seed_url`, `path_base: business_data_directory`, `sitemap.inventory_csv`, and `screaming_frog.spidercrawl.internal_csv`. Include `screaming_frog.listcrawl: {}` before the list crawl. Add `results_csv` when available.
- Optional keys under the relevant crawl mode are `issues_overview_csv` and `issue_details_csv`. The Spider mode also accepts `crawl_tree_screenshot` and `crawl_cap_reached`.
- Prepare each URL-level issue export as a CSV with `URL`, `Issue Name`, and `Issue Priority` columns. If exporting each issue separately, supply its name and priority on each URL row before concatenating the files. Use exact URLs and the same issue names across crawls. Each input is scoped to its originating crawl.
- The command reads the List Mode `Original Url` and the Spider `Address` so redirects remain distinct. The full coverage CSV includes resources. The briefing also shows an HTML-response view to make page review easier.

The run's `analysis/` receives `technical-on-page-seo-audit.md`, `url-coverage.csv`, and `crawl-structure.csv`, plus `url-issues.csv` when any detail input is available. The combined issue ranking requires both URL-level exports. With Issues overviews alone, the briefing shows per-crawl counts and leaves the combined ranking unavailable.

## Search Console comparison

After the crawl briefing, collect Google Search Console Web Search Analytics by exact page URL for the latest 90 finalized days. Paginate the export and preserve the dates and property. Inspect all sitemap URLs and crawl-only HTML, broken, or redirected pages when the property quota allows. Save the raw exports under the business data directory. Keep inspection errors or skipped URLs in the collection record.

Run in PowerShell 7. The command operates on saved exports and requires no credentials.

```powershell
./skills/technical-on-page-seo-audit/search_console_audit.ps1 -CoverageCsv <url-coverage.csv> -PerformanceCsv <performance.csv> -InspectionCsv @('<inspection.csv>') -OutputDirectory <run-analysis-dir> -Property '<property>' -StartDate yyyy-MM-dd -EndDate yyyy-MM-dd
```

Supply one performance row per URL with url, clicks, impressions, ctr, and avg_position. Supply URL Inspection CSVs with url and coverageState, or the audit aliases google_coverage and google_verdict. Later files take precedence for repeated URL inspections. Use the crawl briefing's url-coverage.csv so original sitemap URLs and Spider URLs remain distinct.

The command writes gsc-url-cross-reference.csv and gsc-indexation-summary.md. The summary groups URLs by discovery and Google coverage and distinguishes recorded zero impressions from missing performance rows. Use Google URL Inspection for per-URL indexation. Record property-wide Page Indexing totals and URL examples separately because those examples are capped. After sitemap cleanup, recrawl the regenerated sitemap and re-inspect priority pages that remain unknown.

