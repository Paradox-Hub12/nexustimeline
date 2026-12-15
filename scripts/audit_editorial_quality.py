#!/usr/bin/env python3
"""P5C-05: editorial review queue, not a search ranking or factual quality score."""
from pathlib import Path
from html.parser import HTMLParser
from collections import defaultdict, Counter
from itertools import combinations
import re, json, sys

class Editorial(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.main = 0
        self.skip = 0
        self.paragraph = None
        self.paragraphs = []
        self.description = ""
        self.noindex = False
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "main":
            self.main += 1
        if tag in ("svg", "script", "style", "nav"):
            self.skip += 1
        if tag == "meta":
            if a.get("name") == "description":
                self.description = a.get("content", "")
            if a.get("name") == "robots":
                self.noindex = "noindex" in a.get("content", "").lower()
        if tag == "p" and self.main and not self.skip:
            self.paragraph = []
    def handle_endtag(self, tag):
        if tag == "p" and self.paragraph is not None:
            self.paragraphs.append(" ".join("".join(self.paragraph).split()))
            self.paragraph = None
        if tag in ("svg", "script", "style", "nav"):
            self.skip = max(0, self.skip - 1)
        if tag == "main":
            self.main = max(0, self.main - 1)
    def handle_data(self, data):
        if self.paragraph is not None and not self.skip:
            self.paragraph.append(data)

def tokens(s):
    return re.findall(r"[^\W_]+", s.casefold(), re.UNICODE)

def shingles(s, size=5):
    w = tokens(s)
    return {tuple(w[i:i+size]) for i in range(len(w)-size+1)}

def similarity(a,b):
    return len(a & b) / len(a | b) if a and b else 0

def audit(root):
    repeated = defaultdict(set)
    metadata = defaultdict(list)
    profiles = []
    public_count = 0
    legacy = []
    for p in sorted(root.rglob("*.html")):
        parser = Editorial()
        parser.feed(p.read_text(encoding="utf-8"))
        parser.close()
        if parser.noindex or p.name == "404.html":
            continue
        public_count += 1
        path = p.relative_to(root).as_posix()
        route = "/" + (path[:-10] if path.endswith("index.html") else path)
        section = path.split("/")[0]
        desc = parser.description
        if len(tokens(desc)) >= 12:
            metadata[section].append((route, shingles(desc)))
        for para in parser.paragraphs:
            if len(tokens(para)) >= 12:
                repeated[" ".join(tokens(para))].add(route)
            if "before marvel studios existed" in para.casefold():
                legacy.append(route)
        if section in {"movies","shows","characters","places","encyclopedia"} and route.count("/") >= 3:
            profiles.append({"page":route,"paragraph_words":sum(len(tokens(p)) for p in parser.paragraphs),"paragraphs":len(parser.paragraphs)})
    pairs = []
    for group in metadata.values():
        for (a,x),(b,y) in combinations(group,2):
            score = similarity(x,y)
            if score >= .55:
                pairs.append({"pages":[a,b],"similarity":round(score,3)})
    return {"public_pages":public_count,
        "repeated_paragraphs":sorted([{"text":t,"pages":sorted(v),"count":len(v)} for t,v in repeated.items() if len(v)>=3],key=lambda x:(-x["count"],x["text"])),
        "near_duplicate_metadata":sorted(pairs,key=lambda x:(-x["similarity"],x["pages"])),
        "short_profile_review_queue":sorted([x for x in profiles if x["paragraph_words"]<100],key=lambda x:(x["paragraph_words"],x["page"])),
        "legacy_studio_history_pages":sorted(set(legacy)),
        "scope":"Heuristic editorial triage only. Common warnings and source notes can be legitimate. Word counts and similarity are not Google ranking thresholds. Never auto-delete, noindex, pad or rewrite pages based only on this report."}

def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for i in range(3):
            p = root / "movies" / str(i) / "index.html"
            p.parent.mkdir(parents=True)
            p.write_text('<meta name="description" content="A long unique movie description that describes the same story in nearly identical language"><main><nav><p>Ignore this long repeated paragraph within navigation because it is not editorial content.</p></nav><p>This is a deliberately repeated paragraph with sufficient words for the editorial review queue.</p></main>',encoding="utf-8")
        p = root / "private.html"
        p.write_text('<meta name="robots" content="noindex"><main><p>Private content.</p></main>',encoding="utf-8")
        report = audit(root)
        assert report["public_pages"] == 3
        assert len(report["repeated_paragraphs"]) == 1
        assert len(report["near_duplicate_metadata"]) == 3
        assert len(report["short_profile_review_queue"]) == 3
        assert not report["legacy_studio_history_pages"]
    print("P5C-05 editorial audit synthetic checks passed")

if __name__ == "__main__":
    selftest()
    report = audit(Path("docs"))
    out = Path("audit-results")
    out.mkdir(exist_ok=True)
    (out/"seo-editorial-quality.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("P5C-05 EDITORIAL QUALITY", json.dumps({k:len(v) if isinstance(v,list) else v for k,v in report.items()}))
