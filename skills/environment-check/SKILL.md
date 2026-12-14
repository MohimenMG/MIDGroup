---
name: environment-check
description: Identify and verify the tools available for MIDGroup SEO tasks, including crawls, Google reporting, Semrush, and business-profile checks.
---

# MIDGroup tool access

For the requested business and task, use the route below and verify access through a small read or the normal app entry point. Record when a result was verified and which business, account, or property it applies to. A past success is evidence for that route, and access may vary by session or business.

| Tool | How to use it | Last known access |
| --- | --- | --- |
| Screaming Frog SEO Spider | Use the Windows desktop app through Computer Use for Spider Mode and the Internal All export. Check the termination state before exporting and record completion, cap, interruption, or failure. | MID Spider and List crawls ran in v25.2 Free. The 500-URL cap applies. CLI executable exists at `C:/Program Files (x86)/Screaming Frog SEO Spider/ScreamingFrogSEOSpiderCli.exe`. CLI execution is unverified and command-line automation, MCP, and built-in GA4/GSC integrations require a licence. |
| Google Sheets | The [Portfolio SEO Operations Tracker](https://docs.google.com/spreadsheets/d/1DXI2vtT_rBglQhvjbh2zdrOjoVZx-z51Mn6bdSp7AB4/edit?gid=664054520#gid=664054520) is MIDGroup's operational database and working interface. Use the Google Drive/Sheets connector. Use `01_Website Registry & NAP` for business records and `02_SEO Action Tracker` for submissions and direct report links. See the [MIDGroup skill map](../../SKILL.md) for report and template locations. Confirm the relevant business row before any requested update. | Connector read access to the Portfolio SEO Operations Tracker was verified. Direct API access and connector write access are unverified. |
| Google Analytics 4 | Use the Analytics Data API for reports after verifying the credential and the selected property's ID and access. | API enabled in Google Cloud per the existing setup. Property access and credentials in this repo are unverified. |
| Google Search Console | For Discoverability, verify browser access to the Page Indexing report and export the indexed and unindexed examples. Request CSV exports when browser access is unavailable. For API workflows, verify the credential and exact Domain or URL-prefix property. | API enabled in Google Cloud per the existing setup. Property access and credentials in this repo are unverified. |
| Semrush | Use browser control on the signed-in Semrush project. Confirm the selected project, report, market, device, and date range before exporting. | MID organic rankings, position tracking, and keyword gap were verified in the browser. MIDGroup uses browser access for Semrush. It has no Semrush API access. |
| Google Business Profile and websites | Use browser control on the listing or website linked in `business.yaml` to inspect public profile information and confirm crawl findings. | The business descriptions were checked in Google Search for all five portfolio businesses. Profile editing access is unverified. |

Use `secrets/` or ignored local `.env` files for configured credentials. Keep secret values out of notes, exports, and logs. Verify property access with a read-only request before relying on a Google API export.

For Discoverability, collect source evidence for the selected project and use the shared command to snapshot it under its run in projects/<project>/data/discoverability/. Keep previous runs and exports in data/archive/.
