"""Join reviewed keyword targets with saved research exports."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path


COLUMNS = {
    "positions": {"Keyword", "Position", "URL", "Search Volume"},
    "expansion": {"Keyword", "Volume"},
    "gap": {"Keyword"},
    "gsc": {"query", "page", "clicks", "impressions", "position"},
}


def key(value):
    return " ".join(value.casefold().split())


def read_rows(path, required):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        missing = required - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"{path}: missing columns {', '.join(sorted(missing))}")
        for number, row in enumerate(reader, 2):
            if None in row or None in row.values():
                raise ValueError(f"{path}: malformed row {number}")
            yield row


def write_rows(directory, name, fields, rows):
    path = directory / name
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def number(value):
    value = value.strip().replace(",", "")
    return float(value) if value and value not in {"-", "—", "N/A"} else None


def compile_research(seeds, exports):
    records = defaultdict(list)
    groups = defaultdict(set)
    for row in read_rows(seeds, {"group", "seed", "local_query"}):
        for phrase in (row["seed"], row["local_query"]):
            if key(phrase):
                groups[key(phrase)].add(row["group"])
    for kind, paths in exports.items():
        for path in sorted(paths):
            for row in read_rows(path, COLUMNS[kind]):
                keyword = key(row["query"] if kind == "gsc" else row["Keyword"])
                if not keyword:
                    raise ValueError(f"{path}: blank keyword")
                records[keyword].append((kind, path.name, row))
    return groups, records


def summarize(keyword, groups, records):
    evidence = records[keyword]
    positions = [row for kind, _, row in evidence if kind == "positions"]
    gsc = [row for kind, _, row in evidence if kind == "gsc"]
    expansion_volumes = [
        number(row["Volume"]) for kind, _, row in evidence if kind == "expansion"
    ]
    volumes = [value for value in expansion_volumes if value is not None]
    if not volumes:
        volumes = [number(row["Search Volume"]) for row in positions]
    ranks = [number(row["Position"]) for row in positions]
    return {
        "keyword": keyword,
        "seed_groups": " | ".join(sorted(groups.get(keyword, ()))),
        "sources": " | ".join(sorted({kind for kind, _, _ in evidence})),
        "volume": max((value for value in volumes if value is not None), default=""),
        "best_semrush_position": min((rank for rank in ranks if rank and rank > 0), default=""),
        "semrush_urls": " | ".join(sorted({row["URL"] for row in positions if row["URL"]})),
        "gsc_urls": " | ".join(sorted({row["page"] for row in gsc if row["page"]})),
        "gsc_impressions": sum({row["page"]: int(row["impressions"]) for row in gsc}.values()) if gsc else "",
    }


def action(row, page):
    if not row["intended_url"]:
        return "Confirm page gap"
    if not page:
        return "Verify intended URL against crawl"
    if page["http_status"] and page["http_status"] != "200":
        return "Verify HTTP status and intended URL"
    if page["crawl_indexability"] == "Non-Indexable":
        return "Review indexability and canonical"
    if not row["observed_on_target"]:
        return "Review target page and ranking evidence"
    return "Review content coverage and performance"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=Path, required=True)
    parser.add_argument("--core-topics", type=Path, help="Project CSV with one base keyword per core topic")
    for kind in COLUMNS:
        parser.add_argument(f"--{kind}", type=Path, action="append", default=[])
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--targets", type=Path, help="Reviewed CSV with keyword, intended_url, priority")
    parser.add_argument("--intent-review", type=Path, action="append", default=[],
                        help="Reviewed keyword,intent_match CSV. Later files may update earlier decisions.")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if len(args.gsc) > 1:
            raise ValueError("Supply one Search Console query/page export for a single date window")
        groups, records = compile_research(args.seeds, {kind: getattr(args, kind) for kind in COLUMNS})
        core_topics = set()
        if args.core_topics:
            for row in read_rows(args.core_topics, {"keyword"}):
                query = key(row["keyword"])
                if not query or query in core_topics:
                    raise ValueError(f"{args.core_topics}: blank or duplicate core topic {query!r}")
                core_topics.add(query)
        inventory = {
            row["url"]: row for row in read_rows(
                args.inventory, {"url", "http_status", "crawl_indexability", "google_coverage"}
            )
        }
        targets = list(read_rows(args.targets, {"keyword", "intended_url", "priority"})) if args.targets else []
        target_keys = {(key(row["keyword"]), row["intended_url"]) for row in targets}
        if len(target_keys) != len(targets) or any(not keyword for keyword, _ in target_keys):
            raise ValueError("Target decisions must have a keyword and unique keyword/URL pairs")
        keywords = set(groups) | set(records) | core_topics | {keyword for keyword, _ in target_keys}
        if not keywords:
            raise ValueError("No keywords to analyze")
        summary = {keyword: summarize(keyword, groups, records) for keyword in sorted(keywords)}
        if args.core_topics:
            for query, row in summary.items():
                row["core_topic"] = query in core_topics
        if args.intent_review:
            reviews = {}
            for path in args.intent_review:
                seen = set()
                for review in read_rows(path, {"keyword", "intent_match"}):
                    query = key(review["keyword"])
                    label = review["intent_match"]
                    if query not in summary or query in seen or label not in {
                        "Strong match", "Weak match", "Doesn't match"
                    }:
                        raise ValueError(f"{path}: invalid or duplicate review for {query!r}")
                    reviews[query] = label
                    seen.add(query)
            for query, row in summary.items():
                row["agent_intent_match"] = reviews.get(query, "")
        actions = []
        for decision in targets:
            keyword = key(decision["keyword"])
            url = decision["intended_url"]
            page = inventory.get(url, {})
            observed = any(
                url and ((kind == "positions" and evidence["URL"] == url)
                         or (kind == "gsc" and evidence["page"] == url))
                for kind, _, evidence in records[keyword]
            )
            row = {
                **summary[keyword], "intended_url": url, "priority": decision["priority"],
                "observed_on_target": observed, "google_coverage": page.get("google_coverage", ""),
            }
            actions.append({**row, "review_action": action(row, page)})
        args.output.mkdir(parents=True, exist_ok=True)
        fields = list(next(iter(summary.values())))
        sorted_inventory = sorted(
            summary.values(), key=lambda row: (-(row["volume"] if row["volume"] != "" else -1), row["keyword"])
        )
        write_rows(args.output, "keyword-inventory.csv", fields, sorted_inventory)
        if args.intent_review:
            top = [row for row in sorted_inventory if row["agent_intent_match"] == "Strong match"][:50]
            write_rows(args.output, "keyword-top-50.csv", fields, top)
            print(f"{len(reviews)} reviewed queries; {len(top)} in the strong-match shortlist")
        write_rows(
            args.output, "keyword-evidence.csv", ["keyword", "source", "export", "field", "value"],
            ({"keyword": keyword, "source": kind, "export": export, "field": field, "value": value}
             for keyword in sorted(records) for kind, export, row in records[keyword]
             for field, value in row.items()),
        )
        write_rows(
            args.output, "page-review.csv",
            fields + ["intended_url", "priority", "observed_on_target", "google_coverage", "review_action"],
            sorted(actions, key=lambda row: (row["priority"], row["intended_url"], row["keyword"])),
        )
    except (ValueError, OSError) as error:
        parser.exit(1, f"Keyword research: {error}\n")
    print(f"{len(summary)} keywords and {len(actions)} reviewed keyword/page pairs in {args.output}")


if __name__ == "__main__":
    main()
