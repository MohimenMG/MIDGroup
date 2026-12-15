# Semrush routes

Check the latest entry for the route before replaying it. `page_observed` means the tool and its entry controls were reached. `verified` requires a successful fresh-tab or reload replay with the output listed for the route. Update the route when navigation, labels, or verification steps change. Keep the last successful revision in the route history.

## Keyword Magic

**Entry URL** [Keyword Magic Tool](https://www.semrush.com/analytics/keywordmagic/)

**Verified Windows replay**

1. In the signed-in Chrome window, open a fresh tab with `Ctrl+T`, paste the entry URL, and press Return. Allow five seconds for the form to load.
2. Take one loaded window screenshot for native coordinate mapping. Select the window region and click inside the upper **Enter keyword** field, paste the seed, and click **Search** in a single tool call. Verify or set the requested market in the same form. The two tested layouts at 90% Chrome zoom placed the controls at these window-relative coordinates. Use the visible controls if the layout differs.

   | Window capture | Keyword input | Search button |
   |---|---|---|
   | 1497 × 892 | (808, 478) | (1068, 527) |
   | 1350 × 892 | (785, 478) | (985, 527) |

3. Allow five seconds after submission. Read one compact accessibility extract containing the report seed and market, total keyword count, and requested keyword rows. A click alone does not verify a result. Repeat per seed. For collection, click **Export keywords** in the loaded results and choose **CSV** from the resulting dialog. Verify Chrome reports the download complete. Native Windows coordinate input can open the dialog; the accessible CSV button can then be selected by its current element index. Verify the filename contains the expected seed, match mode, and market. Validate Keyword, Intent, Volume and Keyword Difficulty (older files use KD %). Save the original before importing.

When the form or results differ, inspect the loaded state before repeating input. If a search already landed on the requested seed and market, read the results directly. The Playwright and browser-tab action routes previously timed out before dispatch. Use the verified native Windows route for Keyword Magic.
## Keyword Overview and SERP

**Entry URL** [Keyword Overview](https://www.semrush.com/analytics/keywordoverview/)

**Verified Windows capture**

1. Open the signed-in Keyword Overview report for the target and market. Wait for the heading, then scroll to **SERP Analysis**. The table can load lazily; Ctrl+End revealed it during both tests.
2. Use **URL** view and verify the **Position on SERP** and **URL** headers. In that section choose **Export** and **CSV**. Keep the original export and record the query and market. In the normalized import, include only rows whose Type is Organic. Preserve each observed position, including repeated URLs at distinct positions. Leave competitor classification for review; the importer uses other for unclassified domains.
3. The separate **View SERP** snapshot can illustrate SERP features and order. Its rendered links may point to placeholders. Use the structured CSV for exact ranking URLs and positions.
## Route history

| Date | Route | Status | Evidence |
|---|---|---|---|
| 2026-12-14 | Keyword Magic | `page_observed` | Signed-in MID browser showed the keyword field, Search, and US market. Browser control interrupted the report submission and reconnect. A saved MID Keyword Magic CSV passed the local import test. Fresh submission and export replay are pending. |
| 2026-12-14 | Keyword Magic | `page_observed` | A dedicated Chrome tab returned both matching textboxes in Playwright, one active, and the US controls. The scoped submit call timed out before a result or export could be verified. |
| 2026-12-14 | Keyword Magic | `page_observed` | Playwright filled the active keyword input. Browser control timed out before dispatching Enter, so result rows remain unverified. |
| 2026-12-15 | Keyword Magic | `verified` | Native Windows paste and Search returned the US report for adu builder on two runs, including a fresh tab. Both showed 3,449 keywords, 66,830 total volume and 13% average KD. |
| 2026-12-14 | Keyword Overview | `needs_calibration` | The signed-in Semrush sidebar exposed the entry link. Current SERP view and ranking URL capture are pending. |
| 2026-12-15 | Keyword Magic CSV | `verified` | Native Windows export passed for US adu builder and adu builder near me. Original broad-match CSVs contained 3,449 and 32 keywords. |
| 2026-12-15 | Keyword Overview SERP CSV | `verified` | Structured URL-view exports for both US queries contained exact URLs and 79 and 99 Organic rows respectively. |

## Local attempt log

Use `projects/<project>/data/keyword-research/collection/semrush/attempts.jsonl`. Append one UTF-8 JSON object per attempt. Record only the relevant details so the next run can reuse the route without reading a full transcript.

- `timestamp` in UTC, `route`, `entry_url`, `result_url` if observed, `seed`, `market`, and optional `device`.
- `mode` of `calibration`, `replay` or `recovery`, and `outcome` of `verified`, `empty`, `blocked` or `failed`.
- `verified` as an object for checks such as `seed`, `market`, `results`, `export_headers`, and `ranking_urls`, with values true, false or null for unknown. Record the error in `note` and preserve an `evidence` array of paths relative to the collection folder.
- Save sanitized report URLs. Omit session tokens, account details and authentication parameters. Keep review and raw evidence paths local to the business data directory.

## Timed maximized replay

At the observed maximized capture (2560 × 1392, Chrome zoom 90%), Keyword Magic Export was at window-relative (1703, 518). Take one fresh window capture to anchor the native click. Export menu and read took 2.2 seconds; CSV activation through observed completion took 5.3 seconds. Keyword Overview used Ctrl+End and named native controls without screenshots: table read 0.9 seconds, Export menu 0.9 seconds, CSV activation and immediate check 1.0 second. Verify the completed download separately. The timings are action timings, not full page-load benchmarks. Use 2 and 5 seconds as fallback waits and prefer observed readiness.

### Locked export routes

Keyword Magic uses the verified native window capture and Export coordinate, followed by the named CSV control. In a fresh maximized report, the named Export keywords control was visible in accessibility state, but native activation failed with unavailable input geometry before dispatch. Keep the one screenshot for this control in the current route. Keyword Overview SERP Analysis continues to use Ctrl+End and named native controls without screenshots. Verify both downloads and parse the original CSVs locally.

In explicit Agent Edit mode, look for a cheaper repeatable path when a new interface becomes available or a replay exposes avoidable work. Measure it on two distinct seeds, validate both original downloads, and update the route only when the replacement preserves the expected evidence. Routine batches use the current verified sequence.
