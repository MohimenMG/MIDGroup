"""Attach agent-reviewed intent to source rows without changing source data."""

import argparse
import csv
from pathlib import Path

from keyword_research import key, read_rows, write_rows


LABELS = ("Strong match", "Weak match", "Doesn't match")
ANNOTATION = "Agent Intent Match"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", type=Path, required=True)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--include", choices=LABELS, action="append",
                        help="Also generate a filtered copy containing the selected labels")
    args = parser.parse_args()
    try:
        rows = list(read_rows(args.export, {"Keyword"}))
        if not rows or ANNOTATION in rows[0]:
            raise ValueError("Expected a nonempty raw report without agent annotations")
        keywords = {key(row["Keyword"]) for row in rows}
        reviews = {}
        for row in read_rows(args.review, {"keyword", "intent_match"}):
            query = key(row["keyword"])
            if query not in keywords or query in reviews or row["intent_match"] not in LABELS:
                raise ValueError(f"Unknown keyword, duplicate review, or invalid label: {row}")
            reviews[query] = row["intent_match"]

        args.output.mkdir(parents=True, exist_ok=True)
        fields = [*rows[0], ANNOTATION]
        annotated = [
            {**row, ANNOTATION: reviews.get(key(row["Keyword"]), "")}
            for row in rows
        ]
        for name in ("semrush-positions-with-intent.csv", "semrush-positions-selected-intent.csv"):
            if (args.output / name).resolve() == args.export.resolve():
                raise ValueError("Output must differ from the raw Semrush export")
        write_rows(args.output, "semrush-positions-with-intent.csv", fields, annotated)
        if args.include:
            write_rows(args.output, "semrush-positions-selected-intent.csv", fields,
                       (row for row in annotated if row[ANNOTATION] in args.include))
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"Keyword intent review: {error}\n")
    print(f"Reviewed {len(reviews)} of {len(keywords)} distinct keywords. "
          f"Preserved {len(rows)} source rows in the annotated copy.")


if __name__ == "__main__":
    main()
