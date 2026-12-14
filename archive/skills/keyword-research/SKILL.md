---
name: keyword-research
description: Build and review keyword evidence for one business from an SEO audit, Semrush and Search Console. Work in progress.
---

# Keyword research workflow

Use the selected project's business context. See [tool commands and inputs](README.md). The full workflow is still being validated.

## Step 1 — Establish the page inventory

Read the selected project's `context.md` and `business.yaml`, then run the Python inventory generator. Use the exact CSV path it prints as the first lookup for keyword research.

### Generate the inventory

Run from the repo root. For a different business, substitute its project folder.

```powershell
uv run skills/keyword-research/keyword_page_inventory.py --project projects/01_MidConstrucion_project
```

The generator selects the newest timestamped audit manifest, reads that run's `analysis/gsc-url-cross-reference.csv` and the Screaming Frog exports pinned in its manifest, then prints the path and row count of `analysis/keyword-research-page-inventory.csv`. Use `--run-id` to reproduce a specific older audit. If the latest run lacks the cross-reference, use the [Search Console comparison](../technical-on-page-seo-audit/README.md#search-console-comparison) to complete its analysis before retrying.

Expect one row per exact page URL, with inferred page type, title, H1, discovery, HTTP status, crawl indexability, redirect and canonical targets, Google coverage, internal links, and page-level performance. The command uses Spider content first and List content for exact original URLs. It filters assets, archives, and pagination. Missing performance stays blank. The current page-type patterns reflect MID's URL structure and may need adapting for another site.

Use the inventory as the first lookup. Start with service, project, and location pages. Use URL, title, and H1 to identify existing topics. Check redirect, canonical, and Google coverage before proposing a landing page. Treat inferred page types as provisional and record any confirmed overrides by URL. Page-level impressions and position describe the URL across its queries.

## Step 2 — Build the keyword and competitor lists

1. Use the page inventory to suggest the site's main commercial landing pages and offering hubs for review. The user selects and opens the pages for the first seed review. Read their headings and descriptions to identify offerings, audiences, and markets. Check coverage across all main divisions and list each in-scope offering before drafting candidate seed phrases. Record each seed's source and mark unconfirmed management priorities as provisional.
2. Export Semrush Organic Rankings → Positions for the audited domain as the existing keyword baseline. Keep the raw export intact, including Semrush Intent, ranking URLs, positions, and metrics. Collect Search Console query-by-page separately and preserve each report's dates and market. Merge the baseline with the proposed seeds, then apply the agreed volume cutoff and agent intent review to identify existing terms worth carrying into expansion. Keep distinct in-scope offerings represented even where the domain has no observed ranking.
3. Before each Keyword Magic batch, run the [seed review checkpoint](#seed-review-checkpoint) against the current inventory. Expand the selected seeds in [Keyword Magic Tool](https://www.semrush.com/kb/617-keyword-magic-tool-manual). Use the native CSV export for each seed and save it in the research session's analysis directory. Record the source seed, database, match mode, and filters with each report. Append the exports, deduplicate by normalized query within the same database, preserve every source seed, and sort volume descending. Record relevance as a review decision. Retain terms with implicit local intent and explicit geographic variants.
4. Complete the [keyword shortlist checkpoint](#keyword-shortlist-checkpoint), then use [Keyword Overview](https://www.semrush.com/kb/257-keyword-overview) for local volume estimates and local search results on the representative queries. Record one evidence row per query and ranking URL with location, device where available, and date. Deduplicate comparable domains by offering and record why each was selected. Organic Rankings → Competitors is an extra source of candidate domains based on shared ranking queries. Use Positions or Pages on selected domains if relevant competitor terms or landing pages need further investigation.
5. Run [Keyword Gap](https://www.semrush.com/kb/28-keyword-gap) against MID and the selected competitors using consistent database, device, and date settings. Review both competitor-only and shared keywords. Keep relevant additions and link them to the service group that justified the comparison.
6. Combine seed, MID ranking, expansion, and gap results into one keyword inventory. Deduplicate by lowercase, whitespace-normalized query while retaining source evidence and market-specific metrics. Save the seed list, competitor shortlist, filters, and review decisions as inputs so a rerun can reproduce the inventory from the same exports.

Finish Step 2 with a combined keyword inventory, a competitor shortlist, and a ranked, clustered research submission. For each keyword, retain its reviewed core topic, intent, source, geography, available metrics, and observed MID URL and position. Preserve every expansion seed and gap evidence row when several sources return the same query. Use those outputs with Step 1 to assign intended URLs, verify indexation, review priority pages, and diagnose gaps in the next stage.

Use the [strong keyword sorter](README.md#rank-reviewed-strong-keywords) to summarize the Positions shortlist before expansion. Sort primarily by search volume for opportunity discovery, with estimated MID traffic as a secondary signal. Use zero MID traffic as visibility evidence. Include relevant approved seeds in expansion even when MID has no observed rank for them.

### Seed review checkpoint

Before the first expansion, compare the website-derived seeds with the latest keyword inventory from Positions and any available Search Console queries. Before later batches, also use the saved expansions. For each proposed seed, check the exact phrase and related queries, existing intent judgments, available volume and rankings, and fit with the business's offerings, audiences, and markets.

Record which seeds to run, replace, add, or defer, with a short reason and the supporting page or keyword evidence. Look for overlooked services, buyer language, audiences, or geographic intent that a main seed is unlikely to surface. A phrase without an observed rank or volume can still be a useful seed if it covers a distinct business offering. Defer singular, plural, word-order, and location variants whose likely results are already covered, unless the variant could reveal a distinct intent or market.

Run a small batch chosen for likely unique coverage. After merging the exports, check which relevant topics each seed added and use that evidence to decide whether further expansion is warranted. Mark seeds backed by site copy as proposed until their business priority is confirmed.

### Keyword shortlist checkpoint

Use four CSVs for the research funnel across all in-scope offerings. Keep one shared inventory and shortlist through competitor discovery. Group by offering later for gap analysis and page mapping.

- `keyword-inventory.csv` is the growing, deduplicated inventory. Rebuild it with all the pinned exports and saved intent decisions at each stage. Sort by comparable search volume and leave pending intent reviews blank.
- `keyword-top-50.csv` is the current list of up to 50 reviewed strong matches sorted by comparable volume. Refresh it from the full inventory at each stage.
- `core-keyword-topics.csv` lives in the project directory. Maintain one base phrase per distinct business intent, independent of traffic or volume. Use plain terms without geographic or promotional modifiers. Update the list when the business scope changes.
- `next-step-seeds.csv` is the complete set of query inputs proposed for the next research step. After each research stage that feeds another keyword tool, the agent reviews the current inventory, top 50, core topics, and coverage, then drafts this CSV in the stage's analysis directory. Include the next step, topic, exact search query, location, supporting keyword and available volume, rationale, and approval status. The agent presents the draft to the user before running the next tool. Apply the user's edits, record approval, and submit only the approved rows. Keep each stage's reviewed list with its analysis.

Use the user-reviewed core topics to draft inputs for two parallel research paths: Keyword Magic expansion and competitor discovery. Convert each relevant core topic into a representative hiring query where needed. The two paths may use different query wording and can run independently. The seed count varies by stage and business. Use semantic judgment to include queries likely to reveal distinct buyer intent, offering, or market evidence. The Top 50 is a view of the strongest current findings and can inform wording. Core topic coverage drives the seed selection. The proposed seeds reflect agent judgment and user approval. The inventory and Top 50 are regenerated from saved inputs and decisions.

1. Validate the native exports against the report counts and expected columns. Record the seed, database, match mode, date, filters, and outcome for each search. Record empty, unusable, or deferred exports so a missing report does not become evidence of zero demand. Check coverage across the site's main divisions and the offerings in scope.
2. Merge Positions, seeds, and valid expansions into the keyword inventory. Deduplicate normalized phrases within the same market and keep the source and observed URL evidence. Use search volume for any agreed review cutoff, with exceptions for business-critical topics. Keep zero estimated site traffic eligible.
3. Review the eligible queries against the business context and save the agent's intent and offering decisions separately from the exports. Filter to the intent labels selected for the run. Mark geographic fit and sort the working list by available comparable search volume. Keep local and national estimates labeled and distinguish an unobserved rank from a reported rank.
4. Save a **high-intent shortlist** with query, offering, intent decision, geography, volume and market, observed position and URL, and source. Flag a small set of representative hiring queries per offering for local competitor discovery. Use close variants as supporting evidence and select an additional query when its intent or market could surface different competitors.

Report input counts, core topic coverage, and evidence gaps before running the parallel paths. Use approved core-derived queries for Keyword Overview. Use the selected competitor domains from that path for Keyword Gap. Save each competitor's discovery seed or seeds, the exact local query, and the evidence supporting the selection.

Merge Keyword Gap results into the same inventory. Keep a keyword-to-competitor evidence table so multiple competitors or discovery seeds can be grouped without duplicating the main keyword row. Record whether the comparison found a gap, checked the query and found no gap, or did not cover the query. Keep competitor names in their own field and use the gap status when grouping keywords without a gap.

Cluster the filtered inventory by reviewed core topic and retain competitor and seed provenance. Submit the resulting research list for review and identify the priority terms to add to Position Tracking for a baseline before changes. Exact target-page decisions and on-page actions follow in Step 3.

### Agent intent review

Review each distinct query against the business's offerings, target customer, and service geography. Record the agent's semantic decision in a separate CSV with `keyword,intent_match`. The three labels are `Strong match` for clear fit with the business objective, `Weak match` for adjacent or ambiguous intent, and `Doesn't match` for mismatched searches such as brand navigation, other businesses, unsupported services, or incompatible markets. Inspect representative results where the phrasing is ambiguous. Use a blank annotation for a query pending review.

Ask which labels to use for the working set if the run objective leaves that open. A foundations run can focus on strong matches. A mature site may also review weak matches for relevant editorial or PR opportunities. The current MID run uses strong matches only. Keep the complete annotations so another run can change the filter without changing the original review.

Run [the annotation command](README.md#keyword-intent-annotations) to add the single `Agent Intent Match` column to a separate copy. The join uses the normalized keyword, so multiple ranking URLs for the same search carry the same reviewed label regardless of row order.

For MID Construction, the inventory identified two commercial sections: multifamily and residential. The header on each landing page led to that division's Services page. Those four pages supplied the initial seed terms for the Los Angeles review.

## Step 3 — Map keywords, prioritize pages, and brief owners

1. Join ranking, expansion, Gap, and Search Console exports by normalized query and compatible report settings. Preserve multiple observed URLs and the source metrics for each. Join crawl and inspection evidence by exact URL. Store the approved topics, intended URLs, and core-page decisions as review inputs. Keep business-critical topics even when volume is unavailable or no rank is observed.
2. Record page coverage, indexation, and ranking separately. Diagnose missing pages, weak content, the wrong URL ranking, confirmed indexation blockers, and low ranks. Inspect the selected pages live to document specific omissions. Rank work by business importance, intent, and the evidence for impact. Carry forward relevant crawl fixes from the technical audit.
3. Give the manager a prioritized list of affected URLs, evidence, recommended action, proposed owner, and acceptance check. Route technical and template fixes to development and targeting, copy, and content structure to SEO or the writer. Record approvals and changes shipped.

For each core URL, record its approved primary keyword group and closely related supporting queries. Give each group one intended URL, or record a page gap. Use search-result intent and the offering to establish fit. Keep the observed ranking URL alongside the intended URL.

### Page targeting and overlap

- Map each reviewed intent cluster to one preferred URL. Keep the strongest observed URL and other observed URLs as evidence. A competitor gap can map to an existing page with matching intent, or to a proposed page when a distinct, approved offering has no suitable destination.
- Flag multiple ranking URLs for review when they serve the same intent. Check for recurring URL switching, divided query impressions, and whether the intended page is losing visibility. Pages that serve different intents can coexist. Give them distinct roles and add contextual internal links where they help the reader.
- If a blog ranks for a hiring query and the search results favor service pages, evaluate the relevant service page as the intended target. Check indexation and canonical status, improve its service coverage and internal links, and retain the blog's informational role. If the results favor guides, the blog can remain the intended page for that query and link to the service as a next step.
- Prioritize by page role and business importance, then cluster demand, ranking opportunity, and issue severity. Give each page an action brief with keyword group, observed and intended URLs, evidence, exact changes, owner, and acceptance check.

| Priority | Evidence | Action |
|---|---|---|
| P1 Improve | Strong hire intent and high demand or a business-critical service. Intended URL ranks below the top five or has no rank observed in a checked target-market report. | Verify indexation and ranking URL, then address content coverage, page targeting, and supporting on-page fixes. |
| P1 Defend | Strong hire intent and high demand or a business-critical service. Intended URL ranks in the top five in the target market. | Protect and monitor the ranking URL. Verify competitor changes and retain the content that serves the query. |
| P2 | Medium fit with high or medium demand, or strong fit with lower demand. | Check whether it merits supporting coverage and queue it after core work. |
| Defer | Mismatched intent, or insufficient evidence of value for this run. | Retain the evidence for a later review. |

Set and record the demand bands after reviewing the combined exports for the target market. Keep unknown rank separate from an observed absence. If a different URL ranks in the top five, resolve targeting before marking the intended page Defend.

## Step 4 — Verify changes and monitor

Capture a baseline for priority terms in Semrush Position Tracking before publishing changes. Track the target location, device, intended URL, and observed ranking URL. After release, verify the changed pages with a targeted recrawl, inspect affected URLs in Search Console when indexation matters, and review rankings and query performance over time. Revisit unresolved issues or ranking URL changes in the next audit.
