# Playbook

Run the shared [sitemap command](../../tools/README.md#discoverability). Use the configured sitemap or an approved seed. When needed, start from robots.txt and the conventional fallback. Retain fetched XML, traversal records, and failures under the collection directory.

Independent check: inspect collection.json for scope and status. Compare a sample of discovered URLs against the XML and account for failed child sitemaps before handing off the collection directory.

On 2026-12-15 MID's configured sitemap index yielded 76 rows across seven XMLs. Canyon's robots.txt route yielded 16 rows across three XMLs. Both completed without errors. The collector is repeatable for the same source XML; live site changes affect coverage and counts.
