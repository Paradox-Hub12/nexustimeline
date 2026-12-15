#!/usr/bin/env python3
"""SEO release checks for canonical sitemap coverage and registered optimization.
Static validation does not measure Google indexing, rankings, rich results, or CWV."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
from collections import Counter, defaultdict
import json, re, xml.etree.ElementTree as ET

ROOT=Path("docs")
ORIGIN="https://nexustimeline.com"
class Page(HTMLParser):
    def __init__(self,text):
        super().__init__(convert_charrefs=True)
        self.title=[];self.in_title=False;self.in_head=False;self.meta={};self.canon=[];self.ids=Counter()
        self.main=False;self.stack=[];self.cluster=[];self.in_json=False;self.buf=[];self.schemas=[]
        self.feed(text);self.close()
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="head":self.in_head=True
        if tag=="title" and self.in_head:self.in_title=True
        if tag=="meta" and (a.get("name") or a.get("property")):self.meta[a.get("name") or a.get("property")]=a.get("content","")
        if tag=="link" and a.get("rel")=="canonical":self.canon.append(a.get("href",""))
        if a.get("id"):self.ids[a["id"]]+=1
        if tag=="main":self.main=True
        if tag=="section":self.stack.append(a.get("id"))
        if tag=="a" and self.main and "search-topic-paths" in self.stack and a.get("href"):self.cluster.append(a["href"])
        if tag=="script" and a.get("type")=="application/ld+json":self.in_json=True;self.buf=[]
    def handle_endtag(self,tag):
        if tag=="head":self.in_head=False
        if tag=="title":self.in_title=False
        if tag=="main":self.main=False
        if tag=="section" and self.stack:self.stack.pop()
        if tag=="script" and self.in_json:
            self.schemas.append(json.loads("".join(self.buf)));self.in_json=False
    def handle_data(self,s):
        if self.in_title:self.title.append(s)
        if self.in_json:self.buf.append(s)

def run():
    sample=Page('<html><head><title>Page &amp; metadata</title></head><body><svg><title>Map label</title></svg></body></html>')
    assert "".join(sample.title)=="Page & metadata","HTML title must exclude SVG labels"
    urls=[el.text for el in ET.parse(ROOT/"sitemap.xml").getroot().iter() if el.tag.split("}")[-1]=="loc" and el.text]
    assert len(urls)==len(set(urls)),"Duplicate sitemap URLs"
    pages={};flags=[];titles=defaultdict(list);descs=defaultdict(list);schema_count=0
    for url in urls:
        u=urlsplit(url);assert u.scheme=="https" and u.netloc=="nexustimeline.com" and not u.query and not u.fragment,url
        p=ROOT/u.path.strip("/")/"index.html"
        assert p.is_file(),url
        pg=Page(p.read_text(encoding="utf-8"));pages[u.path]=pg
        assert pg.canon==[url],(url,pg.canon)
        assert "noindex" not in pg.meta.get("robots","").lower(),url
        title="".join(pg.title).strip();desc=pg.meta.get("description","").strip()
        titles[title.casefold()].append(u.path);descs[desc.casefold()].append(u.path)
        schema_count+=len(pg.schemas)
        f=[]
        if not title or not desc:f.append("missing_title_or_description")
        if len(title)>85:f.append("long_title_review")
        if len(desc)>200:f.append("long_description_review")
        if desc!=pg.meta.get("og:description",""):f.append("social_description_differs")
        if f:flags.append({"route":u.path,"flags":f})
    robots=(ROOT/"robots.txt").read_text(encoding="utf-8")
    assert "Sitemap: "+ORIGIN+"/sitemap.xml" in robots
    assert not re.search(r"(?mi)^Disallow:\s*/\s*$",robots)
    reg=json.loads(Path("audit/phase-iv-05-seo-growth.json").read_text(encoding="utf-8"))
    for row in reg["metadata"]:
        pg=pages[row["route"]]
        assert "".join(pg.title).strip()==row["title"],row["route"]
        assert pg.meta.get("description")==row["description"]==pg.meta.get("og:description"),row["route"]
        assert pg.meta.get("og:title")==row["title"],row["route"]
        if row["parent"]:
            bread=[x for x in pg.schemas if isinstance(x,dict) and x.get("@type")=="BreadcrumbList"]
            assert len(bread)==1,row["route"]
            items=bread[0]["itemListElement"]
            assert [x["position"] for x in items]==[1,2,3],row["route"]
            assert items[-2]["item"]==ORIGIN+row["parent"] and items[-1]["item"]==ORIGIN+row["route"],row["route"]
    links=0
    for row in reg["clusters"]:
        pg=pages[row["route"]];assert pg.ids["search-topic-paths"]==1,row["route"]
        expected=[x["href"] for x in row["links"]]
        assert Counter(pg.cluster)==Counter(expected),row["route"]
        assert all(x in pages for x in expected),row["route"]
        links+=len(expected)
    summary={"canonical_sitemap_pages":len(pages),"valid_json_ld_blocks":schema_count,"optimized_metadata_pages":len(reg["metadata"]),"topic_cluster_sections":len(reg["clusters"]),"cluster_links":links,"metadata_review_candidates":len(flags),"duplicate_title_groups":sum(len(v)>1 for k,v in titles.items() if k),"duplicate_description_groups":sum(len(v)>1 for k,v in descs.items() if k)}
    out=Path("audit-results");out.mkdir(exist_ok=True)
    (out/"phase-iv-05-seo-quality.json").write_text(json.dumps({"summary":summary,"metadata_review_queue":flags,"scope":"Static checks only; no claim of Google indexing, traffic recovery, rich result eligibility or measured field performance."},indent=2)+"\n",encoding="utf-8")
    print("PHASE IV-05 SEO QUALITY",json.dumps(summary))
if __name__=="__main__":run()
