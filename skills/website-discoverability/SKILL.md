---
name: website-discoverability
description: Build a source-traceable URL inventory from Screaming Frog Spider, sitemaps, and Google Search Console Page Indexing exports.
---

# Website Discoverability

Resolve the business from its project folder, website hostname, or exact context heading. Read `context.md` and `business.yaml`. Confirm the website, in-scope hosts, and exact Search Console property. Check [Environment Check](../environment-check/SKILL.md) for verified access.

1. Collect the raw crawl with [Screaming Frog Crawl](../screaming-frog-crawl/SKILL.md).
2. Collect the raw sitemap evidence with [Sitemap Collection](../sitemap-collection/SKILL.md).
3. Collect the raw indexing examples with [GSC Page Indexing](../gsc-page-indexing/SKILL.md).
4. Consolidate the saved exports with [Discoverability Consolidation](../discoverability-consolidation/SKILL.md). Verify the run manifest and inspect conflicts and partial inputs before handing off.
5. Pass the inventory under `projects/<project>/data/discoverability/` to [Core Pages](../core-pages/SKILL.md) and [Discoverability Filter](../discoverability-filter/SKILL.md) as needed.
