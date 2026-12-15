# Playbook

Reuse a suitable saved snapshot or collect the approved URL's page content. Record requested URL, snapshot time, status and source. Keep the original HTML and identify the main region. Pass the saved file and optional main_id or main_attribute into the [keyword research command](../../tools/README.md#review-bundle) for deterministic text and heading extraction.

Review the main content, summarize services, locations and intent, and propose 3–10 evidence-backed terms per successfully reviewed page. Preserve failed fetch evidence and leave unsupported content judgments blank.

Independent check: compare extracted text and headings to the saved HTML; confirm failed fetches do not produce content terms. Live main-region extraction passed on MID using main_id `main-content` and Canyon using main_attribute `{"name":"data-elementor-type","value":"wp-page"}`. Choose the region from each saved page and require a unique match.
