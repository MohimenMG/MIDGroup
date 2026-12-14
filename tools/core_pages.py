"""Save Core Pages proposals and the user's decisions as audit runs."""
import argparse
import csv
import hashlib
import io
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from discoverability import (
    completed_inventory, metadata_value, normalize, project_path, refresh_run_manifest,
    write_csv, write_json,
)

FIELDS = ["url", "page_type", "recommendation", "reason", "found_from"]


def proposal_rows(content, homepage):
    reader = csv.DictReader(io.StringIO(content, newline=""))
    if not set(FIELDS).issubset(reader.fieldnames or []):
        raise ValueError("Proposal CSV requires: " + ", ".join(FIELDS))
    rows, seen = [], set()
    host = urlsplit(homepage).hostname
    for row in reader:
        if None in row or any(not row.get(field, "").strip() for field in FIELDS):
            raise ValueError(f"Incomplete proposal at CSV line {reader.line_num}.")
        url = normalize(row["url"])
        found_from = normalize(row["found_from"])
        if url in seen or any(urlsplit(link).hostname != host for link in (url, found_from)):
            raise ValueError(f"Duplicate or off-site proposal at CSV line {reader.line_num}: {url}")
        if row["recommendation"] not in {"core", "not_core", "review"}:
            raise ValueError(f"Invalid recommendation at CSV line {reader.line_num}.")
        seen.add(url)
        rows.append({**{field: row[field] for field in FIELDS}, "url": url, "found_from": found_from})
    if normalize(homepage) not in seen:
        raise ValueError("The proposal must include the homepage.")
    return rows


def create_proposal(project, proposal, source_run_id=None):
    _, source_manifest = completed_inventory(project, source_run_id)
    homepage = metadata_value(project, "website")
    rows = proposal_rows(proposal.read_text(encoding="utf-8-sig"), homepage)
    timestamp = datetime.now(timezone.utc)
    run_id = f"core_pages_{timestamp:%Y%m%dT%H%M%S%fZ}"
    root = project / "data" / "core-pages"
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".core-pages-", dir=root) as temporary:
        stage = Path(temporary) / "run"
        stage.mkdir()
        write_csv(stage / "core_pages.csv", [*FIELDS, "decision"],
                  (dict(row, decision="") for row in rows))
        write_json(stage / "run_manifest.json", {
            "schema_version": 1, "run_id": run_id, "project": project.name,
            "homepage": homepage, "created_at": timestamp.isoformat(), "status": "PROPOSED",
            "source_run_id": source_manifest["run_id"],
            "candidate_count": len(rows),
            "csv_sha256": hashlib.sha256((stage / "core_pages.csv").read_bytes()).hexdigest(),
        })
        lock = root / ".publish.lock"
        lock.mkdir()
        try:
            stage.rename(root / run_id)
            refresh_run_manifest(project, "core-pages")
        finally:
            lock.rmdir()
    return root / run_id


def apply_approval(project, run_id, decisions, approval_note):
    if not re.fullmatch(r"core_pages_\d{8}T\d{12}Z", run_id):
        raise ValueError("Pass the Core Pages run directory name as --run-id.")
    run = project / "data" / "core-pages" / run_id
    lock = run.parent / ".publish.lock"
    lock.mkdir()
    try:
        manifest_path = run / "run_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if (manifest["project"] != project.name or manifest["run_id"] != run_id
                or manifest["status"] != "PROPOSED"):
            raise ValueError("Select a proposed run for this project.")
        inventory = run / "core_pages.csv"
        proposal = inventory.read_bytes()
        if hashlib.sha256(proposal).hexdigest() != manifest["csv_sha256"]:
            raise ValueError("Proposal changed after it was saved. Save a new proposal for review.")
        candidates = {row["url"]: row for row in proposal_rows(proposal.decode("utf-8"),
                                                                manifest["homepage"])}
        approvals = {}
        with decisions.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if not {"url", "decision"}.issubset(reader.fieldnames or []):
                raise ValueError("Approval CSV requires url and decision columns.")
            for row in reader:
                url = normalize(row.get("url") or "")
                decision = row.get("decision")
                if url not in candidates or url in approvals or decision not in {"core", "not_core", "defer"}:
                    raise ValueError(f"Invalid, unknown, or duplicate approval for {url}.")
                approvals[url] = decision
        if approvals.keys() != candidates.keys() or not approval_note.strip():
            raise ValueError("Supply the user's decision for every candidate and a non-empty approval note.")

        with TemporaryDirectory(prefix=".approval-", dir=run) as temporary:
            temp = Path(temporary) / inventory.name
            write_csv(temp, [*FIELDS, "decision"],
                      (dict(row, decision=approvals[url]) for url, row in candidates.items()))
            manifest.update(
                status="APPROVED", decision_count=len(approvals),
                core_page_count=sum(value == "core" for value in approvals.values()),
                approved_at=datetime.now(timezone.utc).isoformat(), approval_note=approval_note,
                csv_sha256=hashlib.sha256(temp.read_bytes()).hexdigest(),
            )
            temp.replace(inventory)
            try:
                write_json(manifest_path, manifest)
            except OSError:
                temp.write_bytes(proposal)
                temp.replace(inventory)
                raise
        refresh_run_manifest(project, "core-pages")
        return run
    finally:
        lock.rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    propose = commands.add_parser("propose")
    propose.add_argument("--project", required=True)
    propose.add_argument("--proposal", type=Path, required=True)
    propose.add_argument("--source-run-id", type=int, help="Default: latest completed Discoverability run.")
    approve = commands.add_parser("approve")
    approve.add_argument("--project", required=True)
    approve.add_argument("--run-id", required=True)
    approve.add_argument("--decisions", type=Path, required=True)
    approve.add_argument("--approval-note", required=True)
    args = parser.parse_args()
    try:
        project = project_path(args.project)
        if args.command == "propose":
            print(create_proposal(project, args.proposal, args.source_run_id))
        else:
            print(apply_approval(project, args.run_id, args.decisions, args.approval_note))
    except (OSError, ValueError, KeyError, csv.Error) as error:
        parser.exit(2, f"Core Pages: {error}\n")


if __name__ == "__main__":
    main()
