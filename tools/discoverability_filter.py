"""Filter a saved Discoverability inventory into keyword-ready and review outputs."""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from discoverability import (
    approved_core_pages, completed_inventory, normalize, project_path, refresh_run_manifest,
    write_csv, write_json,
)

DECISION_FIELDS = [
    "filter_decision", "filter_reason", "filter_evidence", "core_page", "priority",
    "discovery_status", "technical_decision", "technical_reason", "technical_evidence",
]
REQUIRED_FIELDS = {
    "url", "in_sf_spider", "in_sitemap", "in_gsc", "sf_status_code",
    "sf_content_type", "sf_indexability", "sf_indexability_status", "sf_canonical_url",
}
OUTPUTS = {
    "include": "clean_url_inventory.csv",
    "exclude": "excluded_urls.csv",
    "review": "review_urls.csv",
}
HTML_TYPES = {"text/html", "application/xhtml+xml"}
ASSET_TYPES = {
    "application/javascript", "application/json", "application/pdf", "application/xml",
    "text/css", "text/javascript", "text/xml",
}


def classify(row, excluded_prefixes, spider_conflicts):
    url = row["url"]
    path = urlsplit(url).path
    for prefix in excluded_prefixes:
        if path == prefix.removesuffix("/") or path.startswith(prefix):
            return "exclude", "approved_path_exclusion", prefix

    if url in spider_conflicts:
        return "review", "conflicting_spider_observations", "Multiple distinct Spider observations."
    if row["in_sf_spider"] != "true":
        sources = ", ".join(source for field, source in (
            ("in_sitemap", "sitemap"), ("in_gsc", "GSC"),
        ) if row[field] == "true")
        return "review", "no_spider_observation", sources

    status = row["sf_status_code"].strip()
    content_type = row["sf_content_type"].partition(";")[0].strip().lower()
    indexability = row["sf_indexability"].strip().casefold()
    detail = row["sf_indexability_status"].strip()
    canonical = row["sf_canonical_url"].strip()
    evidence = f"HTTP {status or 'unknown'}; {content_type or 'unknown type'}"
    if status in {"301", "302", "303", "307", "308"}:
        return "exclude", "http_redirect", evidence
    if status in {"404", "410"}:
        return "exclude", "http_not_found", evidence
    if status != "200":
        return "review", "http_status_unverified", f"{evidence}; {detail}".rstrip("; ")
    if content_type in ASSET_TYPES or content_type.startswith(("image/", "audio/", "video/", "font/")):
        return "exclude", "non_html_resource", evidence
    if content_type not in HTML_TYPES:
        return "review", "content_type_unverified", evidence
    if "noindex" in detail.casefold():
        return "exclude", "noindex", detail
    if canonical:
        try:
            canonical = normalize(canonical)
        except ValueError:
            return "review", "invalid_canonical", canonical
        if canonical != url:
            return "exclude", "alternate_canonical", canonical
    if indexability != "indexable" or detail:
        return "review", "indexability_unverified", detail or indexability or "Indexability is blank."
    return "include", "eligible_html", f"{evidence}; indexable"


def filter_run(project, run_id, approved_prefixes, core_run_id=None):
    inventory, manifest = completed_inventory(project, run_id)
    selected_id = manifest["run_id"]
    raw = inventory.read_bytes()
    conflicts = json.loads(inventory.with_name("conflicts.json").read_text(encoding="utf-8"))
    spider_conflicts = {item["url"] for item in conflicts if len(item["spider_observations"]) > 1}
    reader = csv.DictReader(raw.decode("utf-8-sig").splitlines(keepends=True))
    fields = reader.fieldnames or []
    if not REQUIRED_FIELDS.issubset(fields) or set(DECISION_FIELDS) & set(fields):
        raise ValueError("Inventory schema is missing required fields or already contains filter decisions.")

    core_run_id, core_pages = approved_core_pages(project, core_run_id)
    decisions = []
    seen = set()
    for row in reader:
        url = row["url"]
        if None in row or None in row.values() or url in seen or normalize(url) != url:
            raise ValueError(f"Invalid or repeated URL at CSV line {reader.line_num}: {url}")
        seen.add(url)
        decision, reason, evidence = classify(row, approved_prefixes, spider_conflicts)
        core = url in core_pages
        decisions.append(dict(
            row, filter_decision="include" if core else decision,
            filter_reason="approved_core_page" if core else reason,
            filter_evidence=core_pages[url].get("reason", "") if core else evidence,
            core_page="true" if core else "false", priority="high" if core else "",
            discovery_status="observed", technical_decision=decision, technical_reason=reason,
            technical_evidence=evidence,
        ))
    if not decisions:
        raise ValueError("The Discoverability inventory is empty. Run Website Discoverability first.")
    if len(decisions) != manifest["url_rows"]:
        raise ValueError("Inventory row count differs from the source manifest.")
    missing_core = sorted(core_pages.keys() - seen)
    for url in missing_core:
        decisions.append(dict(
            dict.fromkeys(fields, ""), url=url, filter_decision="include",
            filter_reason="approved_core_page_missing_from_discovery",
            filter_evidence=core_pages[url].get("reason", ""), core_page="true", priority="high",
            discovery_status="missing", technical_decision="review",
            technical_reason="missing_from_discovery", technical_evidence="No inventory observation.",
        ))

    counts = Counter(row["filter_decision"] for row in decisions)
    reasons = {
        decision: dict(sorted(Counter(row["filter_reason"] for row in decisions
                                      if row["filter_decision"] == decision).items()))
        for decision in OUTPUTS
    }
    now = datetime.now(timezone.utc)
    root = project / "data" / "discoverability-filter"
    root.mkdir(parents=True, exist_ok=True)
    destination = root / f"{selected_id:02}_discoverability_filter_{now:%Y%m%dT%H%M%S%fZ}"
    output_manifest = {
        "schema_version": 1, "run_id": destination.name, "status": "COMPLETED",
        "created_at": now.isoformat(), "project": project.name,
        "source_run_id": selected_id, "source_inventory": inventory.relative_to(project).as_posix(),
        "source_inventory_sha256": hashlib.sha256(raw).hexdigest(),
        "approved_excluded_path_prefixes": approved_prefixes, "source_rows": len(seen),
        "core_pages_run_id": core_run_id,
        "approved_core_pages": sorted(core_pages), "missing_core_pages": missing_core,
        "counts": {decision: counts[decision] for decision in OUTPUTS}, "reasons": reasons,
        "outputs": OUTPUTS,
    }
    with TemporaryDirectory(prefix=".filter-", dir=root) as staging:
        stage = Path(staging) / "run"
        stage.mkdir()
        for decision, filename in OUTPUTS.items():
            write_csv(stage / filename, [*fields, *DECISION_FIELDS], (
                row for row in decisions if row["filter_decision"] == decision
            ))
        write_json(stage / "run_manifest.json", output_manifest)
        lock = root / ".publish.lock"
        lock.mkdir()
        try:
            stage.rename(destination)
            refresh_run_manifest(project, "discoverability-filter")
        finally:
            lock.rmdir()
    return destination, output_manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--run-id", type=int, help="Default: the project's latest completed run.")
    parser.add_argument("--core-run-id", help="For replay tests, pin an approved Core Pages run.")
    parser.add_argument("--exclude-path-prefix", action="append", default=[],
                        help="Approved project rule, e.g. /tag/. Repeat for multiple prefixes.")
    args = parser.parse_args()
    if any(not re.fullmatch(r"/[^/?#\s][^?#\s]*/|/[^/?#\s]/", p) for p in args.exclude_path_prefix):
        parser.error("Path exclusions must use a non-root path prefix with a trailing slash.")
    try:
        destination, manifest = filter_run(project_path(args.project), args.run_id,
                                           sorted(set(args.exclude_path_prefix)), args.core_run_id)
    except (OSError, ValueError, csv.Error, KeyError) as error:
        parser.exit(2, f"Discoverability filter: {error}\n")
    print(destination)
    print(json.dumps({"counts": manifest["counts"], "reasons": manifest["reasons"]}, indent=2))


if __name__ == "__main__":
    main()
