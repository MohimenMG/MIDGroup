# /// script
# requires-python = ">=3.10"
# dependencies = ["PyYAML==6.0.2"]
# ///

"""Build a briefing from one business's pinned Screaming Frog and sitemap exports."""

import argparse
import csv
import io
from collections import Counter, defaultdict
from pathlib import Path

import yaml


BUCKETS = ("spider_only", "sitemap_only", "both")
PRIORITY = {"high": 0, "medium": 1}


def read_csv(path, required):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        missing = set(required) - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"{path.name}: missing columns {', '.join(sorted(missing))}")
        rows = list(reader)
    for number, row in enumerate(rows, start=2):
        if None in row or any(value is None for value in row.values()):
            raise ValueError(f"{path.name}: malformed CSV row {number}")
    return rows


def by_url(rows, key):
    indexed = {}
    for row in rows:
        url = row[key].strip()
        if not url or url in indexed:
            raise ValueError(f"{key}: blank or duplicate URL: {url!r}")
        indexed[url] = row
    return indexed


def resolve_input(data, relative):
    path = (data / relative).resolve()
    if not path.is_relative_to(data):
        raise ValueError(f"Manifest input escapes the business data directory: {relative}")
    if not path.is_file():
        raise ValueError(f"Manifest input is missing: {relative}")
    return path


def save_csv(path, fields, rows):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    save_text(path, buffer.getvalue())


def save_text(path, content):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(content, encoding="utf-8", newline="\n")
    temporary.replace(path)


def markdown_table(columns, rows):
    def cell(value):
        return str(value).replace("|", r"\|").replace("\n", " ")

    return [
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join("---" for _ in columns) + " |",
        *("| " + " | ".join(map(cell, row)) + " |" for row in rows),
    ]


def crawl_value(row, field):
    return row.get(field, "")


def coverage_rows(spider, sitemap, listed):
    fields = {
        "status": "Status Code",
        "indexability": "Indexability",
        "indexability_status": "Indexability Status",
        "canonical": "Canonical Link Element 1",
        "redirect": "Redirect URL",
    }
    for url in sorted(spider.keys() | sitemap.keys()):
        page = spider.get(url, {})
        check = listed.get(url, {})
        if url in spider:
            bucket = "both" if url in sitemap else "spider_only"
        else:
            bucket = "sitemap_only"
        row = {
            "url": url,
            "coverage": bucket,
            "spider_content_type": crawl_value(page, "Content Type"),
            "sitemap_source": sitemap.get(url, {}).get("parent_sitemap_url", ""),
            "sitemap_last_modified": sitemap.get(url, {}).get("last_modified", ""),
        }
        for prefix, record in (("spider", page), ("list", check)):
            for name, field in fields.items():
                row[f"{prefix}_{name}"] = crawl_value(record, field)
        yield row


def structure_rows(spider):
    for url, page in sorted(spider.items()):
        if not page["Content Type"].lower().startswith("text/html"):
            continue
        if page["Status Code"].strip() != "200":
            continue
        yield {
            "url": url,
            "crawl_depth": page["Crawl Depth"].strip(),
            "unique_inlinks": page["Unique Inlinks"].strip(),
            "indexability": page["Indexability"],
        }


def issue_details(data, modes, known_urls):
    findings = {}
    for source, mode in modes.items():
        relative = mode.get("issue_details_csv")
        if not relative:
            continue
        for row in read_csv(resolve_input(data, relative), ("URL", "Issue Name", "Issue Priority")):
            url = row["URL"].strip()
            issue = row["Issue Name"].strip()
            priority = row["Issue Priority"].strip().lower()
            if not url or not issue or priority not in {"high", "medium", "low"}:
                raise ValueError(f"Invalid URL-level issue in {source}: {issue!r}")
            if url not in known_urls[source]:
                raise ValueError(f"{source} issue URL is absent from its crawl export: {url}")
            finding = findings.setdefault((url, issue), {"spider": "", "list": ""})
            if finding[source] and finding[source] != priority:
                raise ValueError(f"Conflicting {source} priorities for {issue}: {url}")
            finding[source] = priority
    for (url, issue), sources in sorted(findings.items()):
        priority = min((p for p in sources.values() if p), key=lambda p: PRIORITY.get(p, 2))
        yield {
            "url": url,
            "issue_name": issue,
            "priority": priority,
            "spider_priority": sources["spider"],
            "list_priority": sources["list"],
        }


def issue_summary(data, modes, findings):
    if all(mode.get("issue_details_csv") for mode in modes.values()):
        groups = defaultdict(list)
        for row in findings:
            if row["priority"] in PRIORITY:
                groups[row["issue_name"]].append(row)
        summary = []
        for issue, rows in groups.items():
            priority = min((row["priority"] for row in rows), key=PRIORITY.get)
            summary.append((
                priority, issue, len(rows),
                sum(bool(row["spider_priority"]) for row in rows),
                sum(bool(row["list_priority"]) for row in rows),
                rows[0]["url"],
            ))
        summary.sort(key=lambda row: (PRIORITY[row[0]], -row[2], row[1]))
        return markdown_table(
            ("Priority", "Issue", "Unique URLs", "Spider", "List", "Example URL"), summary
        ) if summary else ["No high- or medium-priority findings in the URL-level exports."]

    missing = [name for name, mode in modes.items() if not mode.get("issue_details_csv")]
    lines = [
        f"Combined URL-level ranking unavailable. Missing issue detail exports for {', '.join(missing)}.",
        "Counts below come from each available Issues overview. Overlap across crawls is unknown.",
    ]
    for source, mode in modes.items():
        relative = mode.get("issues_overview_csv")
        if not relative:
            continue
        overview = read_csv(resolve_input(data, relative), ("Issue Name", "Issue Priority", "URLs"))
        summary = []
        for row in overview:
            priority = row["Issue Priority"].strip().lower()
            if priority in PRIORITY:
                count = int(row["URLs"].replace(",", ""))
                summary.append((priority, row["Issue Name"], count))
        summary.sort(key=lambda row: (PRIORITY[row[0]], -row[2], row[1]))
        lines.extend(("", f"### {source.title()} Mode", ""))
        lines.extend(markdown_table(("Priority", "Issue", "Affected URLs"), summary))
    return lines


def build(project, run_id):
    if Path(run_id).name != run_id or run_id in {"", ".", ".."}:
        raise ValueError("Run ID must be a single directory name")
    data = (project / "data").resolve()
    run = data / "runs" / run_id
    manifest = yaml.safe_load(resolve_input(data, f"runs/{run_id}/manifest.yaml").read_text(
        encoding="utf-8-sig"
    ))
    if manifest["run_id"] != run_id or manifest["path_base"] != "business_data_directory":
        raise ValueError("Run ID or path base does not match the manifest")
    spider_mode = manifest["screaming_frog"]["spidercrawl"]
    list_mode = manifest["screaming_frog"]["listcrawl"]
    modes = {"spider": spider_mode, "list": list_mode}
    site = manifest["sitemap"]
    spider = by_url(read_csv(resolve_input(data, spider_mode["internal_csv"]), (
        "Address", "Content Type", "Status Code", "Indexability", "Crawl Depth", "Unique Inlinks",
    )), "Address")
    sitemap = by_url(read_csv(resolve_input(data, site["inventory_csv"]), ("url",)), "url")

    listed = {}
    if list_mode.get("results_csv"):
        listed = by_url(read_csv(resolve_input(data, list_mode["results_csv"]), (
            "Original Url", "Status Code", "Indexability",
        )), "Original Url")
    extra = listed.keys() - sitemap.keys()
    if extra:
        raise ValueError(f"List Mode contains {len(extra)} original URLs absent from the sitemap")

    coverage = list(coverage_rows(spider, sitemap, listed))
    structure = list(structure_rows(spider))
    findings = list(issue_details(data, modes, {
        "spider": spider.keys(),
        "list": listed.keys() | {row.get("Address", "") for row in listed.values()},
    }))
    counts = Counter(row["coverage"] for row in coverage)
    html_counts = Counter(
        row["coverage"] for row in coverage
        if row["coverage"] != "spider_only" or row["spider_content_type"].lower().startswith("text/html")
    )
    depth = Counter(row["crawl_depth"] for row in structure)
    capped = {True: "Reached", False: "Not reached"}.get(spider_mode.get("crawl_cap_reached"), "Unknown")
    lines = [
        f"# Technical & On-Page SEO Audit — {manifest['business']}", "",
        f"- Run ID: `{run_id}`",
        f"- Homepage: {manifest['seed_url']}",
        f"- Spider crawl limit: {capped}",
        f"- Sitemap URLs checked in List Mode: {len(listed)} of {len(sitemap)}",
        "", "## URL coverage", "",
        "Exact URL matches. The HTML view includes all sitemap URLs and Spider-only URLs with an HTML response.",
        "",
        *markdown_table(("Coverage", "All internal URLs", "HTML view"), (
            (bucket.replace("_", " ").title(), counts[bucket], html_counts[bucket]) for bucket in BUCKETS
        )),
        "", "Details: [URL coverage](url-coverage.csv).",
        "", "## High- and medium-priority issues", "",
        *issue_summary(data, modes, findings),
        "", "## Crawl structure", "",
        "Scope: Spider Mode URLs returning HTTP 200 with HTML content.",
        "",
        *markdown_table(("Crawl depth", "URLs"), (
            (level or "Unknown", depth[level])
            for level in sorted(depth, key=lambda value: (not value.isdigit(), int(value) if value.isdigit() else value))
        )),
        "", "Details: [Crawl structure](crawl-structure.csv).",
    ]
    indexable = [row for row in structure if row["indexability"] == "Indexable"]
    for title, column, reverse in (
        ("Deepest indexable pages", "crawl_depth", True),
        ("Indexable pages with the fewest unique inlinks", "unique_inlinks", False),
    ):
        rows = [row for row in indexable if row[column].isdigit()]
        rows.sort(key=lambda row: ((-1 if reverse else 1) * int(row[column]), row["url"]))
        if rows:
            lines.extend(("", f"### {title}", ""))
            lines.extend(markdown_table(("URL", "Depth", "Unique inlinks"), (
                (row["url"], row["crawl_depth"], row["unique_inlinks"]) for row in rows[:5]
            )))
    analysis = run / "analysis"
    screenshot = spider_mode.get("crawl_tree_screenshot")
    if screenshot:
        import os

        relative = Path(os.path.relpath(resolve_input(data, screenshot), analysis)).as_posix()
        lines.extend(("", f"Visual reference: [Crawl tree screenshot](<{relative}>)."))
    if any(mode.get("issue_details_csv") for mode in modes.values()):
        lines.extend(("", "Details: [URL-level issues](url-issues.csv)."))

    if not coverage:
        raise ValueError("Spider and sitemap inventories are both empty")
    analysis.mkdir(parents=True, exist_ok=True)
    save_csv(analysis / "url-coverage.csv", list(coverage[0]), coverage)
    save_csv(analysis / "crawl-structure.csv", ("url", "crawl_depth", "unique_inlinks", "indexability"), structure)
    if any(mode.get("issue_details_csv") for mode in modes.values()):
        save_csv(analysis / "url-issues.csv", (
            "url", "issue_name", "priority", "spider_priority", "list_priority",
        ), findings)
    else:
        (analysis / "url-issues.csv").unlink(missing_ok=True)
    output = analysis / "technical-on-page-seo-audit.md"
    save_text(output, "\n".join(lines) + "\n")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True, help="Business project directory")
    parser.add_argument("--run-id", required=True, help="Run directory name under data/runs")
    args = parser.parse_args()
    try:
        print(build(args.project, args.run_id))
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as error:
        parser.exit(1, f"Audit failed: {error}\n")


if __name__ == "__main__":
    main()
