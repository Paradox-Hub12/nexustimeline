#!/usr/bin/env python3
"""Inventory published pages, local payloads and contextual links.
Triage only: no claims about indexing, field performance or factual canon."""
import gzip, json, re, xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
from audit_character_archive import Page as MetadataPage
ROOT=Path("docs")
ORIGIN="https://nexustimeline.com"
class Scan(HTMLParser):
    def __init__(self,text):
        super().__init__(convert_charrefs=True)
        self.main=False;self.nav=0;self.links=[];self.assets=set();self.images=[];self.ids=Counter()
        self.feed(text);self.close()
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if a.get("id"):self.ids[a["id"]]+=1
        if tag=="main":self.main=True
        if tag=="nav":self.nav+=1
        if tag=="a" and self.main and not self.nav and a.get("href"):self.links.append(a["href"])
        if tag=="script" and a.get("src"):self.assets.add(a["src"])
        if tag=="link" and a.get("rel")=="stylesheet" and a.get("href"):self.assets.add(a["href"])
        if tag=="img":
            if a.get("src"):self.assets.add(a["src"])
            self.images.append(a)
    def handle_endtag(self,tag):
        if tag=="main":self.main=False
        if tag=="nav":self.nav=max(0,self.nav-1)
def selftest():
    p=Scan('<main><nav><a href="/nav/">Navigation</a></nav><a href="/story/">Story</a><img src="/a.svg" alt=""></main>')
    assert p.links==["/story/"] and p.images[0]["alt"]==""
    p=MetadataPage('<html><head><title>Real title</title></head><body><svg><title>SVG label</title></svg></body></html>')
    assert "".join(p.title_parts)=="Real title"
def main():
    selftest()
    urls=[e.text for e in ET.parse(ROOT/"sitemap.xml").getroot().iter() if e.tag.split("}")[-1]=="loc" and e.text]
    routes={urlsplit(u).path for u in urls}
    pages={};stats=[];incoming=defaultdict(set);edges=set();asset_sizes={};review=[]
    for route in sorted(routes):
        p=ROOT/route.strip("/")/"index.html"
        raw=p.read_text(encoding="utf-8")
        pg=Scan(raw);pages[route]=pg
        files=set()
        for src in pg.assets:
            u=urlsplit(urljoin(ORIGIN+route,src))
            if u.netloc!="nexustimeline.com":continue
            path=ROOT/unquote(u.path).lstrip("/")
            if not path.is_file():continue
            key=u.path;files.add(key)
            if key not in asset_sizes:
                data=path.read_bytes()
                asset_sizes[key]=(len(data),len(gzip.compress(data,mtime=0)))
        stats.append({"route":route,"html_bytes":len(raw.encode()),"local_referenced_assets":len(files),"asset_bytes":sum(asset_sizes[x][0] for x in files),"asset_gzip_estimate":sum(asset_sizes[x][1] for x in files),"images_missing_alt":sum("alt" not in a for a in pg.images),"images_missing_dimensions":sum(not a.get("width") or not a.get("height") for a in pg.images),"lazy_high_priority_images":sum(a.get("loading")=="lazy" and a.get("fetchpriority")=="high" for a in pg.images)})
    for route,pg in pages.items():
        for href in pg.links:
            u=urlsplit(urljoin(ORIGIN+route,href))
            if u.scheme not in ("http","https") or u.netloc!="nexustimeline.com":continue
            dest=unquote(u.path)
            if dest in pages and dest!=route:
                incoming[dest].add(route);edges.add((route,dest))
            if dest in pages and u.fragment and pages[dest].ids[unquote(u.fragment)]!=1:
                review.append({"source":route,"href":href,"reason":"fragment not unique in static markup; inspect dynamic behavior"})
    def film(r):return r.startswith(("/movies/","/shows/")) and r.count("/")>=3
    def char(r):return r.startswith("/characters/") and r.count("/")>=3
    screen_edges={(a,b) for a,b in edges if (film(a) and char(b)) or (char(a) and film(b))}
    nonreciprocal=[{"source":a,"target":b,"reason":"review context; a link is not proof of an appearance"} for a,b in sorted(screen_edges) if (b,a) not in screen_edges]
    report={"summary":{"canonical_pages":len(pages),"distinct_local_referenced_assets":len(asset_sizes),"contextual_edges":len(edges),"film_character_context_edges":len(screen_edges),"one_way_context_review_candidates":len(nonreciprocal),"no_incoming_contextual_link_candidates":sum(not incoming[r] and r!="/" for r in pages),"fragment_review_candidates":len(review)},"pages":stats,"largest_referenced_payloads":sorted(stats,key=lambda x:-x["asset_bytes"])[:30],"no_incoming_contextual_link_candidates":[r for r in sorted(pages) if r!="/" and not incoming[r]],"one_way_context_review_candidates":nonreciprocal,"fragment_review_candidates":review,"scope":"Static references only; no browser timing, cache/network transfer, accessibility certification, appearance certification, external source verification or search indexing claim. Navigation, JS-generated links and lazy behavior can change actual discovery or transferred bytes."}
    out=Path("audit-results");out.mkdir(exist_ok=True)
    (out/"phase-vi-archive-quality.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print("PHASE VI ARCHIVE",json.dumps(report["summary"]))
if __name__=="__main__":main()
