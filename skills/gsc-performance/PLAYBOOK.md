# Playbook

Use Search Analytics `POST /webmasters/v3/sites/{siteUrl}/searchAnalytics/query` via the [shared collector](../../tools/keyword_gsc.py). MID's URL-prefix property passed live probes for both page totals and exact-page query rows. For a new property, verify access with a single small read when needed. If the API is unavailable, the Search Console Performance interface is a fallback only after confirming equivalent scope and validating the CSV.

## Page totals

Use `--report pages` without URL filters to get page metrics in bulk for one pinned reporting window. Join the CSV locally by URL to every row in the filtered inventory. Leave clicks, impressions, CTR and average position blank when a URL has no returned row. Keep the original report and row coverage. Page totals drive prioritization before batch selection.

## Batch query evidence

Use `--report queries` with a repeated `--url` for each approved batch URL requiring evidence. The existing command sends one exact-page request per URL before pagination. Reuse saved matching data and avoid refetching accepted batch evidence. Keep page totals independent of query rows. Record anonymization and other coverage limits.

## Verification

Pin property, dates, dimensions, device, country and search type. Reuse suitable saved data first; paginate only while needed. Record request counts, rows and quota errors in usage.json. Check unique keys, CTR fractions and exact URL linkage. A five-row probe verifies access; it is not a production input.

On 2026-12-15, MID returned 289 and 211 bulk page rows in two date windows and 584 and 18 query rows for two exact URLs. All four API requests returned HTTP 200. None needed pagination. Run the collector with the project slug, `--report`, `--start-date`, `--end-date`, and `--output`; see `--help` for the full interface.

An offline pagination fixture returned a full 25,000-row page followed by an empty page. The collector used offsets 0 and 25,000 and preserved all 25,000 rows. Live pagination and quota-exhaustion handling remain separate deployment conditions.
