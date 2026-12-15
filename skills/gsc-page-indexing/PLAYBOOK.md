# Playbook

1. Open the matching Search Console property and the Page Indexing report in the signed-in browser.
2. Export indexed examples and each available unindexed category. Save each original CSV with its category.
3. Check that the files contain a recognizable URL column and record unavailable categories. Record completion or partial collection separately from the report's total counts. Examples are sampled; keep missing observations unknown where collection was incomplete.

Independent check: verify the property, category coverage, file headers, and counts. MID's browser route was previously verified. The raw consolidation owns normalization and joining.

### Verified Playwright route

On the Page Indexing summary, choose **View data about indexed pages** or the named issue row. Wait for the exact detail heading, then open **Export**. Wait until **Download CSV** is visible, register the download event, and activate the menu item. Keyboard Enter worked when a click left the menu open without a download. Verify the ZIP contains Table.csv with a URL column and check Metadata.csv for report scope and issue. Recheck current tab state before retrying a download.

On 2026-12-15 the MID indexed and Page with redirect reports each downloaded through Playwright without screen coordinates. Both Table.csv files contained 1,000 illustrative rows. UI labels and access remain external dependencies.

A second Playwright run reproduced both Table.csv files byte for byte. Direct navigation to the already verified Indexed pages detail through download took about 4 seconds. The redirect download took about 5 seconds from the loaded detail once the menu opened. The first redirect attempt landed on the correct report but the menu did not open during the navigation transition. Check that Export is expanded before arming the download. If the menu stays closed, recheck the detail state and open it once before activating Download CSV.
