---
name: technical-on-page-seo-audit
description: Run a single-business technical and on-page SEO audit using Screaming Frog, the sitemap, and a deterministic briefing. Use for crawl inventory, issue triage, and developer handoff.
---

# Technical & On-Page SEO Audit

Use the selected business and its data directory. Review the public NAP and website against the operations tracker and Google Business Profile, and record discrepancies with sources. Confirm the homepage and sitemap before crawling.

1. Crawl the homepage in Spider Mode. Export Internal All, the Issues overview, and URL-level High and Medium issues. Capture the Crawl Tree Graph and export source inlinks when link fixes need source pages. Record the crawl cap status and save exports before switching modes.
2. Fetch the sitemap index and child sitemaps and export the raw URL inventory, with source sitemap and last modified date. Run the briefing command before List Mode if the manifest has no list results yet. Review coverage, then crawl the sitemap inventory in List Mode and export results in input order, the Issues overview, and URL-level issue details.
3. Pin the inputs in the run manifest and rerun the briefing. Start review from the generated Markdown. Filter the detailed CSVs or inspect representative URLs in Chrome when the evidence needs interpretation. Use the screenshot for visual orientation and the Spider crawl for depth and inlinks.
4. Run the [Search Console comparison](README.md#search-console-comparison) against the saved sitemap and Spider crawl. Use the aggregate to prioritize coverage gaps and inspect individual URLs as needed.
5. Agree on fixes with the SEO specialist. When requested, create a Technical SEO Fix Brief PDF using the PDF skill. Include affected URLs or templates, issue, fix, and verification. Use source and destination URLs for broken links. Group shared template fixes together.

See [the briefing command](README.md) for the manifest inputs and output paths. A sitemap-only URL is a discovery gap. Review the crawl scope and internal links before calling it orphaned.
