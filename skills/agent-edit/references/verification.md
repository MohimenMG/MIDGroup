# Verification playbook

## Access and fallback

Start from the confirmed, lowest-cost interface that returns the required evidence. Reuse saved evidence for offline checks. For live collection, favor the documented CLI, API, or connector where supported by the account and task. Choose among these based on required fields, report parity, request cost, and reliability. Fall back to Playwright or browser controls, then native window automation if browser control fails. Use a screenshot for native coordinates or ambiguous UI. A successful route is specific to its task, account or property, and output. Keep semantically distinct exports separate, such as GSC Page Indexing and Search Analytics.

## Two cases per unit

Before testing, record the expected behavior and choose two genuinely distinct cases. Vary the property, site, page, query, or evidence condition. Replaying the same seed checks repeatability and counts as one case. Verify live access where the route requires it and inspect the actual downloaded or emitted artifact. Prefer isolated test outputs so fixtures and simulated approvals never update production pointers.

| Unit | What to vary and verify |
|---|---|
| Screaming Frog | Two crawl scopes or sites. Verify original CSV, scope, and terminal state. Include capped or partial handling when relevant. |
| Sitemap Collection | Two distinct sitemap structures or sites. Verify original XML, recursive coverage, deduplication behavior where applicable, and reported failures. |
| GSC Page Indexing | Two properties or distinct indexing categories. Verify property, category, CSV, and sample limits. Confirm indexed and unindexed modes before approving both. |
| Discoverability Consolidation | Two sets of saved source exports with different coverage. Verify URL union, unique keys, evidence states, checksums, and manifest. |
| Core Pages | Two real decision sets with different situations, such as core acquisition pages and ambiguous aliases. Capture the user's decisions and reasons, then test the revised rubric on the second set. |
| Discoverability Filter | Two inventories or policy scenarios. Verify included, excluded and review outputs, plus the approved-core override where relevant. |
| GSC Performance | Two distinct examples for each mode being approved. Verify page totals and exact-page query rows, saved metadata, URL coverage, request counts, and pagination when exercised. |
| Keyword Business Value | Two real reviewed URL sets. Compare agent proposals with user reasoning, document borderline cases and overrides, and keep project context separate from reusable rules. |
| Keyword Research Queue | Two sets of core and optional URLs, including a default batch and a size override. Verify order, resume, and status. |
| Keyword Page Content | Two different page layouts or input outcomes. Verify the saved source and extracted content, and confirm how failed reads are recorded. |
| Semrush Browser | Two distinct seeds for Keyword Magic and two distinct target queries for SERP. Verify report, market, and original CSV or ranking evidence for every route being approved. |

For every case, record the date, unit and playbook revision, route, business and scope, inputs or run ID, expected and observed result, output location, and status. For APIs or browser routes, record request counts, relevant timing, and fallback used. Link durable evidence in the step's playbook or route history and retain detailed artifacts under the appropriate project data directory.

Use `verified` when both cases pass for the claimed scope, `partial` when some checks pass, and `blocked` when access or required evidence prevents further verification. A probe proves access only. A successful fixture proves the behavior it exercises. Record the user's review of decision rubrics and report any unverified modes separately.
