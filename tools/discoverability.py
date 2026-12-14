"""Collect sitemap evidence and consolidate project URL discovery exports."""
import argparse
import csv
import gzip
import hashlib
import json
import re
import shutil
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit, urlunsplit
from urllib.request import urlopen
from uuid import uuid4
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
SF_FIELDS = {
    "Status Code": "sf_status_code", "Status": "sf_status",
    "Indexability": "sf_indexability", "Indexability Status": "sf_indexability_status",
    "Canonical Link Element 1": "sf_canonical_url", "Content Type": "sf_content_type",
    "Title 1": "sf_title", "H1-1": "sf_h1", "Meta Description 1": "sf_meta_description",
    "Word Count": "sf_word_count", "Crawl Depth": "sf_crawl_depth", "Inlinks": "sf_inlinks",
}
FIELDS = [
    "row_number", "url", "in_sf_spider", "in_sitemap", "in_gsc",
    "in_gsc_indexed_export", "in_gsc_unindexed_export", "google_indexed",
    "google_last_crawl", "google_crawled",
    "gsc_indexing_conflict", "gsc_unindexed_categories", "sitemap_locations",
    "sitemap_last_modified", *SF_FIELDS.values(),
]


def normalize(url):
    parts = urlsplit(url.strip())
    if parts.scheme not in {"http", "https"} or not parts.hostname or parts.username is not None:
        raise ValueError(f"Expected an HTTP(S) URL: {url}")
    return urlunsplit((parts.scheme, parts.netloc.lower(), parts.path or "/", parts.query, ""))


def project_path(target):
    projects = ROOT / "projects"
    path_target = Path(target).resolve()
    try:
        host_target = urlsplit(target).hostname if "://" in target else target.lower()
    except ValueError:
        host_target = None
    matches = []
    for project in sorted(projects.iterdir()):
        metadata = project / "business.yaml"
        context = project / "context.md"
        if not (metadata.is_file() and context.is_file()):
            continue
        website = metadata_value(project, "website")
        heading = context.read_text(encoding="utf-8-sig").splitlines()[0].lstrip("# ")
        if (path_target == project or target.casefold() in {heading.casefold(), project.name.casefold()}
                or host_target == urlsplit(website).hostname):
            matches.append(project)
    if len(matches) != 1:
        raise ValueError(f"Select an unambiguous project folder for {target!r}.")
    return matches[0]


def metadata_value(project, field):
    content = (project / "business.yaml").read_text(encoding="utf-8-sig")
    match = re.search(rf"^{field}:\s*(.+)$", content, re.MULTILINE)
    value = match[1].strip().strip("\"'") if match else ""
    return "" if value == "null" else value


def approved_core_pages(project, run_id=None):
    root = project / "data" / "core-pages"
    index_path = root / "manifest.json"
    if not index_path.exists():
        if not any(root.glob("core_pages_*/run_manifest.json")) and run_id is None:
            return None, {}
        index = refresh_run_manifest(project, "core-pages")
    else:
        index = json.loads(index_path.read_text(encoding="utf-8"))
    selected = run_id if run_id is not None else index["latest_approved_run_id"]
    if selected is None:
        return None, {}
    entry = next((row for row in index["runs"] if row["run_id"] == selected), None)
    if not entry or entry["status"] != "APPROVED":
        raise ValueError("Select an approved Core Pages run.")
    path = root / Path(entry["directory"]).name / "run_manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if (manifest["project"] != project.name or manifest["run_id"] != selected
            or manifest["status"] != "APPROVED"):
        raise ValueError(f"Core Pages manifest disagrees with its registry: {path}")
    inventory = path.with_name("core_pages.csv")
    if hashlib.sha256(inventory.read_bytes()).hexdigest() != manifest["csv_sha256"]:
        raise ValueError(f"Approved Core Pages CSV differs from its manifest: {inventory}")
    pages = {url: row for url, row in read_csv(inventory, ("url",)) if row["decision"] == "core"}
    return manifest["run_id"], pages


def read_csv(path, names):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        column = next((name for name in names if name in (reader.fieldnames or [])), None)
        if column is None:
            raise ValueError(f"{path} needs a URL column ({', '.join(names)}).")
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"{path}:{reader.line_num} has an invalid column count.")
            if row[column].strip():
                yield normalize(row[column]), row


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, data):
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def refresh_run_manifest(project, skill):
    root = project / "data" / skill
    core = skill == "core-pages"
    pattern = "core_pages_*" if core else "*_discoverability_filter_*"
    latest_key = "latest_approved_run_id" if core else "latest_completed_run_id"
    eligible = "APPROVED" if core else "COMPLETED"
    runs = []
    for path in sorted(root.glob(f"{pattern}/run_manifest.json")):
        run = json.loads(path.read_text(encoding="utf-8"))
        if run["project"] != project.name:
            raise ValueError(f"Run manifest belongs to a different project: {path}")
        row = {
            "run_id": run.get("run_id", path.parent.name), "directory": path.parent.name,
            "status": run.get("status", "COMPLETED"), "created_at": run["created_at"],
        }
        if row["run_id"] != row["directory"]:
            raise ValueError(f"Run ID does not match its directory: {path}")
        for key in ("approved_at", "candidate_count", "core_page_count",
                    "source_run_id", "core_pages_run_id", "counts"):
            if key in run:
                row[key] = run[key]
        runs.append(row)
    latest = max(
        (row for row in runs if row["status"] == eligible),
        key=lambda row: (row.get("approved_at", row["created_at"]), row["run_id"]),
        default=None,
    )
    index = {"schema_version": 1, latest_key: latest["run_id"] if latest else None, "runs": runs}
    root.mkdir(parents=True, exist_ok=True)
    write_json(root / "manifest.json", index)
    return index


def completed_inventory(project, run_id=None):
    root = project / "data" / "discoverability"
    index_path = root / "manifest.json"
    if not index_path.is_file():
        raise ValueError("No saved Discoverability inventory. Run Website Discoverability first.")
    registry = json.loads(index_path.read_text(encoding="utf-8"))
    selected = run_id if run_id is not None else registry["latest_completed_run_id"]
    entry = next((row for row in registry["runs"] if row["run_id"] == selected), None)
    if not entry or entry["status"] != "COMPLETED":
        raise ValueError("Select a completed Discoverability run or run Website Discoverability first.")
    source = root / Path(entry["directory"]).name
    manifest = json.loads((source / "run_manifest.json").read_text(encoding="utf-8"))
    if (manifest["run_id"] != selected or manifest["project"] != project.name
            or manifest["status"] != "COMPLETED"):
        raise ValueError("Discoverability manifest does not match the selected project and run.")
    inventory = source / "url_inventory.csv"
    if not inventory.is_file() or not inventory.stat().st_size or not manifest["url_rows"]:
        raise ValueError("The Discoverability inventory is missing or empty. Run Website Discoverability first.")
    return inventory, manifest


def collect_sitemap(website, seeds, folder):
    folder.mkdir(parents=True, exist_ok=False)
    raw = folder / "raw"
    raw.mkdir()
    errors, visited, rows = {}, {}, set()

    if not seeds:
        robots = urlunsplit((*urlsplit(website)[:2], "/robots.txt", "", ""))
        try:
            with urlopen(robots, timeout=30) as response:
                content = response.read()
            (raw / "robots.txt").write_bytes(content)
            seeds = re.findall(r"^sitemap:\s*(\S+)", content.decode("utf-8-sig"), re.I | re.M)
        except HTTPError as error:
            if error.code not in {404, 410}:
                errors[robots] = str(error)
        except (OSError, UnicodeError) as error:
            errors[robots] = str(error)
        seeds = seeds or [urlunsplit((*urlsplit(website)[:2], "/sitemap.xml", "", ""))]

    pending = [normalize(url) for url in seeds]
    while pending:
        url = pending.pop(0)
        if url in visited:
            continue
        visited[url] = None
        try:
            with urlopen(url, timeout=30) as response:
                body = response.read()
            compressed = body.startswith(b"\x1f\x8b")
            filename = f"{len(visited):03}.xml" + (".gz" if compressed else "")
            (raw / filename).write_bytes(body)
            visited[url] = filename
            root = ElementTree.fromstring(gzip.decompress(body) if compressed else body)
            kind = root.tag.rsplit("}", 1)[-1]
            if kind not in {"sitemapindex", "urlset"}:
                raise ValueError(f"Unexpected XML root {kind}")
            for entry in root.findall("{*}" + ("sitemap" if kind == "sitemapindex" else "url")):
                try:
                    loc = normalize(entry.findtext("{*}loc", default=""))
                except ValueError as error:
                    errors[url] = str(error)
                    continue
                if kind == "sitemapindex":
                    pending.append(loc)
                else:
                    rows.add((loc, url, entry.findtext("{*}lastmod", default="")))
        except (OSError, EOFError, ElementTree.ParseError, ValueError) as error:
            errors[url] = str(error)

    write_csv(folder / "inventory.csv", ["url", "sitemap_url", "lastmod"], (
        dict(url=url, sitemap_url=sitemap, lastmod=lastmod)
        for url, sitemap, lastmod in sorted(rows)
    ))
    write_json(folder / "collection.json", {
        "status": "partial" if errors else "complete", "seed_urls": seeds,
        "visited": visited, "errors": errors,
    })
    return 1 if errors else 0


def reconcile(spider_path, sitemap_path, indexed_paths, unindexed_paths, hosts, complete):
    spider, sitemaps = defaultdict(set), defaultdict(set)
    indexed, unindexed = set(), defaultdict(set)
    google_last_crawl = {}
    excluded = set()

    def scoped(path, columns, source):
        for url, row in read_csv(path, columns):
            if urlsplit(url).hostname in hosts:
                yield url, row
            else:
                excluded.add((source, url))

    def record_google_crawl(url, row):
        value = row.get("Last crawled", "").strip()
        try:
            crawl = datetime.fromisoformat(value)
        except ValueError:
            return
        if crawl.tzinfo is not None:
            crawl = crawl.astimezone(timezone.utc)
        normalized = crawl.date().isoformat() if len(value) == 10 else crawl.isoformat()
        if normalized > google_last_crawl.get(url, ""):
            google_last_crawl[url] = normalized

    if spider_path:
        for url, row in scoped(spider_path, ("Address", "URL", "url"), "spider"):
            spider[url].add(tuple(row.get(field, "") for field in SF_FIELDS))
    if sitemap_path:
        for url, row in scoped(sitemap_path, ("url", "URL", "loc"), "sitemap"):
            sitemaps[url].add((row.get("sitemap_url", ""), row.get("lastmod", "")))
    for path in indexed_paths:
        for url, row in scoped(path, ("URL", "url"), "gsc_indexed"):
            indexed.add(url)
            record_google_crawl(url, row)
    for category, path in unindexed_paths:
        for url, row in scoped(path, ("URL", "url"), "gsc_unindexed"):
            unindexed[url].add(category)
            record_google_crawl(url, row)

    def flag(observed, checked):
        return "true" if observed else "false" if checked else ""

    def values(items):
        unique = sorted(set(items) - {""})
        return json.dumps(unique, ensure_ascii=False) if unique else ""

    conflicts, rows = [], []
    for number, url in enumerate(sorted(set(spider) | set(sitemaps) | indexed | set(unindexed)), 1):
        is_indexed = url in indexed
        is_unindexed = url in unindexed
        conflict = is_indexed and is_unindexed
        observations = spider.get(url, set())
        if len(observations) > 1 or conflict:
            conflicts.append({"url": url, "spider_observations": sorted(observations),
                              "gsc_indexing_conflict": conflict})
        rows.append({
            "row_number": number, "url": url,
            "in_sf_spider": flag(url in spider, complete["spider"]),
            "in_sitemap": flag(url in sitemaps, complete["sitemap"]),
            "in_gsc": flag(is_indexed or is_unindexed, complete["gsc"]),
            "in_gsc_indexed_export": flag(is_indexed, complete["gsc"]),
            "in_gsc_unindexed_export": flag(is_unindexed, complete["gsc"]),
            "google_indexed": "" if conflict else flag(is_indexed, is_unindexed),
            "google_last_crawl": google_last_crawl.get(url, ""),
            "google_crawled": flag(url in google_last_crawl, False),
            "gsc_indexing_conflict": flag(conflict, is_indexed or is_unindexed),
            "gsc_unindexed_categories": values(unindexed.get(url, ())),
            "sitemap_locations": values(location for location, _ in sitemaps.get(url, ())),
            "sitemap_last_modified": values(lastmod for _, lastmod in sitemaps.get(url, ())),
            **dict(zip(SF_FIELDS.values(), next(iter(observations)) if len(observations) == 1
                       else ("",) * len(SF_FIELDS))),
        })
    return rows, sorted(excluded), conflicts


def publish(args, project, website):
    hosts = {urlsplit(website).hostname, *(host.lower() for host in args.scope_host)}
    status = {"spider": args.spider_status, "sitemap": args.sitemap_status, "gsc": args.gsc_status}
    if args.spider_status != "missing" and not args.spider_evidence:
        raise ValueError("Supply --spider-evidence with the observed crawl outcome.")
    if args.spider_status == "complete" and not args.spider:
        raise ValueError("A complete spider crawl requires its Internal All CSV.")
    if args.sitemap_status != "missing" and not args.sitemap_dir:
        raise ValueError("Supply --sitemap-dir with the sitemap collection.")
    if args.gsc_status != "missing" and not args.gsc_property:
        raise ValueError("Record the exact GSC property with --gsc-property.")
    if args.gsc_status == "complete" and not (args.indexed and (args.unindexed or args.no_unindexed_examples)):
        raise ValueError("Complete GSC collection requires indexed and unindexed evidence.")
    if args.no_unindexed_examples and args.unindexed:
        raise ValueError("Choose unindexed export files or --no-unindexed-examples.")
    categories = [entry.partition("=") for entry in args.unindexed]
    if any(not category or not separator or not path for category, separator, path in categories):
        raise ValueError("Use --unindexed CATEGORY=PATH for each unindexed export.")
    if args.sitemap_dir:
        collection = json.loads((args.sitemap_dir / "collection.json").read_text(encoding="utf-8"))
        if collection["status"] != args.sitemap_status:
            raise ValueError("Sitemap status must match collection.json.")
    if args.spider_status == "missing" and args.spider:
        raise ValueError("Record the crawl outcome when supplying a spider export.")
    if args.gsc_status == "missing" and (args.indexed or args.unindexed):
        raise ValueError("Record GSC collection status when supplying exports.")

    root = project / "data" / "discoverability"
    root.mkdir(parents=True, exist_ok=True)
    lock = root / ".publish.lock"
    lock.mkdir()
    stage = None
    try:
        timestamp = datetime.now(timezone.utc)
        registry_path = root / "manifest.json"
        registry = (json.loads(registry_path.read_text(encoding="utf-8")) if registry_path.exists()
                    else {"schema_version": 1, "latest_completed_run_id": None, "runs": []})
        # Retain IDs of completed directories if a prior process stopped before updating the registry.
        known = {entry["run_id"]: entry for entry in registry["runs"]}
        for manifest in root.glob("*_discoverability_audit_*/run_manifest.json"):
            run = json.loads(manifest.read_text(encoding="utf-8"))
            known[run["run_id"]] = {
                "run_id": run["run_id"], "directory": manifest.parent.name, "status": run["status"],
            }
        run_id = max(known, default=0) + 1
        name = f"{run_id:02}_discoverability_audit_{timestamp:%Y%m%dT%H%M%SZ}"
        stage = root / f".staging-{uuid4().hex}"
        raw = stage / "raw"
        raw.mkdir(parents=True)

        def snapshot(path, folder, prefix):
            destination = raw / folder / f"{prefix}-{path.name}"
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, destination)
            return destination

        spider = snapshot(args.spider, "screaming-frog", "internal") if args.spider else None
        sitemap = None
        if args.sitemap_dir:
            shutil.copytree(args.sitemap_dir, raw / "sitemap")
            sitemap = raw / "sitemap" / "inventory.csv"
        indexed = [snapshot(path, "gsc/indexed", str(i)) for i, path in enumerate(args.indexed, 1)]
        unindexed = [(category, snapshot(Path(path), "gsc/unindexed", str(i)))
                     for i, (category, _, path) in enumerate(categories, 1)]
        complete = {source: value == "complete" for source, value in status.items()}
        rows, excluded, conflicts = reconcile(spider, sitemap, indexed, unindexed, hosts, complete)
        if not rows:
            raise ValueError("No in-scope URLs in the supplied evidence.")
        core_run_id, core_pages = approved_core_pages(project)
        discovered_urls = {row["url"] for row in rows}
        run_status = "COMPLETED" if all(complete.values()) else "PARTIAL"
        raw_hashes = {}
        for path in sorted(raw.rglob("*")):
            if path.is_file():
                with path.open("rb") as stream:
                    raw_hashes[path.relative_to(stage).as_posix()] = hashlib.file_digest(
                        stream, "sha256",
                    ).hexdigest()
        write_csv(stage / "url_inventory.csv", FIELDS, rows)
        write_csv(stage / "excluded_urls.csv", ["source", "url"],
                  (dict(source=source, url=url) for source, url in excluded))
        write_json(stage / "conflicts.json", conflicts)
        write_json(stage / "run_manifest.json", {
            "schema_version": 2, "run_id": run_id, "timestamp": timestamp.isoformat(),
            "project": project.name, "website": website, "scope_hosts": sorted(hosts),
            "status": run_status, "sources": status, "spider_evidence": args.spider_evidence,
            "gsc_property": args.gsc_property, "gsc_no_unindexed_examples": args.no_unindexed_examples,
            "gsc_unindexed_exports": {
                path.relative_to(stage).as_posix(): category for category, path in unindexed
            },
            "raw_sha256": raw_hashes, "url_rows": len(rows), "excluded_source_urls": len(excluded),
            "urls_with_conflicts": len(conflicts), "partial_approval": args.partial_approval,
            "core_pages_run_id": core_run_id,
            "core_pages_discovered": len(core_pages.keys() & discovered_urls),
            "core_pages_missing": sorted(core_pages.keys() - discovered_urls),
        })
        (stage / "discovery_summary.md").write_text(
            f"# Discoverability run {run_id}\n\n{run_status}. {len(rows)} unique in-scope URLs.\n\n"
            + "".join(f"- {source}: {value}\n" for source, value in status.items())
            + f"\nExcluded source–URL pairs: {len(excluded)}. URLs with conflicts: {len(conflicts)}.\n",
            encoding="utf-8",
        )
        stage.rename(root / name)
        known[run_id] = {"run_id": run_id, "directory": name, "status": run_status}
        registry["runs"] = [known[key] for key in sorted(known)]
        registry["latest_completed_run_id"] = max(
            (key for key, entry in known.items() if entry["status"] == "COMPLETED"), default=None,
        )
        print(root / name / "url_inventory.csv")
        write_json(registry_path, registry)
        return 0 if run_status == "COMPLETED" or args.partial_approval else 1
    finally:
        if stage is not None and stage.exists():
            shutil.rmtree(stage)
        lock.rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    sitemap = commands.add_parser("sitemap")
    sitemap.add_argument("--project", required=True)
    sitemap.add_argument("--seed", action="append", default=[])
    inventory = commands.add_parser("inventory")
    inventory.add_argument("--project", required=True)
    inventory.add_argument("--spider", type=Path)
    inventory.add_argument("--spider-evidence")
    inventory.add_argument("--spider-status", choices=["complete", "capped", "interrupted", "failed", "missing"],
                           default="missing")
    inventory.add_argument("--sitemap-dir", type=Path)
    inventory.add_argument("--sitemap-status", choices=["complete", "partial", "missing"], default="missing")
    inventory.add_argument("--gsc-property")
    inventory.add_argument("--gsc-status", choices=["complete", "partial", "missing"], default="missing")
    inventory.add_argument("--indexed", action="append", type=Path, default=[])
    inventory.add_argument("--unindexed", action="append", default=[])
    inventory.add_argument("--no-unindexed-examples", action="store_true")
    inventory.add_argument("--scope-host", action="append", default=[])
    inventory.add_argument("--partial-approval", help="Record the user's approval to use this partial run.")
    args = parser.parse_args()
    try:
        project = project_path(args.project)
        website = metadata_value(project, "website")
        if args.command == "sitemap":
            seeds = args.seed or ([configured] if (configured := metadata_value(project, "sitemap_url")) else [])
            folder = project / "data" / "discoverability" / "collections" / uuid4().hex
            result = collect_sitemap(website, seeds, folder)
            print(folder)
            return result
        return publish(args, project, website)
    except (OSError, ValueError, csv.Error) as error:
        print(f"Discoverability: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
