#!/usr/bin/env python3
"""Audit the complete character archive's structural coverage and editorial triage.
A static report is not canon certification, external URL verification, or direct viewing."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
from collections import Counter, defaultdict
import json, re, xml.etree.ElementTree as ET

ROOT=Path("docs")
PROFILE=re.compile(r"^/characters/[^/]+/$")
SECTION="screen-history-context"
class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.ids=Counter(); self.links=[]; self.cards=[]; self.scoped=[]
        self.meta={}; self.title_parts=[]; self.in_title=False; self.in_head=False
        self.main=False; self.sections=[]; self.para=None; self.paragraphs=[]
        self.skip=0
        self.feed(text); self.close()
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if a.get("id"): self.ids[a["id"]]+=1
        if tag=="head": self.in_head=True
        if tag=="title" and self.in_head: self.in_title=True
        if tag=="meta" and (a.get("name") or a.get("property")):
            self.meta[a.get("name") or a.get("property")]=a.get("content","")
        if tag=="link" and a.get("rel")=="canonical": self.meta["canonical"]=a.get("href","")
        if tag=="main": self.main=True
        if tag in ("svg","script","style","nav"): self.skip+=1
        if tag=="section": self.sections.append(a.get("id"))
        if self.main and tag=="p" and not self.skip: self.para=[]
        if self.main and tag=="a" and a.get("href"):
            href=a["href"];self.links.append(href)
            if "who" in a.get("class","").split(): self.cards.append(href)
            if SECTION in self.sections: self.scoped.append(href)
    def handle_endtag(self,tag):
        if tag=="title": self.in_title=False
        if tag=="head": self.in_head=False
        if tag=="section" and self.sections: self.sections.pop()
        if tag=="main": self.main=False
        if tag in ("svg","script","style","nav"): self.skip=max(0,self.skip-1)
        if tag=="p" and self.para is not None:
            self.paragraphs.append(" ".join("".join(self.para).split()));self.para=None
    def handle_data(self,s):
        if self.in_title:self.title_parts.append(s)
        if self.para is not None and not self.skip:self.para.append(s)

def route(p):
    rel=p.relative_to(ROOT).as_posix()
    return "/"+(rel[:-10] if rel.endswith("index.html") else rel)

def normalized(text):
    return " ".join(re.findall(r"[^\W_]+",text.casefold()))

def run():
    texts={route(p):p.read_text(encoding="utf-8") for p in ROOT.rglob("*.html")}
    pages={r:Page(s) for r,s in texts.items()}
    profiles={r for r in pages if PROFILE.fullmatch(r)}
    directory=pages["/characters/"]
    cards=Counter(directory.cards)
    assert set(cards)==profiles and all(n==1 for n in cards.values()), {"missing":sorted(profiles-set(cards)),"extra":sorted(set(cards)-profiles),"duplicate":[r for r,n in cards.items() if n!=1]}
    sitemap={urlsplit(el.text).path for el in ET.parse(ROOT/"sitemap.xml").getroot().iter() if el.tag.split("}")[-1]=="loc" and el.text}
    assert profiles=={r for r in sitemap if PROFILE.fullmatch(r)}, "Character sitemap mismatch"
    raw=(ROOT/"assets/search-index.js").read_text(encoding="utf-8")
    search,_=json.JSONDecoder().raw_decode(raw.split("=",1)[1].lstrip())
    searchable=Counter("/"+row[1].lstrip("/") for row in search if PROFILE.fullmatch("/"+row[1].lstrip("/")))
    assert set(searchable)==profiles, {"unsearchable":sorted(profiles-set(searchable))}
    assert f"{len(profiles)} Marvel screen-character profiles" in texts["/characters/"], "Directory count stale"
    assert directory.ids["character-review-scope"]==1
    registers={}
    for file in sorted(Path("audit").glob("phase-iv-03*-profiles.json")):
        data=json.loads(file.read_text(encoding="utf-8"))
        source_map={s["id"]:s["url"] for s in data["sources"]}
        for row in data["profiles"]:
            ident=row["id"]
            r="/"+(ident if "/" in ident else "characters/"+ident).strip("/")+"/"
            assert r not in registers, ("Duplicate enrichment register",r)
            registers[r]={"batch":data["batch"],"links":["/"+p.strip("/")+"/" for p in row["links"]],"references":[source_map[k] for k in row["sources"]]}
    actual={r for r,p in pages.items() if p.ids[SECTION]}
    assert actual==set(registers), {"unregistered":sorted(actual-set(registers)),"missing":sorted(set(registers)-actual)}
    counts=Counter()
    source_inventory=defaultdict(set)
    for r,record in sorted(registers.items()):
        p=pages[r]
        assert p.ids[SECTION]==1 and p.ids["screen-history-title"]==1,(r,"duplicate or missing section ID")
        links=[];refs=[]
        for href in p.scoped:
            u=urlsplit(href)
            if u.scheme or u.netloc:
                assert u.scheme=="https" and u.netloc,(r,href)
                refs.append(href);source_inventory[href].add(r)
            else:
                path=unquote(u.path) or r
                assert path in pages,(r,href,"missing internal target")
                if u.fragment: assert pages[path].ids[unquote(u.fragment)]==1,(r,href,"bad fragment")
                links.append(href)
        assert Counter(links)==Counter(record["links"]),(r,"enrichment internal links differ from register")
        assert Counter(refs)==Counter(record["references"]),(r,"reference links differ from register")
        counts["enrichment_internal_links"]+=len(links)
        counts["enrichment_reference_links"]+=len(refs)
    title_groups=defaultdict(list);description_groups=defaultdict(list)
    inventory=[];candidate_links=[];stale_candidates=[]
    for r in sorted(profiles):
        p=pages[r];title="".join(p.title_parts).strip();desc=p.meta.get("description","")
        title_groups[normalized(title)].append(r);description_groups[normalized(desc)].append(r)
        flags=[]
        if not title or not desc:flags.append("missing_title_or_description")
        if p.meta.get("canonical")!="https://nexustimeline.com"+r:flags.append("canonical_mismatch")
        if "noindex" in p.meta.get("robots","").lower():flags.append("noindex")
        if desc!=p.meta.get("og:description",""):flags.append("social_description_variant")
        if "every key" in desc.casefold():flags.append("overbroad_metadata_claim")
        if re.search(r"\b(?:active|unknown|retired|died)\b",desc,re.I):flags.append("status_wording_review")
        film_links=set()
        for href in p.links:
            u=urlsplit(href)
            if u.scheme or u.netloc:continue
            path=unquote(u.path) or r
            if path.startswith(("/movies/","/shows/")) and path in pages:film_links.add(path)
            if path not in pages:
                candidate_links.append({"source":r,"href":href,"reason":"unresolved static page target"})
            elif u.fragment and pages[path].ids[unquote(u.fragment)]!=1:
                candidate_links.append({"source":r,"href":href,"reason":"fragment missing or nonunique; inspect dynamic navigation"})
        words=sum(len(normalized(x).split()) for x in p.paragraphs)
        if not film_links:flags.append("no_linked_screen_title_in_main")
        if words<100:flags.append("short_paragraph_review")
        if flags:stale_candidates.append({"page":r,"flags":flags})
        inventory.append({"page":r,"title":title,"paragraph_words":words,"linked_screen_titles":sorted(film_links),"enrichment_batch":registers.get(r,{}).get("batch"),"flags":flags})
    duplicate_titles=[v for k,v in title_groups.items() if k and len(v)>1]
    duplicate_descriptions=[v for k,v in description_groups.items() if k and len(v)>1]
    queue=sorted([x for x in inventory if not x["enrichment_batch"]],key=lambda x:(-len(x["flags"]),x["paragraph_words"],x["page"]))
    out=Path("audit-results");out.mkdir(exist_ok=True)
    summary={"character_profiles":len(profiles),"directory_cards":len(cards),"sitemap_profiles":len(profiles),"searchable_profiles":len(searchable),"enriched_character_profiles":len(profiles&actual),"related_enriched_dossiers":len(actual-profiles),"remaining_outside_this_enrichment":len(queue),**dict(counts),"distinct_enrichment_reference_urls":len(source_inventory),"legacy_link_review_candidates":len(candidate_links),"metadata_or_content_review_candidates":len(stale_candidates),"duplicate_title_groups":len(duplicate_titles),"duplicate_description_groups":len(duplicate_descriptions)}
    report={"summary":summary,"scope":"Directory, sitemap, search coverage, registered enrichment links and reference URL strings are structurally checked. External reachability and factual support are not checked. All other flags are heuristic review candidates, not instructions to delete or noindex. Browser coverage is a separate gate.","profiles":inventory,"remaining_enrichment_queue":queue,"legacy_link_review_candidates":candidate_links,"duplicate_titles":duplicate_titles,"duplicate_descriptions":duplicate_descriptions,"external_reference_review_queue":[{"url":u,"pages":sorted(v),"status":"not independently verified by this static audit"} for u,v in sorted(source_inventory.items())]}
    (out/"character-archive-quality.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("CHARACTER ARCHIVE QUALITY",json.dumps(summary))

if __name__=="__main__":
    run()
