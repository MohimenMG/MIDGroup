"""Convert copied Semrush Positions pages to a validated, sorted CSV."""

import argparse
import csv
import re
from decimal import Decimal
from pathlib import Path


FIELDS = (
    "Keyword", "Intent", "Position", "SF", "Traffic", "Traffic %",
    "Search Volume", "Keyword Difficulty", "URL", "Updated",
)
ROW_END = re.compile(
    r"(?m)^([\w.-]+\.com(?:/[^\s]*)?)\n"
    r"([A-Z][a-z]{2} \d{1,2}|\d+ (?:days?|hours?)|Today|Yesterday)$"
)
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?[KMB]?", re.I)


def numerically(value):
    value = value.replace(",", "").upper()
    units = {"K": 1000, "M": 1000000, "B": 1000000000}
    if value[-1:] in units:
        return Decimal(value[:-1]) * units[value[-1]]
    return Decimal(value)


def parse_page(path, last_page_without_footer=False):
    text = path.read_text(encoding="utf-8-sig").strip()
    report = re.search(r"Organic Search Positions:\s*([\d,]+)", text)
    footer = re.search(r"\nPage:\s*(\d+)\s*of\s*(\d+)\s*$", text)
    if not report or "\nSortable" not in text:
        raise ValueError(f"{path}: missing Positions report header")
    total = int(report[1].replace(",", ""))
    page = int(footer[1]) if footer else (total + 99) // 100 if last_page_without_footer else 1
    body = text.split("\nSortable", 1)[1]
    body = re.sub(r"(?ms)^Ranked URLs \(month by month\).*?^See all keywords for this URL[^\n]*", "", body)
    body = re.sub(r"(?ms)^SERP Features on SERP:\n.*?(?=\n\s*\n|\Z)", "", body)
    missing_update = last_page_without_footer and re.search(r"(?m)^[\w.-]+\.com/\S*\Z", body)
    if missing_update:
        body += "\nToday"
    rows = []
    start = 0
    for match in ROW_END.finditer(body):
        cells = body[start:match.start()].splitlines()
        cells = [cell.strip() for cell in cells if cell.strip()]
        start = match.end()
        if len(cells) < 5:
            raise ValueError(f"{path}: incomplete row {len(rows) + 1}: {cells}")
        keyword, *attributes, traffic, share, volume, difficulty = cells
        if not all(NUMBER.fullmatch(value) or value in {"-", "—", "n/a"}
                   for value in (traffic, share.removeprefix("<").strip(), volume, difficulty)):
            raise ValueError(f"{path}: unexpected metrics for {keyword!r}: {cells}")
        intents = []
        while attributes and attributes[0] in {"N", "I", "C", "T", "n/a"}:
            intents.append(attributes.pop(0))
        sf = attributes.pop() if attributes and re.fullmatch(r"\+\d+", attributes[-1]) else ""
        position = attributes.pop() if attributes and re.fullmatch(r"\d+|n/a", attributes[-1], re.I) else ""
        if position.casefold() == "n/a":
            position = ""
        if attributes:
            raise ValueError(f"{path}: unexpected position fields for {keyword!r}: {attributes}")
        rows.append(dict(zip(FIELDS, (
            keyword, ",".join(intents), position, sf, traffic, share,
            str(numerically(volume)) if NUMBER.fullmatch(volume) else "",
            difficulty, "https://" + match[1], "" if missing_update and match.end() == len(body) else match[2],
        ))))
    tail = re.sub(r"\s*Page:\s*\d+\s*of\s*\d+\s*$", "", body[start:]).strip()
    if tail:
        raise ValueError(f"{path}: unparsed text after the last row: {tail[:100]!r}")
    expected = min(100, total - (page - 1) * 100)
    if len(rows) != expected:
        raise ValueError(f"{path}: page {page} has {len(rows)} rows, expected {expected}")
    return page, total, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pages", nargs="+", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--last-page-without-footer", action="store_true",
                        help="Treat the final input as the last report page if its footer was omitted")
    args = parser.parse_args()
    pages = {}
    totals = set()
    try:
        for index, path in enumerate(args.pages, 1):
            page, total, rows = parse_page(
                path, args.last_page_without_footer and index == len(args.pages)
            )
            totals.add(total)
            if page in pages and pages[page] != rows:
                raise ValueError(f"Conflicting copies of page {page}")
            pages[page] = rows
        if len(totals) != 1:
            raise ValueError("Pastes show different report totals")
        total = totals.pop()
        rows = [row for page in sorted(pages) for row in pages[page]]
        rows.sort(key=lambda row: (
            int(row["Position"] or 101), -numerically(row["Search Volume"] or "0"), row["Keyword"].casefold()
        ))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        missing = sorted(set(range(1, (total + 99) // 100 + 1)) - pages.keys())
        print(f"Saved {len(rows)} of {total} rows to {args.output}. Missing pages: {missing or 'none'}")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Semrush Positions: {error}\n")


if __name__ == "__main__":
    main()
