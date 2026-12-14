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
    excluded = set()

    def scoped(path, columns, source):
        for url, row in read_csv(path, columns):
            if urlsplit(url).hostname in hosts:
                yield url, row
            else:
                excluded.add((source, url))

    if spider_path:
        for url, row in scoped(spider_path, ("Address", "URL", "url"), "spider"):
            spider[url].add(tuple(row.get(field, "") for field in SF_FIELDS))
    if sitemap_path:
        for url, row in scoped(sitemap_path, ("url", "URL", "loc"), "sitemap"):
            sitemaps[url].add((row.get("sitemap_url", ""), row.get("lastmod", "")))
    for path in indexed_paths:
        indexed.update(url for url, _ in scoped(path, ("URL", "url"), "gsc_indexed"))
    for category, path in unindexed_paths:
        for url, _ in scoped(path, ("URL", "url"), "gsc_unindexed"):
            unindexed[url].add(category)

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
            "schema_version": 1, "run_id": run_id, "timestamp": timestamp.isoformat(),
            "project": project.name, "website": website, "scope_hosts": sorted(hosts),
            "status": run_status, "sources": status, "spider_evidence": args.spider_evidence,
            "gsc_property": args.gsc_property, "gsc_no_unindexed_examples": args.no_unindexed_examples,
            "gsc_unindexed_exports": {
                path.relative_to(stage).as_posix(): category for category, path in unindexed
            },
            "raw_sha256": raw_hashes, "url_rows": len(rows), "excluded_source_urls": len(excluded),
            "urls_with_conflicts": len(conflicts), "partial_approval": args.partial_approval,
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
