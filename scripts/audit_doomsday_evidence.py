#!/usr/bin/env python3
"""Check integration register and spoiler navigation; not a canon certification."""
from pathlib import Path
from html.parser import HTMLParser
import json
from screen_evidence import validate_claim
root=Path("docs")
data=json.loads(Path("audit/phase-iv-02-doomsday-evidence.json").read_text(encoding="utf-8"))
assert len({r["id"] for r in data["targets"]})==len(data["targets"])==9
for row in data["targets"]:
    assert row["status"] in ("pending_screen_verification", "reported_screen_detail", "verified_screen_event"), row
    if row["status"] == "pending_screen_verification":
        assert not row["claims"], row
    else:
        assert row["claims"], row
        for claim in row["claims"]: validate_claim(claim, root)
        assert any(c["verification_status"] == row["status"] for c in row["claims"]), row
    for route in row["routes"]:
        assert route.startswith("/") and ".." not in route.split("/")
        assert (root/route.strip("/")/"index.html").is_file(),route
class Page(HTMLParser):
    def __init__(self,path):
        super().__init__()
        self.ids=[];self.links=[]
        self.feed(path.read_text(encoding="utf-8"))
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if "id" in a:self.ids.append(a["id"])
        if tag=="a" and "href" in a:self.links.append(a["href"])
guide=Page(root/"avengers-doomsday-guide/index.html")
policy=Page(root/"editorial-standards/index.html")
assert guide.ids.count("doomsday-evidence-status")==1
assert policy.ids.count("screen-evidence-policy")==1
for href in ("#facts","#central","#after-viewing"):
    assert href in guide.links and guide.ids.count(href[1:])==1
assert "/editorial-standards/#screen-evidence-policy" in guide.links
for p in ("movies/avengers-doomsday","doctor-doom-explained"):
    assert "/avengers-doomsday-guide/#doomsday-evidence-status" in Page(root/p/"index.html").links
print("DOOMSDAY EVIDENCE READINESS",json.dumps({"pending_topics":sum(r["status"]=="pending_screen_verification" for r in data["targets"]),"recorded_screen_claims":sum(len(r["claims"]) for r in data["targets"]),"scope":"Structural evidence gate; not factual certification"}))
