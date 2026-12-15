# Playbook

Run the shared [inventory command](../../tools/README.md#discoverability) with the Screaming Frog CSV, sitemap collection, indexed examples, and categorized unindexed CSVs. Pin the latest approved Core Pages run when available. A downstream workflow needs explicit approval to use a partial inventory.

Check the manifest, source checksums, URL uniqueness, exclusions, and conflicts. Confirm that the URL union preserves redirect, canonical, path-case, trailing-slash, query and scheme variants. Normalization lowercases scheme and host and removes fragments.

Source flags are true for observed URLs, false for absence from a completed collection, and blank for unknown. GSC flags refer to export membership. google_indexed is true for indexed evidence, false for unindexed evidence, and blank for missing or conflicting evidence. google_last_crawl is the latest valid Last crawled value across saved GSC exports, with date-only precision preserved when supplied. google_crawled is true when that evidence exists. Both crawl fields are blank without evidence. URL is the join key and row numbers are local to the CSV.

Independent check: replay saved exports offline and compare URL sets, evidence columns, conflicts, and counts. No new crawl is needed for this check.

On 2026-12-15 the isolated publication command reproduced MID's 3,962-row inventory and Canyon's 129-row inventory byte for byte from their original exports. All 19 MID and 14 Canyon raw artifact hashes were verified. This check depends on saved input bytes and scope; a new collection can produce a different inventory.
