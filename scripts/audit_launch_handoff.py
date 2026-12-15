#!/usr/bin/env python3
"""Verify release-week handoff, not new-film canon or live deployment."""
import json
from pathlib import Path
from html.parser import HTMLParser
import xml.etree.ElementTree as ET

root = Path("docs")
record = json.loads(Path("audit/phase-v-01-04-launch.json").read_text())
evidence = json.loads(Path("audit/phase-iv-02-doomsday-evidence.json").read_text())
assert {x["target"] for x in record["integration"]} == {x["id"] for x in evidence["targets"]}
sitemap = {e.text for e in ET.parse(root / "sitemap.xml").getroot().iter() if e.tag.split("}")[-1] == "loc"}
routes = {r for item in record["integration"] for r in item["routes"]}
for route in routes:
    assert (root / route.strip("/") / "index.html").is_file(), route
    assert "https://nexustimeline.com" + route in sitemap, route
calendar = (root / "release-calendar/index.html").read_text()
updates = (root / "updates/index.html").read_text()
assert "<small>Saudi Arabia</small><strong>16 DEC</strong>" in calendar
assert record["sources"][1]["url"] in calendar
assert record["sources"][0]["url"] in updates
out = Path("audit-results")
out.mkdir(exist_ok=True)
report = {"integration_targets": len(record["integration"]), "unique_routes": len(routes), "source_records": len(record["sources"]), "scope": "Static handoff checks; live deployment and screen verification separate."}
(out / "phase-v-launch.json").write_text(json.dumps(report, indent=2)+"\n")
print("PHASE V LAUNCH HANDOFF", json.dumps(report))
