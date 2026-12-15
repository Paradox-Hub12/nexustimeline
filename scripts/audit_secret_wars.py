#!/usr/bin/env python3
"""Check the pre-release Secret Wars evidence hub and internal routes."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
from collections import Counter
import json
from screen_evidence import validate_claim

root = Path("docs")
ledger = json.loads(Path("audit/phase-iv-07-secret-wars.json").read_text())
class Page(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.ids = Counter()
        self.links = []
        self.main = False
        self.feed(path.read_text(encoding="utf-8"))
        self.close()
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "main": self.main = True
        if a.get("id"): self.ids[a["id"]] += 1
        if tag == "a" and self.main and a.get("href"): self.links.append(a["href"])
    def handle_endtag(self, tag):
        if tag == "main": self.main = False

path = root / "movies/avengers-secret-wars/index.html"
page = Page(path)
for section in ledger["sections"]:
    assert page.ids[section] == 1, section
for claim in ledger["approved_new_film_screen_claims"]:
    validate_claim(claim, root)
    assert claim["verification_status"] == "verified_screen_event", claim
assert isinstance(ledger["pending"], list) and len(set(ledger["pending"])) == len(ledger["pending"])
assert all(s["supports"] and s["access"] for s in ledger["sources"])
for source in ledger["sources"]:
    assert source["url"] in page.links, source["url"]
checked = 0
for link in set(page.links):
    u = urlsplit(link)
    if u.netloc or not u.path.startswith("/"): continue
    target = root / u.path.lstrip("/")
    if u.path.endswith("/"): target = target / "index.html"
    assert target.is_file(), link
    if u.fragment and target.suffix == ".html":
        assert Page(target).ids[u.fragment] == 1, link
    checked += 1
s = path.read_text(encoding="utf-8")
assert "Before it in story order" not in s and "Next in story order" not in s
assert "Comic continuity only" in s and "Not official prerequisites" in s
assert "/movies/avengers-secret-wars/#after-doomsday" in Page(root / "movies/avengers-doomsday/index.html").links
out = Path("audit-results")
out.mkdir(exist_ok=True)
report = {"sections": len(ledger["sections"]), "source_records": len(ledger["sources"]), "internal_links_checked": checked, "pending_claim_categories": len(ledger["pending"]), "scope": "Static consistency checks, not independent factual or browser certification."}
(out / "phase-iv-07-secret-wars.json").write_text(json.dumps(report, indent=2)+"\n")
print("PHASE IV-07", json.dumps(report))
