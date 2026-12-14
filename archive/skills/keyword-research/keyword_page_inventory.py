# /// script
# requires-python = ">=3.10"
# dependencies = ["PyYAML==6.0.2"]
# ///

"""Generate the keyword research page inventory from a pinned SEO audit."""

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

import yaml

# Reuse the technical audit's manifest and CSV handling.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "technical-on-page-seo-audit"))
from technical_on_page_seo_audit import by_url, read_csv, resolve_input, save_csv


OUTPUT = "keyword-research-page-inventory.csv"
RUN_ID = re.compile(r"\d{4}-\d{2}-\d{2}T\d{6}Z")
ARCHIVE_SITEMAPS = {
    "author-sitemap.xml", "category-sitemap.xml", "post_tag-sitemap.xml",
    "dipi_media_category-sitemap.xml", "et_tb_item_type-sitemap.xml",
}
CRAWL_FIELDS = ("Title 1", "H1-1", "Indexability", "Crawl Depth", "Unique Inlinks")
CROSS_REFERENCE_FIELDS = (
    "url", "scope", "sitemap_source", "coverage", "spider_status", "list_status",
    "spider_redirect", "list_redirect", "google_canonical", "spider_canonical",
    "list_canonical", "google_coverage", "performance_status", "clicks",
    "impressions", "avg_position",
)
PAGE_TYPES = (
    ("Home", r"^$"),
    ("Project", r"(^|/)(projects|multifamily-projects)(/|$)"),
    ("Service", r"(^|/)(services|multifamily-construction-services)(/|$)"
                r"|^/(residential-construction|multifamily-construction|affordable|fire-rebuild)$"),
    ("Location", r"^/(los-angeles|orange-county|san-diego|ventura-county)(/|$)"),
    ("Support", r"(^|/)(about|our-team|contact|contact-us|blog)(/|$)"),
)
TYPE_ORDER = ("Home", "Service", "Location", "Project", "Review", "Article", "Support")


def select_run(data, run_id):
    if run_id:
        if not RUN_ID.fullmatch(run_id):
            raise ValueError("--run-id must be a UTC audit ID such as 2026-12-08T185802Z")
        run_ids = [run_id]
    else:
        run_ids = [
            path.parent.name
            for path in (data / "runs").glob("*/manifest.yaml")
            if RUN_ID.fullmatch(path.parent.name)
        ]
    if not run_ids:
        raise ValueError(f"No timestamped audit manifests found under {data / 'runs'}")
    return resolve_input(data, f"runs/{max(run_ids)}/manifest.yaml")


def inventory_rows(cross_reference, spider, listed):
    for url, row in cross_reference.items():
        if row["scope"] != "Page or sitemap entry":
            continue
        parsed = urlsplit(url)
        path = parsed.path.rstrip("/")
        sitemap = row["sitemap_source"].rsplit("/", 1)[-1]
        if (re.search(r"^/wp-content/|^/(author|category|tag)/|/page/\d+$", path, re.I)
                or sitemap in ARCHIVE_SITEMAPS or parsed.query == "et_blog"):
            continue
        fallback_type = "Article" if sitemap == "post-sitemap.xml" else "Review"
        page_type = next(
            (label for label, pattern in PAGE_TYPES if re.search(pattern, path, re.I)),
            fallback_type,
        )
        crawled = spider.get(url, {})
        page = crawled or listed.get(url, {})
        canonical = row["google_canonical"] or row["spider_canonical"] or row["list_canonical"]
        yield {
            "url": url,
            "inferred_page_type": page_type,
            "title": page.get("Title 1", ""),
            "h1": page.get("H1-1", ""),
            "discovery": row["coverage"],
            "http_status": row["spider_status"] or row["list_status"],
            "crawl_indexability": page.get("Indexability", ""),
            "redirect_target": row["spider_redirect"] or row["list_redirect"],
            "alternate_canonical": canonical if canonical != url else "",
            "google_coverage": row["google_coverage"],
            "crawl_depth": crawled.get("Crawl Depth", ""),
            "unique_inlinks": crawled.get("Unique Inlinks", ""),
            "gsc_performance_status": row["performance_status"],
            "gsc_clicks": row["clicks"],
            "gsc_impressions": row["impressions"],
            "gsc_avg_position": row["avg_position"],
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--run-id", help="Pin an audit run instead of selecting the latest")
    args = parser.parse_args()
    data = (args.project / "data").resolve()
    try:
        manifest_path = select_run(data, args.run_id)
        manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8-sig"))
        if manifest["run_id"] != manifest_path.parent.name:
            raise ValueError(f"Audit run ID does not match its folder: {manifest_path}")
        analysis = manifest_path.parent / "analysis"
        cross_reference_path = analysis / "gsc-url-cross-reference.csv"
        if not cross_reference_path.is_file():
            raise ValueError(
                f"Missing {cross_reference_path}. Run the Search Console comparison "
                "for this audit, or pass --run-id to use a specific earlier analysis."
            )
        crawl = manifest["screaming_frog"]
        spider_path = resolve_input(data, crawl["spidercrawl"]["internal_csv"])
        list_path = resolve_input(data, crawl["listcrawl"]["results_csv"])
        cross_reference = by_url(read_csv(cross_reference_path, CROSS_REFERENCE_FIELDS), "url")
        spider = by_url(read_csv(spider_path, ("Address", *CRAWL_FIELDS)), "Address")
        list_rows = read_csv(list_path, ("Original Url", "Address", *CRAWL_FIELDS))
        listed = by_url(
            (row for row in list_rows if row["Original Url"] == row["Address"]), "Original Url"
        )
        inventory = sorted(
            inventory_rows(cross_reference, spider, listed),
            key=lambda row: (TYPE_ORDER.index(row["inferred_page_type"]), row["url"].casefold(), row["url"]),
        )
        if not inventory:
            raise ValueError("The audit cross-reference contains no eligible pages")
        output = analysis / OUTPUT
        save_csv(output, inventory[0].keys(), inventory)
    except (OSError, KeyError, TypeError, ValueError, yaml.YAMLError) as error:
        parser.exit(1, f"Page inventory: {error}\n")
    print(f"Audit run: {manifest_path.parent.name}")
    print(f"Inventory: {output} ({len(inventory)} URLs)")


if __name__ == "__main__":
    main()
