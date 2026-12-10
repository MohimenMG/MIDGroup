"""Sort the agent-reviewed strong-intent keyword queue and report its ranges."""

import argparse
from pathlib import Path

from keyword_research import number, read_rows, write_rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queue", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--sort", choices=("volume", "traffic"), default="volume")
    args = parser.parse_args()
    volume, traffic = "us_search_volume", "estimated_traffic"
    fields = {"keyword", "agent_intent_match", volume, traffic, "best_reported_position"}
    try:
        rows = [row for row in read_rows(args.queue, fields) if row["agent_intent_match"] == "Strong match"]
        if not rows or args.queue.resolve() == args.output.resolve():
            raise ValueError("Expected strong matches and a separate output path")
        primary, secondary = (volume, traffic) if args.sort == "volume" else (traffic, volume)

        def descending(row, field):
            value = number(row[field])
            return -value if value is not None else float("inf")

        rows.sort(key=lambda row: (descending(row, primary), descending(row, secondary), row["keyword"]))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        write_rows(args.output.parent, args.output.name, list(rows[0]), rows)
        print(f"{len(rows)} strong matches")
        for field in (volume, traffic, "best_reported_position"):
            values = [value for row in rows if (value := number(row[field])) is not None]
            if values:
                print(f"{field}: {min(values):g}–{max(values):g}; {len(values)} reported")
        print(f"Zero estimated traffic: {sum(number(row[traffic]) == 0 for row in rows)}")
        print(f"Reported top five: {sum(0 < (number(row['best_reported_position']) or 0) <= 5 for row in rows)}")
    except (ValueError, OSError) as error:
        parser.exit(1, f"Strong keyword ranking: {error}\n")


if __name__ == "__main__":
    main()
