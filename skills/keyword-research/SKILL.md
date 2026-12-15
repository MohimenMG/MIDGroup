---
name: keyword-research
description: Research approved core pages first in batches and produce evidence-backed primary, secondary and candidate keyword pools per URL.
---

# Keyword Research

Resolve one business and read its `context.md` and `business.yaml`. Start from the latest completed Discoverability Filter and latest approved Core Pages manifests. Refresh the filter if it no longer reflects the approved core set. Use the [command and review contract](../../tools/README.md#keyword-research) to preview, resume and publish a local run.

1. Collect one bulk page-level report with [GSC Performance](../gsc-performance/SKILL.md). Join page metrics to every filtered URL, with missing metrics left blank.
2. Propose a business-value score for each filtered URL with [Keyword Business Value](../keyword-business-value/SKILL.md). Ask the user about ambiguous business importance and record accepted values.
3. Build and review the [Keyword Research Queue](../keyword-research-queue/SKILL.md). Keep approved Core Pages first and use ten URLs per batch by default.
4. For each approved batch, collect page-query evidence with [GSC Performance](../gsc-performance/SKILL.md) and review the main content with [Keyword Page Content](../keyword-page-content/SKILL.md). Propose one descriptive seed per URL for approval.
5. Collect raw keyword and SERP evidence with [Semrush Browser](../semrush-browser/SKILL.md). Reuse matching seed and market exports. Preserve the actual target query and market for SERP evidence.
6. Score candidates for the individual page. Keep the candidate pool and propose a primary and relevant secondary terms by service, market and lead-generation intent. Preserve repeated terms across URLs. The downstream cannibalization review uses these pools to assign ownership. Record the user's mapping decisions and the review outcome for each batch, including useful additions and unresolved pages.
7. Recommend stopping after core completion when additional batches add little useful intent or evidence. Record the user's stop decision. Publish a cumulative mapping keyed by URL from the current revision; approved scope with unresolved mappings stays `PARTIAL`. Optional URLs outside accepted batches remain in the queue. Separate action planning and keyword ownership review use the published mappings and pools.
