---
name: core-pages
description: Shortlist business-critical pages from a saved Discoverability inventory and publish the user's approved list for the Discoverability Filter and Keyword Research.
---

# Core Pages

Run after [Website Discoverability](../website-discoverability/SKILL.md) and before the final [Discoverability Filter](../discoverability-filter/SKILL.md). Open [Environment Check](../environment-check/SKILL.md) for any targeted live checks.

Core pages are the smallest defensible set the business would protect and improve first for organic acquisition. A core page should be a priority for keyword research, on-page optimization, technical fixes, indexability, CTR improvement, and relevant backlinks. Apply the same standard across websites. Let the evidence determine the size of the shortlist.

## Inputs

1. Resolve the project and read `context.md` and `business.yaml` for the homepage, business lines, audiences, services, project types, and locations. Use confirmed business priorities from the current conversation. Consult the relevant approved action plan when a URL's intended destination or retirement is unclear.
2. Given a business, use its `data/discoverability/manifest.json` to resolve the latest completed run, or use a completed run the user names. Read `run_manifest.json` and `url_inventory.csv`. Check the project, hostname scope, collection date, and source coverage. Use the saved sitemap inventory and raw exports when a row needs more provenance. If the consolidated inventory is missing or empty, ask the user to run Website Discoverability first.
3. Read the latest approved Core Pages run and carry forward those decisions by URL. If the user explicitly adopts a named historical mapping or review, use its exact URLs as the approved baseline and record that source in the new run. An unapproved historical list supplies candidates only. If a technical filter baseline exists for the same Discoverability run, use its included, excluded, and review outputs to show the effect of approving each recommendation.

## Shortlist and evaluate

- Start with the homepage and main commercial landing and service pages. Consider hubs, project pages, and articles when they have a distinct acquisition role. Use the saved sitemap and crawled HTML to find candidates. Compare titles, H1s, paths, internal links, and crawl evidence to identify the primary URL for each business offering or search intent.
- For each proposed core URL, state the offering and audience it serves, the search intent it should own, and what the business loses if the page is unavailable or performs poorly. Favor pages that generate or assist qualified enquiries, represent a confirmed business priority, or already earn meaningful organic traffic or links. Group overlapping URL variants under the intended destination. Page type and navigation placement are supporting evidence.
- Use indexed and unindexed GSC exports to surface candidates the sitemap or crawler missed. Use saved GSC performance, keyword, conversion, or backlink data when available to substantiate the acquisition role. Label missing data as unknown. Historical mappings provide candidates and context. They do not set the shortlist size or confer approval.
- Check previous approvals and obvious gaps in the page hierarchy. Open the homepage, relevant hub, or individual URL when the saved evidence leaves a material question about page purpose, navigation, an alias, or the intended destination. If the evidence is still unclear, recommend `review`.
- Recommend `core` when the acquisition role and intended URL are clear, `not_core` for an alias, retired URL, or supporting page outside this priority tier, and `review` when the business role or intended destination is unresolved. Record current indexing, crawl, and technical evidence separately. For pages intended to acquire organic traffic, a crawl failure, noindex, or lack of ranking history is a priority to investigate when the business case is clear. A previously approved page remains approved until the user changes its decision.
- Compare exact normalized URLs against the approved baseline. Keep a previously established page role, including a Services hub with a distinct directory role, unless new evidence supports a change. For any recommendation that would change the baseline, record the exact URL, concrete evidence, and effect on the filtered list. Leave unsupported cases in review. Missing performance data, a changed filter outcome, or a different target count does not independently justify changing an approval.

## User review

Save the proposal with the [Core Pages command](../../tools/README.md#core-pages). Record the URL, page type, recommendation, and rationale with the source run ID and the relevant evidence. Use the actual referring page or sitemap URL in `found_from` when known. For a report-only candidate, use its own URL and identify the report evidence in the rationale.

Present one grouped list of decisions requiring approval: proposed additions, removals, or changes to the intended target URL. Put proposed core URLs outside the technical include list first, with the exact URL, reason, and effect on the handoff. Keep unchanged approvals and supporting evidence in the CSV. If there are no changes for approval, report that and proceed using the approved list.

Record the user's explicit decisions as `core`, `not_core`, or `defer`. Carry forward existing approvals unless the user changes them. Apply the decisions to the named proposal only after approval.

Each run has one `core_pages.csv` and `run_manifest.json` under `projects/<project>/data/core-pages/`. The command updates the parent `manifest.json` when it saves a proposal or records approval. Each run has one registry record. Read `latest_approved_run_id` to find the active decisions. A pending proposal leaves that pointer unchanged. Business context and configuration stay in their existing files.

The filter includes approved core pages at high priority, retains their technical disposition, and flags core URLs missing from discovery. Run it against the same saved Discoverability inventory for the final handoff.
