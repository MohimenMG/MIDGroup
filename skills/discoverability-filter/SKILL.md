---
name: discoverability-filter
description: Turn a completed Discoverability inventory into a candidate page set for Keyword Research, with a reason and evidence for every decision.
---

# Discoverability Filter

Resolve the project and read its `context.md` and `business.yaml`. By default, read the latest completed inventory from `data/discoverability/manifest.json` and the latest approved core list from `data/core-pages/manifest.json`. If the consolidated inventory is missing or empty, ask the user to run Website Discoverability first. If there is no approved core list or it contains no approved pages, apply normal filtering without core overrides. Use saved evidence for this filter. Capture any approved project-specific excluded paths in the output manifest. For MID Construction, the approved cleanup action retires WordPress `/tag/` archives.

Run [the shared filter command](../../tools/README.md#discoverability-filter). It applies rules in this order.

An approved [Core Pages](../core-pages/SKILL.md) decision overrides the filter outcome. Include the URL at high priority and preserve the ordinary technical decision, reason, and evidence. Include an approved URL even if absent from the source inventory, marking discovery as missing and leaving observed fields blank. The manifest records which approved Core Pages run was used.

1. Exclude approved path prefixes.
2. Review URLs with conflicting or missing Screaming Frog observations.
3. Exclude explicit redirects and HTTP 404 or 410 responses. Review other responses outside HTTP 200, including blocked or failed requests.
4. Exclude confirmed non-HTML resources and review unknown content types.
5. For HTTP 200 HTML pages, exclude reported noindex or an alternate canonical. Review invalid canonical values and inconclusive indexability evidence.
6. Include confirmed indexable HTTP 200 HTML pages. Inclusion means eligible for keyword review.

GSC and sitemap membership establish discovery. Current page eligibility is based on observed technical evidence and approved project rules. A GSC-only URL without an applicable approved exclusion goes to review.

Publish a dedicated run under `data/discoverability-filter/` with the included, excluded, and review CSVs plus a manifest pinning the source inventory, checksum, rule overrides, and counts. The command adds one record to the parent `manifest.json` and updates `latest_completed_run_id`. Review the reason totals and use `clean_url_inventory.csv` for downstream keyword enrichment. Keep the original Discoverability inventory intact.
