---
name: environment-check
description: Identify and verify the tools available for MIDGroup SEO tasks, including crawls, Google reporting, Semrush, and business-profile checks.
---

# MIDGroup tool access

This skill records tool access. Use [Agent Edit](../agent-edit/SKILL.md) for changing or formally verifying agent workflows after the user enables edit mode.

For the requested business and task, use the route below and verify access through a small read or the normal app entry point. Record when a result was verified and which business, account, or property it applies to. A past success is evidence for that route, and access may vary by session or business.

| Tool | How to use it | Last known access |
| --- | --- | --- |
| Screaming Frog SEO Spider | Prefer the installed Windows CLI for headless Spider Mode (`--crawl`) and List Mode (`--crawl-list`). Use the desktop app when the CLI is unavailable. Record completion, cap, interruption, or failure using the crawl log or desktop status and verify the Internal All export. | On 2026-12-14, the v25.2 Windows CLI ran outside the sandbox without a licence. List Mode exported three live MID URLs with HTTP 200. Spider Mode discovered two links from a local seed and exported all three pages after normal completion. The unlicensed installation has a 500-URL cap. A full live MID Spider crawl was verified in the desktop app. |
| Google Sheets | The [Portfolio SEO Operations Tracker](https://docs.google.com/spreadsheets/d/1DXI2vtT_rBglQhvjbh2zdrOjoVZx-z51Mn6bdSp7AB4/edit?gid=664054520#gid=664054520) is MIDGroup's operational database and working interface. Use the Google Drive/Sheets connector. Use `01_Website Registry & NAP` for business records and `02_SEO Action Tracker` for submissions and direct report links. See the [MIDGroup skill map](../../SKILL.md) for report and template locations. Confirm the relevant business row before any requested update. | Connector read access to the Portfolio SEO Operations Tracker was verified. Direct API access and connector write access are unverified. |
| Google Analytics 4 | Use the Analytics Data API for reports after verifying the credential and the selected property's ID and access. | API enabled in Google Cloud per the existing setup. Property access and credentials in this repo are unverified. |
| Google Search Console | Use [GSC Page Indexing](../gsc-page-indexing/SKILL.md) for Discoverability and [GSC Performance](../gsc-performance/SKILL.md) for Keyword Research. | On 2026-12-14, MID URL-prefix property `https://midconstruction.com/` returned HTTP 200 and five rows each for the page and exact-homepage query probes. |
| Semrush | Use the [Semrush Browser playbook](../semrush-browser/SKILL.md) on the signed-in account. Confirm the selected project, report, market, device, and date range before exporting. | MID organic rankings, position tracking, and keyword gap were verified in the browser. MIDGroup uses browser access for Semrush. It has no Semrush API access. |
| Google Business Profile and websites | Use browser control on the listing or website linked in `business.yaml` to inspect public profile information and confirm crawl findings. | The business descriptions were checked in Google Search for all five portfolio businesses. Profile editing access is unverified. |

Use `secrets/` or ignored local `.env` files for configured credentials. Keep secret values out of notes, exports, and logs. Verify property access with a read-only request before relying on a Google API export.

On this Windows host, the verified CLI is `C:\Program Files (x86)\Screaming Frog SEO Spider\ScreamingFrogSEOSpiderCli.exe`. If sandboxed launch fails, request permission to run that executable outside the sandbox. MID Construction's verified GSC property for Page Indexing is the URL prefix `https://midconstruction.com/`.

For Discoverability, collect source evidence for the selected project and use the shared command to snapshot it under its run in projects/<project>/data/discoverability/. Keep previous runs and exports in data/archive/.
