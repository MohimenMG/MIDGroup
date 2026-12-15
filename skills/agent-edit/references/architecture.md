# MIDGroup agent architecture

| Layer | Location | Responsibility |
|---|---|---|
| Operating rules | `AGENTS.md` | Mode gate and project scoping |
| Workflow router | Root `SKILL.md` | Select the workflow, sub-flow, or report path |
| Workflow skill | `skills/<workflow>/SKILL.md` | Order independently testable steps, approvals, and handoffs |
| Step sub-skill | `skills/<step>/SKILL.md` | Define one collection, decision, transform, or verification unit |
| Playbook | `skills/<step>/PLAYBOOK.md` or its linked `references/` | Commands or UI sequence, scope, completion checks, and fallback |
| Decision rubric | Step playbook or linked reference | Explain evidence, criteria, borderline cases, and how approvals are recorded |
| Shared tools and defaults | `tools/`, `config/<workflow>/` | Reusable deterministic operations and versioned scoring defaults |
| Environment Check | `skills/environment-check/SKILL.md` | Tool selection, credentials locations, available interfaces, known access |
| Project context | `projects/<project>/context.md`, `business.yaml` | Business facts and configuration |
| Project evidence | `projects/<project>/data/` | Original exports, manifests, reviewed decisions, and derived tables |

Development rules live in Agent Edit. Detailed tool procedures live in the relevant step playbooks. Environment Check stays the access reference for ordinary runs.

## Data flow and destinations

Paths below are relative to `projects/<project>/data/`. Use the actual collector destination and the workflow manifest for current paths. Keep originals separate from derived tables and use checksums where the workflow supports them.

| Workflow and steps | Input | Output and handoff |
|---|---|---|
| Website Discoverability → Screaming Frog, Sitemap Collection, GSC Page Indexing | Approved website scope and Search Console property | Original crawl CSV and termination status, sitemap XML plus collection status, indexed and categorized unindexed CSVs |
| Website Discoverability → Discoverability Consolidation | Saved original exports and source statuses | `discoverability/<run>/` with input snapshots, `url_inventory.csv`, excluded URLs, conflicts, and run manifest |
| Core Pages | Discoverability inventory and business evidence | `core-pages/<run>/core_pages.csv` and the approved-run pointer in the parent manifest |
| Discoverability Filter | Inventory and latest approved Core Pages | `discoverability-filter/<run>/clean_url_inventory.csv` plus excluded and review CSVs |
| Keyword Research → GSC Performance, Keyword Business Value, Keyword Research Queue | Filtered URLs, approved Core Pages, business context | Bulk page metrics joined by URL, reviewed business values, and a core-first queue |
| Keyword Research → GSC Performance, Keyword Page Content, Semrush Browser | Approved batch URLs and seeds | Exact-page query exports, content snapshots, and original Semrush keyword and SERP evidence. Stage captures under `keyword-research/collection/` as applicable. The run snapshots accepted evidence into its revision. |
| Keyword Research → existing scoring and mapping | Collected evidence and reviewed judgments | `keyword-research/<run>/revision_*/` with raw snapshots, queue, evidence tables, candidate scores, mapping CSV, and summary. The run manifest points to the current revision. Post-collection design remains subject to user review. |

Resolve runs using the parent `manifest.json` and the workflow's appropriate pointer. Production approvals and pointers stay separate from development cases. Use saved reports for read-only analysis. Preserve older audit material under `archive/` in project data.
