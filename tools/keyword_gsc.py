"""Collect read-only Search Console Performance evidence for keyword research."""
import argparse
import json
import os
import time
from datetime import date
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import Request, urlopen

from discoverability import ROOT, metadata_value, project_path, write_csv, write_json


def credential(path_var, env):
    path = Path(os.environ.get(path_var) or env[path_var])
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))


def access_token():
    env_file = ROOT / ".env"
    env = {}
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            key, comment, _ = line.partition("#")
            if "=" in key:
                name, value = key.split("=", 1)
                env[name.strip()] = value.strip().strip("'\u0022")
    token = credential("GOOGLE_OAUTH_TOKEN_FILE", env)
    if token.get("token") and token.get("expiry"):
        from datetime import datetime, timedelta, timezone
        expires = datetime.fromisoformat(token["expiry"])
        if not expires.tzinfo:
            expires = expires.replace(tzinfo=timezone.utc)
        if expires > datetime.now(timezone.utc) + timedelta(minutes=1):
            return token["token"]
    client_file = credential("GOOGLE_OAUTH_CLIENT_FILE", env)
    client = client_file.get("installed") or client_file.get("web") or client_file
    fields = {key: token.get(key) or client[key] for key in ("client_id", "client_secret")}
    fields.update(grant_type="refresh_token", refresh_token=token["refresh_token"])
    request = Request("https://oauth2.googleapis.com/token", data=urlencode(fields).encode())
    with urlopen(request, timeout=30) as response:
        return json.load(response)["access_token"]


def collect(args, project, output, usage):
    website = metadata_value(project, "website")
    prop = args.property or website
    if prop not in {website, "sc-domain:" + urlsplit(website).hostname}:
        raise ValueError("GSC property must match the selected business.")
    if args.start_date > args.end_date:
        raise ValueError("Start date must precede end date.")
    unique_urls = sorted(set(args.url))
    host = urlsplit(website).hostname
    if any(urlsplit(url).hostname != host for url in unique_urls):
        raise ValueError("The batch contains a URL outside the project hostname.")
    dimensions = ["page", "query"] if args.report == "queries" else ["page"]
    if args.report == "queries" and not unique_urls:
        raise ValueError("Query collection needs at least one --url for the current batch.")
    token = access_token()
    endpoint = ("https://www.googleapis.com/webmasters/v3/sites/"
                + quote(prop, safe="") + "/searchAnalytics/query")
    body = {"startDate": str(args.start_date), "endDate": str(args.end_date),
            "type": "web", "dataState": "final", "dimensions": dimensions,
            "rowLimit": 5 if args.probe else 25000}
    raw = output / "raw"
    raw.mkdir()
    records = []
    for url in unique_urls or [None]:
        start = 0
        while True:
            data = {**body, "startRow": start}
            if url:
                data["dimensionFilterGroups"] = [
                    {"filters": [{"dimension": "page", "operator": "equals", "expression": url}]}]
            request = Request(endpoint, data=json.dumps(data).encode(), headers={
                "Authorization": f"Bearer {token}", "Content-Type": "application/json"})
            begun = time.monotonic()
            entry = {"page": url, "start_row": start, "row_limit": body["rowLimit"]}
            usage["requests"].append(entry)
            try:
                with urlopen(request, timeout=45) as response:
                    result = json.load(response)
                    entry["http_status"] = response.status
            except HTTPError as error:
                entry["http_status"] = error.code
                try:
                    reasons = json.load(error)["error"].get("errors", [])
                    entry["reasons"] = [item.get("reason") for item in reasons]
                except (ValueError, KeyError, TypeError):
                    entry["reasons"] = []
                entry["quota_error"] = error.code == 429 or any(
                    "limit" in (reason or "").lower() or "quota" in (reason or "").lower()
                    for reason in entry["reasons"])
                raise
            finally:
                entry["duration_ms"] = round(1000 * (time.monotonic() - begun))
                write_json(output / "usage.json", usage)
            rows = result.get("rows", [])
            entry["rows"] = len(rows)
            write_json(raw / f"{len(usage['requests']):04}.json", result)
            for row in rows:
                keys = row["keys"]
                record = {"url": keys[0], "clicks": row["clicks"],
                          "impressions": row["impressions"], "ctr": row["ctr"],
                          "avg_position": row["position"]}
                if len(dimensions) == 2:
                    record["query"] = keys[1]
                records.append(record)
            if args.probe or len(rows) < body["rowLimit"]:
                break
            start += len(rows)
        if args.probe:
            break
    fields = ["url", "clicks", "impressions", "ctr", "avg_position"]
    if len(dimensions) == 2:
        fields.append("query")
    write_csv(output / "performance.csv", fields, records)
    write_json(output / "metadata.json", {
        "property": prop, "dimensions": dimensions, "start_date": str(args.start_date),
        "end_date": str(args.end_date), "search_type": "web", "data_state": "final",
        "country": "all", "device": "all", "api_rows": len(records), "raw_file": "performance.csv",
        "probe": args.probe, "requested_urls": unique_urls,
        "limitations": ["Search Analytics may omit data, including anonymized queries."],
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project")
    parser.add_argument("--property")
    parser.add_argument("--report", choices=["pages", "queries"], required=True)
    parser.add_argument("--start-date", type=date.fromisoformat, required=True)
    parser.add_argument("--end-date", type=date.fromisoformat, required=True)
    parser.add_argument("--url", action="append", default=[])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--probe", action="store_true")
    args = parser.parse_args()
    usage = {"report": args.report, "probe": args.probe, "requests": []}
    try:
        project = project_path(args.project)
        args.output.mkdir(parents=True)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    try:
        collect(args, project, args.output, usage)
        usage["status"] = "COMPLETED"
    except (OSError, ValueError, KeyError, TypeError) as error:
        usage["status"] = "FAILED"
        usage["error_type"] = type(error).__name__
    finally:
        write_json(args.output / "usage.json", usage)
    print(json.dumps(usage, indent=2))
    return 0 if usage["status"] == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
