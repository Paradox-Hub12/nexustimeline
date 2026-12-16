#!/usr/bin/env python3
"""Release-period metadata, evidence discoverability and spoiler boundary checks."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import json
from urllib.parse import urlsplit
from audit_seo_growth import Page as SeoPage
from screen_evidence import validate_claim

ROOT = Path("docs")
REG = Path("audit/phase-viii-07-08-growth-quality.json")
EVIDENCE = Path("audit/phase-iv-02-doomsday-evidence.json")
FILM = "/movies/avengers-doomsday/"
GUIDE = "/avengers-doomsday-guide/"
CREDITS = "/doomsday-post-credit-scenes/"
def raw(route):
    return (ROOT / route.strip("/") / "index.html").read_text(encoding="utf-8")

class Links(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.hrefs = set()
        self.ids = Counter()
        self.feed(text)
        self.close()
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids[a["id"]] += 1
        if tag == "a" and a.get("href"):
            self.hrefs.add(a["href"])

def main():
    reg = json.loads(REG.read_text())
    evidence = json.loads(EVIDENCE.read_text())
    for row in reg["metadata"]:
        p = SeoPage(raw(row["route"]))
        assert "".join(p.title).strip() == p.meta["og:title"] == row["title"], row["route"]
        assert p.meta["description"] == p.meta["og:description"] == row["description"], row["route"]
        assert p.canon == ["https://nexustimeline.com" + row["route"]], row["route"]
    guide = Links(raw(GUIDE))
    assert guide.ids["release-reading-paths"] == 1
    for link in reg["release_links"]:
        assert link in guide.hrefs, link
        u = urlsplit(link)
        assert Links(raw(u.path)).ids[u.fragment] == 1, link
    film = raw(FILM)
    marker = '<div data-nosnippet><details class="open-archive-section" id="reported-opening-story">'
    assert film.count(marker) == 1
    start = film.index(marker)
    end = film.index("</details></div>", start)
    gated = film[start:end]
    assert gated.count('data-story-topic=') == 4
    assert 'data-story-filter' in gated
    source_urls = {s["url"] for s in evidence["sources"]}
    assert len(source_urls) == len(evidence["sources"]), "Duplicate source URL"
    claims = 0
    for target in evidence["targets"]:
        for claim in target["claims"]:
            validate_claim(claim, ROOT)
            urls = set(claim["source_urls"])
            assert urls <= source_urls, (target["id"], urls-source_urls)
            visible_sources = set()
            for route in claim["affected_routes"]:
                visible_sources.update(Links(raw(route)).hrefs)
            assert urls <= visible_sources, (target["id"], urls-visible_sources)
            claims += 1
    pending = [t["id"] for t in evidence["targets"] if t["status"] == "pending_screen_verification"]
    out = Path("audit-results")
    out.mkdir(exist_ok=True)
    report = {"metadata_pages": len(reg["metadata"]), "release_links": len(reg["release_links"]),
              "registered_claims_checked": claims, "pending_topics": pending,
              "spoiler_section_has_snippet_exclusion": True,
              "scope": "Static structural checks, not external source verification, indexing or full canon certification."}
    (out/"phase-viii-07-08-quality.json").write_text(json.dumps(report, indent=2)+"\n")
    print("PHASE VIII RELEASE QUALITY", json.dumps(report))
if __name__ == "__main__":
    main()
