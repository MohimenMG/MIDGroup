"""Build and resume a local, evidence-backed keyword research run."""
import argparse
import csv
from urllib.parse import urlsplit
import csv
import hashlib
import json
import math
import shutil
from collections import defaultdict
from contextlib import contextmanager
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from discoverability import (
    ROOT, approved_core_pages, completed_inventory, metadata_value, normalize,
    project_path, read_csv, write_csv, write_json,
)

CONFIG = ROOT / "config/keyword-research/scoring_defaults.json"
METRICS = ("clicks", "impressions", "ctr", "avg_position")
OUTPUTS = {
    "research_queue": "url_id url core_page business_value_score page_priority_rank batch_number queue_status",
    "shortlisted_urls": "url_id url core_page page_type shortlisted exclusion_reason business_value_score clicks impressions ctr avg_position ranking_opportunity_score page_priority_score page_priority_rank page_score_coverage page_score_factors",
    "content_keywords": "url_id url keyword evidence",
    "gsc_keywords": "url_id url keyword clicks impressions ctr avg_position relevance selected selection_reason",
    "related_keywords": "seed keyword volume keyword_difficulty intent market",
    "competitor_rankings": "seed domain ranking_url keyword position competitor_type market",
    "primary_keyword_candidates": "url_id url keyword sources keyword_family keyword_target_score keyword_score_coverage keyword_score_factors eligible eligibility_reason rationale",
    "keyword_mapping": "url_id url page_type business_value_score clicks impressions ctr avg_position ranking_opportunity_score page_priority_score page_priority_rank page_score_coverage page_score_factors page_content content_keywords gsc_keywords keyword_family research_seed_keyword semrush_related_keywords competitors primary_keyword secondary_keywords keyword_target_score keyword_score_coverage keyword_score_factors keyword_selection_reason review_status",
}


def now():
    return datetime.now(timezone.utc)


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@contextmanager
def locked(root):
    root.mkdir(parents=True, exist_ok=True)
    with (root / ".lock").open("a+b") as stream:
        if stream.tell() == 0:
            stream.write(b"0")
            stream.flush()
        stream.seek(0)
        try:
            import msvcrt
        except ImportError:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        else:
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        yield


def pin(source, target, base):
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    return {"source": str(source.resolve()), "path": target.relative_to(base).as_posix(),
            "sha256": digest(target)}


def start(project, stage):
    filter_root = project / "data/discoverability-filter"
    if not (filter_root / "manifest.json").is_file():
        raise ValueError("Run Discoverability Filter first.")
    index = load(filter_root / "manifest.json")
    selected = index["latest_completed_run_id"]
    entry = next((row for row in index["runs"] if row["run_id"] == selected), None)
    if not entry or entry["status"] != "COMPLETED":
        raise ValueError("Run Discoverability Filter first.")
    folder = filter_root / Path(entry["directory"]).name
    run = load(folder / "run_manifest.json")
    if run["project"] != project.name or folder.name != selected:
        raise ValueError("Filter manifest disagrees with its registry.")
    raw_path, _ = completed_inventory(project, run["source_run_id"])
    if digest(raw_path) != run["source_inventory_sha256"]:
        raise ValueError("Filter upstream inventory checksum mismatch.")
    core_id, core = approved_core_pages(project)
    if run["core_pages_run_id"] != core_id or set(run["approved_core_pages"]) != set(core):
        raise ValueError("Rerun Discoverability Filter with the current approved Core Pages.")
    source = folder / "clean_url_inventory.csv"
    rows = list(read_csv(source, ("url",)))
    urls = {url for url, _ in rows}
    if (not rows or len(rows) != len(urls) or len(rows) != run["counts"]["include"]
            or any(row["filter_decision"] != "include" for _, row in rows)
            or not set(core) <= urls):
        raise ValueError("Invalid filtered inventory or missing core URLs.")
    sources = [pin(source, stage / "inputs/clean_url_inventory.csv", stage),
               pin(folder / "run_manifest.json", stage / "inputs/filter_manifest.json", stage),
               pin(CONFIG, stage / "inputs/scoring_defaults.json", stage)]
    if core_id:
        core_folder = project / "data/core-pages" / core_id
        for name in ("core_pages.csv", "run_manifest.json"):
            sources.append(pin(core_folder / name, stage / "inputs/core-pages" / name, stage))
    for name in ("context.md", "business.yaml"):
        sources.append(pin(project / name, stage / "inputs" / name, stage))
    return {"project": project.name, "website": metadata_value(project, "website"),
            "filter_run_id": selected, "core_pages_run_id": core_id,
            "discoverability_run_id": run["source_run_id"], "inputs": sources}


def number(value, low=0, high=math.inf):
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise ValueError("Expected a number, received a boolean.")
    result = float(value)
    if not math.isfinite(result) or not low <= result <= high:
        raise ValueError(f"Out-of-range value: {value}")
    return result


def metrics(row):
    return {key: number(row[key], 1 if key == "avg_position" else 0,
                        1 if key == "ctr" else math.inf) for key in METRICS}


def opportunity(position, config):
    if position is None:
        return None
    bands = config["position_opportunity"]
    return next(score for bound, score in zip([*bands["upper_bounds"], math.inf], bands["scores"])
                if position <= bound)


def scaled(value, maximum):
    if value is None:
        return None
    return 100 * math.log1p(value) / math.log1p(maximum) if maximum else 0


def score(factors, weights, required):
    if factors.keys() != weights.keys():
        raise ValueError("Factor and weight names differ.")
    weight = sum(weights[k] for k, v in factors.items() if v is not None)
    total = sum(weights.values())
    coverage = round(100 * weight / total, 8)
    if not weight or any(factors[k] is None for k in required):
        return None, coverage
    return (sum(weights[k] * v for k, v in factors.items() if v is not None) / weight,
            coverage)


def term(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Expected a nonempty keyword.")
    return " ".join(value.casefold().split())


def saved_gsc(metadata_path, kind, website, revision, evidence, index=None):
    if metadata_path is None:
        return {}, None
    meta = load(metadata_path)
    if meta.get("probe"):
        raise ValueError("Probe exports verify access only. Collect a full report for research.")
    dimensions = meta.get("dimensions") or [meta["dimension"]]
    if set(dimensions) != ({"page", "query"} if kind == "query" else {"page"}):
        raise ValueError(f"GSC {kind} dimensions mismatch.")
    if meta["property"] not in {website, "sc-domain:" + website.split("/")[2]}:
        raise ValueError("GSC property does not match the business.")
    if date.fromisoformat(meta["start_date"]) > date.fromisoformat(meta["end_date"]):
        raise ValueError("GSC date range is reversed.")
    if not meta["search_type"]:
        raise ValueError("GSC metadata needs a search type.")
    raw = metadata_path.parent / Path(meta["raw_file"]).name
    folder = revision / "raw/gsc" / kind
    if index is not None:
        folder /= f"{index:03}"
    evidence.extend([pin(metadata_path, folder / "metadata.json", revision),
                     pin(raw, folder / raw.name, revision)])
    for extra in sorted(metadata_path.parent.glob("raw/*.json")):
        evidence.append(pin(extra, folder / "raw" / extra.name, revision))
    usage = metadata_path.parent / "usage.json"
    if usage.is_file():
        evidence.append(pin(usage, folder / "usage.json", revision))
    rows = {}
    for url, row in read_csv(folder / raw.name, ("url",)):
        # Search Analytics can report jump links as separate rows.
        original_url = row["url"].strip()
        if "#" in original_url:
            url += "#" + original_url.split("#", 1)[1]
        key = (url, term(row["query"])) if kind == "query" else url
        if key in rows:
            raise ValueError(f"Duplicate GSC evidence key: {key}")
        rows[key] = {**metrics(row), **({"keyword": row["query"]} if kind == "query" else {})}
    if "api_rows" in meta and meta["api_rows"] != len(rows):
        raise ValueError(f"GSC {kind} row count differs from its metadata.")
    return rows, {k: meta.get(k) for k in ("property", "start_date", "end_date",
                                           "search_type", "country", "device", "data_state")}


def export(path, name, rows):
    fields = OUTPUTS[name].split()
    write_csv(path / (name + ".csv"), fields, [
        {k: json.dumps(row[k], ensure_ascii=False) if isinstance(row.get(k), (list, dict))
         else row.get(k) for k in fields} for row in rows
    ])


def unique_records(records, fields):
    keys = set()
    for row in records:
        key = tuple(row[k] for k in fields)
        if key in keys:
            raise ValueError(f"Duplicate evidence key: {key}")
        keys.add(key)
    return records


def semrush_rows(bundle, market):
    related, competitors = [], []
    for raw in bundle.get("related_keywords", []):
        row = {k: raw[k] for k in OUTPUTS["related_keywords"].split()}
        if row["market"] != market or not market:
            raise ValueError("Semrush keyword market mismatch.")
        row.update(seed=term(row["seed"]), volume=number(row["volume"]),
                   keyword_difficulty=number(row["keyword_difficulty"], 0, 100))
        term(row["keyword"])
        related.append(row)
    for raw in bundle.get("competitor_rankings", []):
        row = {k: raw[k] for k in OUTPUTS["competitor_rankings"].split()}
        ranking_url = normalize(row["ranking_url"])
        if (row["market"] != market or not market
                or urlsplit(ranking_url).hostname.removeprefix("www.")
                != row["domain"].strip().lower().removeprefix("www.")
                or row["competitor_type"] not in {"direct", "directory", "publisher", "other"}
                or number(row["position"], 1) is None):
            raise ValueError("Invalid Semrush competitor evidence.")
        term(row["keyword"])
        row.update(seed=term(row["seed"]), ranking_url=ranking_url,
                   position=number(row["position"], 1))
        competitors.append(row)
    unique_records(related, ("seed", "keyword"))
    unique_records(competitors, ("seed", "keyword", "domain", "ranking_url", "position"))
    competitors.sort(key=lambda row: (row["position"], row["domain"], row["ranking_url"]))
    return related, competitors


def read_keyword_magic(path, seed, market):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        columns = set(reader.fieldnames or [])
        difficulty = next((name for name in ("Keyword Difficulty", "KD %") if name in columns), None)
        if not {"Keyword", "Intent", "Volume"} <= columns or difficulty is None:
            raise ValueError(f"Keyword Magic CSV needs Keyword, Intent, Volume and difficulty: {path.name}")
        for row in reader:
            if not row["Keyword"].strip():
                continue
            yield {
                "seed": seed, "market": market, "keyword": row["Keyword"],
                "intent": None if row["Intent"].strip().lower() in {"", "n/a"} else row["Intent"].strip(),
                "volume": semrush_number(row["Volume"]),
                "keyword_difficulty": semrush_number(row[difficulty]),
            }


def read_serp_urls(path, seed, keyword, market, competitor_types):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not {"Position", "Type", "Domain", "URL"} <= set(reader.fieldnames or []):
            raise ValueError(f"SERP CSV needs Position, Type, Domain and URL: {path.name}")
        for row in reader:
            if row["Type"].strip().casefold() == "organic":
                domain = row["Domain"].strip().lower()
                yield {
                    "seed": seed, "keyword": keyword, "market": market, "domain": domain,
                    "position": row["Position"], "ranking_url": row["URL"],
                    "competitor_type": competitor_types.get(domain.removeprefix("www."), "other"),
                }


def semrush_number(value):
    value = value.strip().lower()
    return None if value in {"", "n/a", "-", "—"} else number(value.replace(",", "").rstrip("%"))


def rank_pages(inventory, core, approvals, pages, config):
    shortlist = []
    for url_id, url in enumerate(sorted(inventory), 1):
        decision = approvals.get(url, {})
        chosen = decision.get("shortlisted", url in core)
        if url in core and chosen is False:
            raise ValueError(f"Approved Core Pages must stay in scope: {url}")
        value = number(decision.get("business_value"), 0, 100)
        if decision.get("shortlisted") is False and not decision.get("reason"):
            raise ValueError(f"Excluding a URL requires a reason: {url}")
        shortlist.append({
            "url_id": url_id, "url": url, "core_page": url in core, "shortlisted": chosen,
            "page_type": decision.get("page_type") or core.get(url, {}).get("page_type"),
            "exclusion_reason": None if chosen else decision.get("reason", "outside_default_core_scope"),
            "business_value_score": value, **dict.fromkeys(METRICS), **pages.get(url, {}),
        })
    chosen = [row for row in shortlist if row["shortlisted"]]
    caps = {key: max((row[key] for row in chosen if row[key] is not None), default=0)
            for key in ("impressions", "clicks")}
    for row in chosen:
        position = opportunity(row["avg_position"], config)
        factors = {"business_value": row["business_value_score"],
                   "ranking_opportunity": position,
                   **{key: scaled(row[key], maximum) for key, maximum in caps.items()}}
        pps, coverage = score(factors, config["page_priority_score"]["weights"],
                              config["missing_data_policy"]["mandatory_page_factors"])
        row.update(ranking_opportunity_score=position, page_score_factors=factors,
                   page_priority_score=pps, page_score_coverage=coverage)
    ranked = sorted((row for row in chosen if row["page_priority_score"] is not None),
                    key=lambda row: (-row["page_priority_score"], -row["business_value_score"],
                                     row["url_id"]))
    for rank, row in enumerate(ranked, 1):
        row["page_priority_rank"] = rank
    return shortlist


def candidate_rows(key, terms, judgments, queries, related, config, content):
    model = config["keyword_target_score"]
    thresholds = model["eligibility_thresholds"]
    candidates = []
    for keyword, sources in sorted(terms.items()):
        judgment = judgments.get(keyword, {})
        relevance = number(judgment.get("business_relevance"), 0, 100)
        intent = number(judgment.get("search_intent_alignment"), 0, 100)
        compatible = all(judgment.get(name) is True for name in
                         ("geographic_compatible", "service_compatible"))
        eligible = (relevance is not None and intent is not None
                    and relevance >= thresholds["minimum_business_relevance"]
                    and intent >= thresholds["minimum_search_intent_alignment"] and compatible
                    and bool(judgment.get("rationale")))
        kd = related.get(keyword, {}).get("keyword_difficulty")
        factors = {
            "business_relevance": relevance, "search_intent_alignment": intent,
            "search_demand": related.get(keyword, {}).get("volume"),
            "ranking_feasibility": 100 - kd if kd is not None else None,
            "gsc_ranking_opportunity": opportunity(queries.get(keyword, {}).get("avg_position"), config),
            "content_alignment": number(judgment.get("content_alignment"), 0, 100) if content else None,
        }
        candidates.append({
            **key, "keyword": keyword, "sources": sorted(sources), "eligible": eligible,
            "eligibility_reason": "passed" if eligible else "mandatory_judgment_or_gate_not_met",
            "rationale": judgment.get("rationale"), "keyword_family": judgment.get("keyword_family"),
            "keyword_score_factors": factors,
        })
    maximum = max((row["keyword_score_factors"]["search_demand"] or 0
                   for row in candidates if row["eligible"]), default=0)
    for row in candidates:
        factors = row["keyword_score_factors"]
        demand = factors["search_demand"]
        # Normalize against eligible demand only. Ineligible demand cannot affect rankings.
        factors["search_demand"] = scaled(min(demand, maximum), maximum) if demand is not None else None
        kts, coverage = score(factors, model["weights"],
                              config["missing_data_policy"]["mandatory_keyword_factors"])
        row.update(keyword_target_score=kts if row["eligible"] else None,
                   keyword_score_coverage=coverage)
    return sorted(candidates, key=lambda row: (
        -(row["keyword_target_score"] if row["keyword_target_score"] is not None else -1),
        -(row["keyword_score_factors"]["business_relevance"] or 0),
        -(row["keyword_score_factors"]["search_intent_alignment"] or 0), row["keyword"]))


def batch_plan(shortlist, review, config, previous):
    queue = sorted(shortlist, key=lambda row: (
        not row["core_page"], -(row["business_value_score"] or 0),
        row.get("page_priority_rank") or math.inf, row["url_id"]))
    remaining = {row["url"] for row in queue if row["core_page"] or row["shortlisted"]}
    core = {row["url"] for row in queue if row["core_page"]}
    default_size = config["research_limits"].get("default_batch_size", 10)
    batches = review.get("batches", [])
    if not isinstance(batches, list) or len(previous) > len(batches):
        raise ValueError("Keep the existing batch history in the cumulative review.")
    seen = {}
    for position, batch in enumerate(batches, 1):
        earlier = previous[position - 1] if position <= len(previous) else None
        urls = batch["urls"]
        size = batch.get("size", default_size)
        if (type(size) is not int or size < 1 or not urls or len(urls) > size
                or len(urls) != len(set(urls)) or not set(urls) <= remaining):
            raise ValueError(f"Invalid batch size or URL membership in batch {position}.")
        phase = "core" if core & remaining else "optional"
        expected = [row["url"] for row in queue if row["url"] in remaining
                    and (phase == "optional" or row["core_page"])][:size]
        if earlier:
            earlier_size = earlier.get("size", default_size)
            if earlier["urls"] != urls or earlier_size != size:
                raise ValueError(f"Batch {position} membership and size are pinned.")
        elif urls != expected:
            raise ValueError(f"Batch {position} must match the next {phase} queue slice.")
        if phase == "optional" and "size" not in batch:
            raise ValueError("Record the user's optional batch size.")
        if position < len(batches) and batch.get("reviewed") is not True:
            raise ValueError(f"Review batch {position} before opening another.")
        for url in urls:
            seen[url] = position
        remaining.difference_update(urls)
    stop = review.get("stop_reason")
    if stop and (core & remaining or not batches or batches[-1].get("reviewed") is not True):
        raise ValueError("Finish and review the core queue before recording a stop decision.")
    phase = "core" if core & remaining else "optional"
    candidates = [row["url"] for row in queue if row["url"] in remaining
                  and (phase == "optional" or row["core_page"])]
    next_size = review.get("next_batch_size", default_size if phase == "core" else None)
    if next_size is not None and (type(next_size) is not int or next_size < 1):
        raise ValueError("Next batch size must be a positive integer.")
    next_batch = [] if stop or not next_size or (
        batches and batches[-1].get("reviewed") is not True
    ) else candidates[:next_size]
    queue_rows = [{
        **row, "batch_number": seen.get(row["url"]),
        "queue_status": ("in_batch" if row["url"] in seen else
                         "queued" if row["url"] in remaining else "outside_shortlist"),
    } for row in queue]
    return queue_rows, seen, {
        "batches": batches, "next_phase": phase, "next_default_batch": next_batch,
        "remaining_core": len(core & remaining), "remaining_optional": len(remaining - core),
        "stop_reason": stop,
    }


def build(revision, pinned, manifest, review_path, page_meta, query_meta):
    config = load(pinned / "scoring_defaults.json")
    inventory = dict(read_csv(pinned / "clean_url_inventory.csv", ("url",)))
    core_file = pinned / "core-pages/core_pages.csv"
    core = {url: row for url, row in read_csv(core_file, ("url",))
            if row["decision"] == "core"} if core_file.exists() else {}
    outputs = {name: [] for name in OUTPUTS}
    evidence = []
    page_data, page_scope = saved_gsc(page_meta, "page", manifest["website"], revision, evidence)
    query_data, query_scope = {}, None
    for index, path in enumerate(query_meta, 1):
        rows, scope = saved_gsc(path, "query", manifest["website"], revision, evidence, index)
        if query_scope is not None and query_scope != scope:
            raise ValueError("GSC batch query reports must use the same reporting scope.")
        query_scope = scope
        for key, row in rows.items():
            if key in query_data and query_data[key] != row:
                raise ValueError(f"Conflicting GSC query evidence for {key}.")
            query_data[key] = row
    if page_scope and query_scope and any(
        page_scope[k] != query_scope[k] for k in ("property", "start_date", "end_date", "search_type")
    ):
        raise ValueError("GSC page and query reporting periods/properties differ.")
    review = load(review_path) if review_path else {}
    if review_path:
        evidence.append(pin(review_path, revision / "raw/review.json", revision))
    decisions = review.get("urls", {})
    if set(decisions) - inventory.keys():
        raise ValueError("Review contains URLs outside the filtered inventory.")
    market = review.get("market")
    terms = list(review.get("related_keywords", []))
    rankings = list(review.get("competitor_rankings", []))
    for index, raw in enumerate(review.get("semrush_exports", []), 1):
        path = (review_path.parent / (raw["path"] if isinstance(raw, dict) else raw)).resolve()
        saved = revision / "raw/semrush" / f"{index:03}_{path.name}"
        evidence.append(pin(path, saved, revision))
        if isinstance(raw, dict):
            if raw["format"] == "keyword_magic_csv":
                terms.extend(read_keyword_magic(saved, raw["seed"], raw["market"]))
            elif raw["format"] == "serp_urls_csv":
                rankings.extend(read_serp_urls(saved, raw["seed"], raw["keyword"], raw["market"],
                                               raw.get("competitor_types", {})))
            else:
                raise ValueError("Unknown Semrush export format.")
    related, competitors = semrush_rows({"related_keywords": terms, "competitor_rankings": rankings},
                                       market)
    outputs["related_keywords"] = related
    outputs["competitor_rankings"] = competitors
    shortlist = rank_pages(inventory, core, decisions, page_data, config)
    outputs["shortlisted_urls"] = shortlist
    queue, membership, batch_state = batch_plan(shortlist, review, config,
                                                manifest.get("batch_state", {}).get("batches", []))
    outputs["research_queue"] = queue
    if any(row.get("research_approved") is True and url not in membership for url, row in decisions.items()):
        raise ValueError("Assign approved research URLs to a batch before mapping.")
    queries_by_url = defaultdict(dict)
    for (url, keyword), row in query_data.items():
        queries_by_url[url][keyword] = row
    for row in shortlist:
        url = row["url"]
        key = {"url_id": row["url_id"], "url": url}
        decision = decisions.get(url, {})
        relevance = decision.get("query_relevance", {})
        page_queries = queries_by_url[url]
        unknown = set(relevance) - page_queries.keys()
        if unknown:
            raise ValueError(f"GSC query reviews have no matching evidence for {url}: {sorted(unknown)}")
        ranked = sorted(page_queries.items(), key=lambda item: (
            -(number(relevance.get(item[0]), 0, 100) or 0),
            -(item[1]["impressions"] or 0), -(item[1]["clicks"] or 0),
            item[1]["avg_position"] or math.inf, item[0]))
        limit = config["research_limits"]["gsc_queries_per_url"]
        relevant = [kw for kw, _ in ranked if (number(relevance.get(kw), 0, 100) or 0) > 0]
        selected = set(relevant[:limit])
        query_rows = [{**metric, **key, "relevance": relevance.get(keyword),
                       "selected": keyword in selected,
                       "selection_reason": ("selected" if keyword in selected else
                                            "outside_limit_or_unreviewed_or_irrelevant")}
                      for keyword, metric in ranked]
        outputs["gsc_keywords"].extend(query_rows)
        if not row["shortlisted"]:
            if decision.get("research_approved"):
                raise ValueError(f"Research approval requires shortlist membership: {url}")
            continue
        terms = defaultdict(set)
        for keyword in selected:
            terms[keyword].add("gsc")
        content = None
        content_rows = decision.get("content_keywords", [])
        if decision.get("page_content"):
            from keyword_content import snapshot_content
            content, record = snapshot_content(
                review_path.parent, revision, row["url_id"], decision["page_content"], pin)
            evidence.append(record)
        if content_rows and (not content or content["fetch_status"] != "success"):
            raise ValueError(f"Content candidates require successful saved content: {url}")
        limits = config["research_limits"]
        if content_rows and not (limits["content_keywords_per_url_min"]
                                 <= len({term(k) for k in content_rows})
                                 == len(content_rows) <= limits["content_keywords_per_url_max"]):
            raise ValueError(f"Provide 3 to 10 distinct content candidates for {url}.")
        for keyword in content_rows:
            terms[term(keyword)].add("content")
            outputs["content_keywords"].append({**key, "keyword": keyword,
                                                "evidence": content["evidence_path"]})
        seed = term(decision["seed"]) if decision.get("seed") else None
        if seed:
            terms[seed].add("seed")
        page_related = {term(record["keyword"]): record for record in related if record["seed"] == seed}
        for keyword in page_related:
            terms[keyword].add("semrush")
        candidates = candidate_rows(key, terms, decision.get("judgments", {}), page_queries,
                                    page_related, config, content and content["fetch_status"] == "success")
        outputs["primary_keyword_candidates"].extend(candidates)
        if not decision.get("research_approved"):
            continue
        eligible = {item["keyword"]: item for item in candidates if item["eligible"]}
        primary = term(decision["primary"]) if decision.get("primary") else None
        secondary = [term(word) for word in decision.get("secondary", [])]
        if primary and primary not in eligible:
            raise ValueError(f"Primary is ineligible for {url}: {primary}")
        if secondary and (not primary or primary in secondary or len(set(secondary)) != len(secondary)
                          or not set(secondary) <= eligible.keys()):
            raise ValueError(f"Invalid secondary targets for {url}.")
        ranked_primary = next(iter(eligible), None)
        if primary and primary != ranked_primary and not decision.get("override_reason"):
            raise ValueError(f"Overriding the highest KTS requires a reason: {url}")
        target = eligible.get(primary, {})
        serp = [item for item in competitors if item["seed"] == seed
                and term(item["keyword"]) == primary]
        serp = list({item["domain"]: item for item in reversed(serp)}.values())
        serp.sort(key=lambda item: (item["position"], item["domain"]))
        serp = serp[:config["research_limits"]["competitors_per_seed"]]
        competitor_reviewed = bool(serp) or bool(decision.get("no_relevant_competitor_reason"))
        complete = all((
            primary, decision.get("mapping_approved") is True, decision.get("seed_approved") is True, seed,
            row["page_priority_score"] is not None, row["page_type"], market, content_rows,
            bool(content and content["fetch_status"] == "success"), query_scope, page_scope,
            page_related, competitor_reviewed, review.get("semrush_exports"), target.get("keyword_family"),
            all(keyword in relevance for keyword in page_queries),
        ))
        reason = decision.get("override_reason") or target.get("rationale")
        outputs["keyword_mapping"].append({
            **row, "page_content": content, "content_keywords": content_rows or None,
            "gsc_keywords": [metric for keyword, metric in ranked if keyword in selected]
            if query_scope and all(keyword in relevance for keyword in page_queries) else None,
            "keyword_family": target.get("keyword_family"), "research_seed_keyword": seed,
            "semrush_related_keywords": list(page_related.values()) or None,
            "competitors": serp if competitor_reviewed else None, "primary_keyword": primary,
            "secondary_keywords": secondary if primary else None,
            **{k: target.get(k) for k in ("keyword_target_score", "keyword_score_coverage",
                                         "keyword_score_factors")},
            "keyword_selection_reason": reason, "review_status": "approved" if complete else "unresolved",
        })
    # Keep query evidence outside candidate scope in the flat export and original snapshot.
    outputs["gsc_keywords"].extend({**row, "url": url, "selected": False,
                                    "selection_reason": "outside_filtered_inventory"}
                                   for (url, _), row in query_data.items() if url not in inventory)
    mappings = outputs["keyword_mapping"]
    blockers = [name for name, passed in {
        "approved shortlist and page values": review.get("shortlist_approved") is True and all(
            row["page_priority_score"] is not None for row in shortlist if row["shortlisted"]),
        "approved research scope and budget": review.get("scope_approved") is True and review.get("budget"),
        "approved final mapping and evidence": mappings
        and {row["url"] for row in mappings} == membership.keys()
        and all(row["review_status"] == "approved" for row in mappings),
        "core batch and stop review": batch_state["stop_reason"],
        "historical evidence authorization": not (page_meta or query_meta or evidence)
        or review.get("saved_evidence_approved") is True,
    }.items() if not passed]
    counts = {"filter_urls": len(inventory), "core_urls": len(core),
              "shortlisted": sum(row["shortlisted"] for row in shortlist),
              "ranked": sum(row.get("page_priority_rank") is not None for row in shortlist),
              **{name: len(rows) for name, rows in outputs.items() if name != "shortlisted_urls"}}
    for name, rows in outputs.items():
        export(revision, name, rows)
    summary = ["# Keyword research", "", *[f"- {key.replace('_', ' ')} — {count}"
                                           for key, count in counts.items()]]
    if blockers:
        summary.extend(["", "## Pending", "", *[f"- {item}" for item in blockers]])
    summary.extend(["", "## Mappings", "", *[
        f"- {row['url']} — {row['primary_keyword'] or 'unresolved'} ({row['review_status']})"
        for row in mappings]])
    (revision / "keyword_research_summary.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
    return {"status": "PARTIAL" if blockers else "COMPLETED", "counts": counts,
            "batch_state": batch_state,
            "evidence": evidence, "gsc_scope": {"page": page_scope, "query": query_scope},
            "market": market, "language": review.get("language"), "budget": review.get("budget"),
            "limitations": review.get("limitations", []), "waiting_for": blockers,
            "scoring_version": config["model_version"],
            "checkpoints": {key: review.get(key) for key in (
                "shortlist_approved", "scope_approved", "saved_evidence_approved")},
            "outputs": {file.name: digest(file) for file in revision.iterdir() if file.is_file()}}


def registry(root):
    runs = [load(path) for path in sorted(root.glob("*_keyword_research_*/run_manifest.json"))]
    latest = next((run["run_id"] for run in reversed(runs) if run["status"] == "COMPLETED"), None)
    write_json(root / "manifest.json", {
        "schema_version": 1, "latest_completed_run_id": latest,
        "runs": [{k: run[k] for k in ("run_id", "status", "created_at", "updated_at", "counts",
                                      "current_revision", "filter_run_id", "core_pages_run_id")}
                 for run in runs],
    })
    return runs


def execute(args, project):
    root = project / "data/keyword-research"
    with locked(root):
        runs = registry(root)
        pending = next((run for run in runs if run["status"] == "PARTIAL"), None)
        if args.cancel:
            if not pending or pending["run_id"] != args.cancel:
                raise ValueError("Select the unresolved run to cancel.")
            pending.update(status="CANCELLED", updated_at=now().isoformat())
            write_json(root / args.cancel / "run_manifest.json", pending)
            registry(root)
            return pending
        if args.resume and (not pending or pending["run_id"] != args.resume):
            raise ValueError("Select the unresolved run to resume.")
        if pending and not args.resume:
            raise ValueError(f"Resume or cancel unresolved run {pending['run_id']}.")
        created = now()
        page_meta, query_meta = args.gsc_pages, list(args.gsc_queries or [])
        with TemporaryDirectory(prefix=".keyword-stage-", dir=root) as temp:
            stage = Path(temp)
            if args.resume:
                manifest = pending
                run_dir = root / manifest["run_id"]
                pinned = run_dir / "inputs"
                for record in manifest["inputs"]:
                    if digest(run_dir / record["path"]) != record["sha256"]:
                        raise ValueError("Pinned input checksum mismatch.")
                previous = run_dir / manifest["current_revision"]
                for record in manifest["evidence"]:
                    if record["path"].startswith("raw/gsc/"):
                        if digest(previous / record["path"]) != record["sha256"]:
                            raise ValueError("Saved GSC evidence checksum mismatch.")
                saved_pages = previous / "raw/gsc/page/metadata.json"
                if page_meta is None and saved_pages.is_file():
                    page_meta = saved_pages
                query_folder = previous / "raw/gsc/query"
                earlier_queries = sorted(query_folder.glob("*/metadata.json"))
                legacy = query_folder / "metadata.json"
                if legacy.is_file():
                    earlier_queries.insert(0, legacy)
                query_meta = [*earlier_queries, *query_meta]
            else:
                pinned = stage / "inputs"
                manifest = start(project, stage)
                used = [int(run["run_id"].split("_")[0]) for run in runs]
                run_id = f"{max(used, default=0)+1:03}_keyword_research_{created:%Y%m%dT%H%M%S%fZ}"
                manifest.update(schema_version=1, run_id=run_id, created_at=created.isoformat())
                run_dir = root / run_id
            revision_name = f"revision_{created:%Y%m%dT%H%M%S%fZ}"
            revision = stage / revision_name
            revision.mkdir()
            details = build(revision, pinned, manifest, args.review, page_meta, query_meta)
            history = manifest.get("revisions", [])
            manifest.update(details, updated_at=now().isoformat(), current_revision=revision_name)
            manifest["revisions"] = [*history, {"directory": revision_name, **details}]
            if args.resume:
                revision.rename(run_dir / revision_name)
                write_json(run_dir / "run_manifest.json", manifest)
            else:
                write_json(stage / "run_manifest.json", manifest)
                stage.rename(run_dir)
            registry(root)
            return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", help="Project folder, business name, or website")
    parser.add_argument("--gsc-pages", type=Path, help="Saved page report metadata.json")
    parser.add_argument("--gsc-queries", action="append", type=Path,
                        help="Additional saved query/page report metadata.json (repeatable)")
    parser.add_argument("--review", type=Path, help="Local evidence and user decision bundle")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--resume", help="Resume a partial run using its pinned inputs")
    action.add_argument("--cancel", help="Cancel a partial run while retaining its evidence")
    args = parser.parse_args()
    if args.resume and args.review is None:
        parser.error("--resume requires the current --review decision bundle")
    try:
        result = execute(args, project_path(args.project))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f"{exc}\n")
    print(json.dumps({key: result.get(key) for key in
                      ("run_id", "status", "current_revision", "counts", "waiting_for",
                       "batch_state")}, indent=2))


if __name__ == "__main__":
    main()
