#!/usr/bin/env python3
"""Encyclopedia and atlas archive coverage, metadata and editorial triage.
Static link and inventory checks are not canon or external-source certification."""
from pathlib import Path
from urllib.parse import urlsplit, unquote
from collections import Counter, defaultdict
import json, re, xml.etree.ElementTree as ET
from audit_character_archive import Page, route, normalized

ROOT=Path("docs")
PATTERN=re.compile(r"^/(encyclopedia|places)/[^/]+/$")

class DirectoryPage(Page):
    def __init__(self,text):
        self.directory_cards=defaultdict(list)
        super().__init__(text)
    def handle_starttag(self,tag,attrs):
        super().handle_starttag(tag,attrs)
        a=dict(attrs)
        if self.main and tag=="a" and a.get("href"):
            for c in ("enc-card","pcard"):
                if c in a.get("class","").split():self.directory_cards[c].append(a["href"])

def run():
    texts={route(p):p.read_text(encoding="utf-8") for p in ROOT.rglob("*.html")}
    pages={r:DirectoryPage(s) for r,s in texts.items()}
    dossiers={r for r in pages if PATTERN.fullmatch(r)}
    sitemap={urlsplit(el.text).path for el in ET.parse(ROOT/"sitemap.xml").getroot().iter() if el.tag.split("}")[-1]=="loc" and el.text}
    raw=(ROOT/"assets/search-index.js").read_text(encoding="utf-8")
    search,_=json.JSONDecoder().raw_decode(raw.split("=",1)[1].lstrip())
    searchable=Counter("/"+row[1].lstrip("/") for row in search if PATTERN.fullmatch("/"+row[1].lstrip("/")))
    assert dossiers=={r for r in sitemap if PATTERN.fullmatch(r)}, "Encyclopedia/atlas sitemap mismatch"
    assert dossiers==set(searchable), {"missing_search":sorted(dossiers-set(searchable))}
    for group,cls,section in (("encyclopedia","enc-card","encyclopedia-review-scope"),("places","pcard","atlas-review-scope")):
        expected={r for r in dossiers if r.startswith("/"+group+"/")}
        p=pages["/"+group+"/"];cards=Counter(p.directory_cards[cls])
        assert set(cards)==expected and all(n==1 for n in cards.values()), {"group":group,"missing":sorted(expected-set(cards)),"extra":sorted(set(cards)-expected),"duplicate":[r for r,n in cards.items() if n!=1]}
        assert p.ids[section]==1,(group,section)
        assert "/editorial-standards/#screen-evidence-policy" in p.links
        marker=f"{len(expected)} dossiers about Marvel screen stories" if group=="encyclopedia" else f"{len(expected)} worlds, nations and dimensions"
        assert marker in texts["/"+group+"/"],(group,"inventory wording")
    by_batch={}
    for f in sorted(Path("audit").glob("phase-iv-04*-encyclopedia.json")):
        d=json.loads(f.read_text(encoding="utf-8"))
        for row in d["entries"]:
            r="/"+row["id"].strip("/")+"/"
            assert r not in by_batch,(r,"duplicate register")
            by_batch[r]=d["batch"]
    enriched={r for r in dossiers if pages[r].ids["encyclopedia-context"]}
    assert enriched==set(by_batch)
    titles=defaultdict(list);descriptions=defaultdict(list);sources=defaultdict(set)
    inventory=[];legacy_link_candidates=[];review_flags=Counter()
    for r in sorted(dossiers):
        p=pages[r];title="".join(p.title_parts).strip();desc=p.meta.get("description","")
        titles[normalized(title)].append(r);descriptions[normalized(desc)].append(r)
        flags=[];film_links=set();related=set();external=set()
        if not title or not desc:flags.append("missing_title_or_description")
        if p.meta.get("canonical")!="https://nexustimeline.com"+r:flags.append("canonical_mismatch")
        if desc!=p.meta.get("og:description",""):flags.append("social_description_variant")
        if "noindex" in p.meta.get("robots","").lower():flags.append("noindex")
        for href in p.links:
            u=urlsplit(href)
            if u.scheme or u.netloc:
                if u.scheme in ("http","https"):external.add(href);sources[href].add(r)
                continue
            path=unquote(u.path) or r
            if path.startswith(("/movies/","/shows/")) and path in pages:film_links.add(path)
            if path in dossiers and path!=r:related.add(path)
            if path not in pages:
                legacy_link_candidates.append({"source":r,"href":href,"reason":"unresolved static page target"})
            elif u.fragment and pages[path].ids[unquote(u.fragment)]!=1:
                legacy_link_candidates.append({"source":r,"href":href,"reason":"fragment missing or nonunique; inspect dynamic navigation"})
        words=sum(len(normalized(x).split()) for x in p.paragraphs)
        if not film_links:flags.append("no_linked_screen_title_in_main")
        if not external:flags.append("no_external_reference_in_main")
        if not related:flags.append("no_related_dossier_in_main")
        if words<100:flags.append("short_paragraph_review")
        review_flags.update(flags)
        inventory.append({"page":r,"title":title,"paragraph_words":words,"linked_screen_titles":sorted(film_links),"related_dossiers":sorted(related),"external_reference_count":len(external),"enrichment_batch":by_batch.get(r),"flags":flags})
    duplicate_titles=[v for k,v in titles.items() if k and len(v)>1]
    duplicate_descriptions=[v for k,v in descriptions.items() if k and len(v)>1]
    queue=sorted([x for x in inventory if not x["enrichment_batch"]],key=lambda x:(-len(x["flags"]),x["paragraph_words"],x["page"]))
    summary={"encyclopedia_dossiers":sum(r.startswith("/encyclopedia/") for r in dossiers),"location_dossiers":sum(r.startswith("/places/") for r in dossiers),"directory_covered":len(dossiers),"sitemap_covered":len(dossiers),"searchable_dossiers":len(searchable),"registered_enrichment_dossiers":len(enriched),"outside_current_enrichment":len(queue),"metadata_or_content_review_candidates":sum(bool(x["flags"]) for x in inventory),"review_flags":dict(review_flags),"legacy_link_review_candidates":len(legacy_link_candidates),"duplicate_title_groups":len(duplicate_titles),"duplicate_description_groups":len(duplicate_descriptions),"distinct_external_urls_in_main":len(sources)}
    report={"summary":summary,"scope":"Directory, sitemap, search and registered enrichment coverage are enforced. All legacy link and metadata flags are heuristic review candidates. External reachability and factual support are not tested. Do not automatically delete or noindex flagged pages.","dossiers":inventory,"remaining_enrichment_queue":queue,"legacy_link_review_candidates":legacy_link_candidates,"duplicate_titles":duplicate_titles,"duplicate_descriptions":duplicate_descriptions,"external_reference_review_queue":[{"url":u,"pages":sorted(v),"status":"not independently verified by this static audit"} for u,v in sorted(sources.items())]}
    out=Path("audit-results");out.mkdir(exist_ok=True)
    (out/"encyclopedia-archive-quality.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("ENCYCLOPEDIA ARCHIVE QUALITY",json.dumps(summary))

if __name__=="__main__":run()
