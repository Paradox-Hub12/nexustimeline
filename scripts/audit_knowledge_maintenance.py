#!/usr/bin/env python3
"""Generate review queues and enforce registered release-date consistency.
No network requests, no automated claim promotion or publication."""
import argparse, json, re
from collections import defaultdict
from datetime import date, timedelta
from html import unescape
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path("docs")
POLICY = Path("audit/phase-iv-08-maintenance.json")

def read(path):
    return path.read_text(encoding="utf-8")

def parse_catalog(raw):
    prefix = "window.NEXUS_CATALOG="
    assert raw.startswith(prefix), "Catalog assignment missing"
    rows, _ = json.JSONDecoder().raw_decode(raw[len(prefix):].lstrip())
    assert len({r["path"] for r in rows}) == len(rows), "Duplicate catalog routes"
    return {r["path"]: r for r in rows}

def events(raw):
    raw = re.sub(r"\n[ \t]", "", raw.replace("\r\n", "\n"))
    result = defaultdict(list)
    for block in re.findall(r"BEGIN:VEVENT\n(.*?)\nEND:VEVENT", raw, re.S):
        row = dict(line.split(":", 1) for line in block.splitlines() if ":" in line)
        if "URL" in row: result[row["URL"]].append(row)
    return result

def date_text(d):
    return d.strftime("%b") + " " + str(d.day) + ", " + str(d.year)

def check_release(row, catalog, calendar, combined, root=ROOT):
    path, expected = row["path"], row["date"]
    d = date.fromisoformat(expected)
    assert row["region"] == "US", "Separate regional records required"
    assert catalog[path]["date"] == expected, (path, "catalog")
    html = read(root / path / "index.html")
    assert re.findall(r'data-rel="([^"]+)"', html) == [expected], (path, "detail release marker")
    movie_dates = re.findall(r'"datePublished"\s*:\s*"([^"]+)"', html)
    assert movie_dates == [expected], (path, "structured release date")
    cards = [x for x in re.findall(r'<article class="release-card"[^>]*>.*?</article>', calendar, re.S)
             if 'href="/' + path + '"' in x]
    assert len(cards) == 1, (path, "release card count")
    card = cards[0]
    assert date_text(d) in card, (path, "calendar display date")
    assert 'data-evidence="' + row["evidence"] + '"' in card, (path, "calendar evidence")
    assert row["source"] in unescape(card), (path, "calendar source")
    url = "https://nexustimeline.com/" + path
    for label, entries in (("combined", combined), ("individual", events(read(root / row["calendar"])))):
        matches = entries[url]
        assert len(matches) == 1, (path, label, "calendar event count")
        assert matches[0]["DTSTART;VALUE=DATE"] == d.strftime("%Y%m%d"), (path, label, "calendar date")
        assert matches[0]["DTEND;VALUE=DATE"] == (d + timedelta(days=1)).strftime("%Y%m%d"), (path, label, "calendar end")
    for route in row["related_routes"]:
        assert (root / route.strip("/") / "index.html").is_file(), route
    assert Path(row["register"]).is_file(), row["register"]
    return {"path": path, "date": expected, "surfaces": ["catalog", "movie release marker", "movie structured data", "release card", "combined ICS", "individual ICS"]}

def review_queue(rows, today):
    queue = []
    for r in rows:
        reviewed, release = date.fromisoformat(r["last_reviewed"]), date.fromisoformat(r["date"])
        due = reviewed + timedelta(days=r["review_interval_days"])
        reasons = []
        if today >= due: reasons.append("source_review_due")
        if today >= release and reviewed <= release: reasons.append("release_passed_verify_status")
        if reasons: queue.append({"path": r["path"], "due": due.isoformat(), "reasons": reasons, "source": r["source"], "affected_routes": r["related_routes"], "register": r["register"]})
    return queue

def inventory(policy):
    files = sorted({p for pattern in policy["source_register_globs"] for p in Path().glob(pattern)})
    result = defaultdict(list)
    for p in files:
        record = json.loads(read(p))
        for s in record.get("sources", []):
            url = s["url"]
            assert urlsplit(url).scheme in ("http", "https") and urlsplit(url).netloc, (p, url)
            result[url].append({"register": str(p), "access": s.get("access", "not recorded"), "source_date": s.get("date"), "batch_date": record.get("as_of", record.get("date"))})
    return files, dict(sorted(result.items()))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    args = parser.parse_args()
    policy = json.loads(read(POLICY))
    catalog = parse_catalog(read(ROOT / "assets/catalog.js"))
    calendar = read(ROOT / "release-calendar/index.html")
    combined = events(read(ROOT / "calendar/marvel-releases.ics"))
    checks = [check_release(row, catalog, calendar, combined) for row in policy["releases"]]
    files, sources = inventory(policy)
    queue = review_queue(policy["releases"], args.as_of)
    report = {"as_of": args.as_of.isoformat(), "registered_releases": len(checks), "consistency_checks": checks, "source_registers": len(files), "unique_source_urls": len(sources), "review_queue": queue, "source_inventory": sources, "scope": "Static consistency and review scheduling only; external sources not fetched; no plot or release status promoted."}
    out = Path("audit-results")
    out.mkdir(exist_ok=True)
    (out / "phase-iv-08-maintenance.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    print("PHASE IV-08", json.dumps({k: report[k] for k in ("as_of","registered_releases","source_registers","unique_source_urls")}), "due:", len(queue))

if __name__ == "__main__":
    main()
