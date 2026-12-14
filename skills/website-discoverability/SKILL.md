---
name: website-discoverability
description: Build a source-traceable URL inventory from Screaming Frog Spider, sitemaps, and Google Search Console Page Indexing exports.
---

# Website Discoverability

Resolve the business using its project folder, website hostname, or exact name from its context heading. Read its existing `context.md` and `business.yaml`. Confirm the website, any additional in-scope hosts, and the exact Search Console property. Use [Environment Check](../environment-check/SKILL.md) to verify the collection routes.

1. Run Screaming Frog in Spider Mode. Prefer the Windows CLI with `--headless --crawl <homepage> --output-folder <directory> --export-format csv --export-tabs Internal:All`. Check the termination state in the CLI log or desktop app before accepting the export. Record normal completion, the URL cap, interruption, or error, with evidence and the crawl scope. Keep any usable partial export.
2. Run the shared sitemap command. Use the configured sitemap, an explicitly approved seed, or homepage robots.txt and the conventional sitemap fallback. Keep raw XML, traversal status, and failures.
3. Export GSC Page Indexing indexed examples and the examples for every available unindexed category. Save each CSV with a category label. Record any unavailable exports and the exact property. These exports contain examples. Performance and URL Inspection belong to separate workflows.
4. Run the shared inventory command with the verified source statuses. Review the run manifest, exclusions, and conflicts before using the inventory. Keep partial outputs with their limitations. Obtain explicit approval before handing a partial run to another workflow.

The output is the in-scope union of discovered URLs, with one row per URL. The command lowercases scheme and host and removes fragments. It preserves HTTP/HTTPS, hostname, path case, trailing-slash, and query variants. Redirects, canonicals, and legacy URLs remain separate records. Keep filtering and remediation downstream.

Use the latest approved [Core Pages](../core-pages/SKILL.md) run when available. The run manifest pins that run and lists approved core URLs absent from all collected sources.

Source flags are `true` for observed URLs, `false` for absence from a completed collection, and blank for unknown. GSC source flags refer to export membership. `google_indexed` is true for indexed evidence, false for unindexed evidence, and blank for missing or conflicting evidence. URL is the join key. Row numbering applies to the current CSV only.

`google_last_crawl` is the latest valid `Last crawled` value for each URL across the indexed and unindexed GSC exports. Preserve date-only precision when GSC supplies a date. Set `google_crawled` to `true` when a valid value exists. Leave both fields blank when crawl evidence is missing. An indexing conflict can coexist with valid crawl evidence.

Outputs live in `projects/<project>/data/discoverability/`. Read [the shared command documentation](../../tools/README.md) for invocation and publication behavior.
