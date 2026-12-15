#!/usr/bin/env python3
"""Phase III release checks for guided links and selected public inventory claims.
Structural consistency only: no claim of complete screen-canon verification."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, parse_qs, unquote
from collections import Counter
import json

ROOT = Path("docs")
SCOPES = {"visual-starts", "story-evidence-chain"}
class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.ids = Counter()
        self.links = []
        self.sections = []
        self.card_counts = Counter()
        self.main = False
        self.feed(text)
        self.close()
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids[a["id"]] += 1
        if tag == "main":
            self.main = True
        if tag == "section":
            self.sections.append(a.get("id"))
        if self.main and tag == "a":
            for c in a.get("class", "").split():
                self.card_counts[c] += 1
            if any(x in SCOPES for x in self.sections) and "href" in a:
                self.links.append(a["href"])
    def handle_endtag(self, tag):
        if tag == "section" and self.sections:
            self.sections.pop()
        if tag == "main":
            self.main = False

def load(name):
    return json.loads((ROOT / "assets" / name).read_text(encoding="utf-8"))
def route(p):
    name = p.relative_to(ROOT).as_posix()
    return "/" + (name[:-10] if name.endswith("index.html") else name)
def validate_link(href, source, pages, choices):
    u = urlsplit(href)
    if u.scheme or u.netloc:
        return False
    path = unquote(u.path) or source
    assert path in pages, (source, href, "missing target")
    if u.fragment:
        assert pages[path].ids[unquote(u.fragment)] == 1, (source, href, "missing or ambiguous target ID")
    q = parse_qs(u.query, keep_blank_values=True)
    if "entry" in q or "compare" in q:
        assert path in choices, (source, href, "unknown explorer")
        for k in ("entry", "compare"):
            if k in q:
                assert len(q[k]) == 1 and q[k][0] in choices[path], (source, href, "invalid selection")
    return True

def run():
    g = load("relationship-seed.json")
    j = load("nexus-journeys.json")
    a = load("nexus-events-atlas.json")
    choices = {"/relationship-explorer/": {n["id"] for n in g["nodes"]},
               "/character-journeys/": {n["id"] for n in j["characters"]},
               "/artifact-histories/": {n["id"] for n in j["artifacts"]},
               "/marvel-events/": {n["id"] for n in a["events"]},
               "/places/": {n["id"] for n in a["locations"]}}
    texts = {route(p): p.read_text(encoding="utf-8") for p in ROOT.rglob("*.html")}
    pages = {r: Page(t) for r,t in texts.items()}
    counts = Counter()
    for r, p in pages.items():
        for section in SCOPES:
            if p.ids[section]:
                assert p.ids[section] == 1, (r,section)
                counts[section] += 1
        for href in p.links:
            if validate_link(href,r,pages,choices):
                counts["internal_links"] += 1
            else:
                counts["external_reference_links_unchecked"] += 1
    assert counts["visual-starts"] == 8 and counts["story-evidence-chain"] == 11, counts
    assert counts["internal_links"] == 98, counts
    inventory = [
        ("/artifacts/", f'Compare {len(j["artifacts"])} selected object histories'),
        ("/artifacts/", f'{pages["/artifacts/"].card_counts["enc-card"]} selected object dossiers'),
        ("/encyclopedia/", f'{pages["/encyclopedia/"].card_counts["enc-card"]} dossiers'),
        ("/artifact-histories/", f'{len(j["artifacts"])} selected objects'),
        ("/character-journeys/", f'{len(j["characters"])} selected profiles'),
        ("/relationship-explorer/", f'{len(g["nodes"])} connected entries · {len(g["edges"])} registered links'),
        ("/marvel-events/", f'{len(a["events"])} selected historical events'),
        ("/places/", f'{pages["/places/"].card_counts["pcard"]} location dossiers plus six headquarters'),
    ]
    for r, expected in inventory:
        assert expected in texts[r], (r, expected)
    for row in a["locations"]:
        if row["id"] not in {"places/celestial-island/", "places/tva/", "places/witches-road/"}:
            continue
        assert row["summary"] in texts["/places/"], row["id"]
        assert row["inhabitants"] in texts["/" + row["id"]], row["id"]
    out=Path("audit-results")
    out.mkdir(exist_ok=True)
    report={"routes_parsed":len(pages), **dict(counts), "inventory_checks":len(inventory),
            "scope":"Static link and inventory checks; external references, factual canon and browser rendering require separate review."}
    (out/"phase-iii-release-quality.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print("PHASE III RELEASE QUALITY",json.dumps(report))

if __name__ == "__main__":
    run()
