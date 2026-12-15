#!/usr/bin/env python3
"""Match encyclopedia enrichment sections to registers; not factual or external-link certification."""
from pathlib import Path
from collections import Counter
from html.parser import HTMLParser
from urllib.parse import urlsplit
import json
ROOT=Path("docs")
class Page(HTMLParser):
    def __init__(self,path):
        super().__init__(convert_charrefs=True)
        self.ids=Counter();self.sections=[];self.links=[]
        self.feed(path.read_text(encoding="utf-8"));self.close()
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if a.get("id"):self.ids[a["id"]]+=1
        if tag=="section":self.sections.append(a.get("id"))
        if tag=="a" and "encyclopedia-context" in self.sections and a.get("href"):self.links.append(a["href"])
    def handle_endtag(self,tag):
        if tag=="section" and self.sections:self.sections.pop()
def run():
    records={}
    for f in sorted(Path("audit").glob("phase-iv-04*-encyclopedia.json")):
        d=json.loads(f.read_text(encoding="utf-8"));refs={s["id"]:s["url"] for s in d["sources"]}
        for row in d["entries"]:
            p=ROOT/row["id"]/"index.html"
            assert p not in records,(p,"duplicate register")
            records[p]=(row,refs,d["batch"])
    counts=Counter();sources=set()
    pages={p:Page(p) for folder in ("encyclopedia","places") for p in (ROOT/folder).rglob("index.html")}
    actual={p for p,pg in pages.items() if pg.ids["encyclopedia-context"]}
    assert actual==set(records),{"missing":[str(x) for x in set(records)-actual],"unregistered":[str(x) for x in actual-set(records)]}
    for p,(row,refs,batch) in records.items():
        page=pages[p];assert page.ids["encyclopedia-context"]==page.ids["encyclopedia-context-title"]==1,p
        internal=[];external=[]
        for href in page.links:
            u=urlsplit(href)
            if u.scheme or u.netloc:
                assert u.scheme=="https" and u.netloc,(p,href)
                external.append(href);sources.add(href)
            else:
                assert u.path.startswith("/") and ".." not in u.path.split("/"),(p,href)
                assert (ROOT/u.path.strip("/")/"index.html").is_file(),(p,href)
                internal.append(href)
        assert Counter(internal)==Counter("/"+x for x in row["links"]),(p,"link inventory differs")
        assert Counter(external)==Counter(refs[x] for x in row["sources"]),(p,"reference inventory differs")
        counts[batch]+=1;counts["internal_links"]+=len(internal);counts["external_reference_links"]+=len(external)
    for b in ("IV-04A","IV-04B","IV-04C","IV-04D","IV-04E","IV-04F","IV-04G"):assert counts[b]==4,counts
    report={"registered_dossiers":len(records),**dict(counts),"distinct_reference_urls":len(sources),"scope":"Static route, markup and source-URL inventory checks only; external reachability and claim accuracy are not certified."}
    out=Path("audit-results");out.mkdir(exist_ok=True)
    (out/"encyclopedia-context-quality.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print("ENCYCLOPEDIA CONTEXT QUALITY",json.dumps(report))
if __name__=="__main__":run()
