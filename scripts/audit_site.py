#!/usr/bin/env python3
"""Nexus M29: reproducible full-tree technical/content inventory. Not factual certification."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
from collections import Counter, defaultdict
import json, re, csv, subprocess, shutil, sys
from datetime import date
ROOT=Path('docs').resolve()
OUT=Path('audit-results'); OUT.mkdir(exist_ok=True)
class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids=[]; self.refs=[]; self.headings=[]; self.title=[]; self.main=[]; self.meta={}; self.canonical=[]; self.alt_missing=0; self.images=0; self.details=[]; self.inmain=0; self.skip=0; self.intitle=False; self.inheading=None; self.insummary=False; self.summary=[]; self.detailsstack=[]; self.hasviewport=False; self.lang=''; self.active=[]; self.nav=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='html': self.lang=a.get('lang','')
        if tag=='main': self.inmain+=1
        if tag in ('script','style','svg'): self.skip+=1
        if tag=='title': self.intitle=True
        if tag in ('h1','h2','h3'): self.inheading=[tag,'']
        if a.get('id'): self.ids.append(a['id'])
        if tag=='meta':
            k=a.get('name') or a.get('property')
            if k: self.meta[k]=a.get('content','')
        if tag=='link' and a.get('rel')=='canonical': self.canonical.append(a.get('href',''))
        for k in ('href','src','poster','action'):
            if a.get(k): self.refs.append((tag,k,a[k],self.getpos()[0]))
        if tag=='img':
            self.images+=1
            if 'alt' not in a: self.alt_missing+=1
        if tag=='details': self.detailsstack.append(a.get('class',''))
        if tag=='summary': self.insummary=True; self.summary=[]
        if tag=='a' and a.get('aria-current')=='page': self.active.append(a.get('href',''))
    def handle_endtag(self,tag):
        if tag=='main': self.inmain=max(0,self.inmain-1)
        if tag in ('script','style','svg'): self.skip=max(0,self.skip-1)
        if tag=='title': self.intitle=False
        if self.inheading and self.inheading[0]==tag: self.headings.append(self.inheading); self.inheading=None
        if tag=='summary':
            self.details.append((' '.join(self.summary).strip(),self.detailsstack[-1] if self.detailsstack else ''))
            self.insummary=False
        if tag=='details' and self.detailsstack: self.detailsstack.pop()
    def handle_data(self,data):
        if self.intitle: self.title.append(data)
        if self.inheading and not self.skip: self.inheading[1]+=data
        if self.insummary and not self.skip: self.summary.append(data)
        if self.inmain and not self.skip: self.main.append(data)
def route(path):
    s=path.relative_to(ROOT).as_posix()
    return '/'+(s[:-10] if s.endswith('index.html') else s)
def resolve(p,url):
    u=urlsplit(url)
    if u.scheme not in ('','http','https') or (u.netloc and u.netloc not in ('nexustimeline.com','www.nexustimeline.com')): return None
    path=unquote(u.path)
    if not path: dest=p
    elif path.startswith('/'): dest=ROOT/path.lstrip('/')
    else: dest=p.parent/path
    dest=dest.resolve()
    if not dest.is_relative_to(ROOT): return None
    if dest.is_dir() or path.endswith('/'): dest=dest/'index.html'
    return dest,unquote(u.fragment)
pages={}; issue=[]; inventory=[]; ext=Counter(); duplicate_titles=defaultdict(list); duplicate_copy=defaultdict(list)
def flag(p,kind,detail,severity='review'):
    issue.append({'page':route(p),'type':kind,'severity':severity,'detail':detail})
for p in sorted(ROOT.rglob('*.html')):
    raw=p.read_text(encoding='utf-8'); parser=Page()
    try: parser.feed(raw); parser.close()
    except Exception as e: flag(p,'parse_error',str(e),'error')
    pages[p]=parser
    title=' '.join(parser.title).strip(); content=' '.join(' '.join(parser.main).split())
    h1=[h[1].strip() for h in parser.headings if h[0]=='h1']
    private='noindex' in parser.meta.get('robots','').lower()
    description=parser.meta.get('description','')
    if not title: flag(p,'missing_title','No document title','error')
    else: duplicate_titles[title].append(p)
    if not description and not private and p.name!='404.html': flag(p,'missing_description','No meta description')
    if len(h1)!=1: flag(p,'h1_count',str(len(h1)))
    if not parser.lang: flag(p,'missing_lang','No HTML language')
    if 'viewport' not in parser.meta: flag(p,'missing_viewport','No viewport metadata')
    if parser.alt_missing: flag(p,'missing_image_alt',str(parser.alt_missing))
    for ident,n in Counter(parser.ids).items():
        if n>1: flag(p,'duplicate_id',f'{ident}: {n}','error')
    for label,cls in parser.details:
        if 'spoiler' in (label+' '+cls).lower() or re.match(r'^Reveal (?:story recap|recap|connection|the scene|life timeline|current status)',label,re.I): flag(p,'legacy_spoiler_markup',label)
    for pat in (r'why he has Tony Stark.s face',r'both universes are destroyed',r'Earth-838 was wrecked',r'spoiler-controlled',r'hidden until revealed'):
        if re.search(pat,content,re.I): flag(p,'editorial_review_phrase',pat)
    words=len(content.split())
    if words<35 and p.name!='404.html': flag(p,'thin_or_dynamic_page',f'{words} main-content words')
    if len(content)>150 and not private: duplicate_copy[content].append(p)
    if not private and p.name!='404.html':
        if len(parser.canonical)!=1: flag(p,'canonical_count',str(len(parser.canonical)))
        elif parser.canonical[0]!='https://nexustimeline.com'+route(p): flag(p,'canonical_mismatch',parser.canonical[0])
    exturls=sorted(set(u for _,_,u,_ in parser.refs if urlsplit(u).netloc not in ('','nexustimeline.com','www.nexustimeline.com')))
    ext.update(exturls)
    section=p.relative_to(ROOT).parts[0] if p.parent!=ROOT else 'root'
    inventory.append({'page':route(p),'section':section,'title':title,'h1':' | '.join(h1),'words':words,'bytes':p.stat().st_size,'description':description,'external_links':len(exturls),'images':parser.images,'noindex':private,'factual_review':'pending claim-by-claim verification' if not private else 'private utility / functionality review','content_excerpt':content[:260]})
for p,parser in pages.items():
    for tag,k,u,line in parser.refs:
        try: result=resolve(p,u)
        except ValueError as e: flag(p,'malformed_url',f'{u}: {e}'); continue
        if result is None: continue
        dest,fragment=result
        if not dest.is_file(): flag(p,'missing_internal_target',f'{u} (line {line})','error')
        elif fragment and dest in pages and fragment not in pages[dest].ids and not fragment.startswith(':~:text='):
            flag(p,'missing_fragment',f'{u} (line {line})','review')
for title,ps in duplicate_titles.items():
    if len(ps)>1:
        for p in ps: flag(p,'duplicate_title',title)
for content,ps in duplicate_copy.items():
    if len(ps)>1:
        for p in ps: flag(p,'duplicate_main_text',' | '.join(route(x) for x in ps))
# Parse every JS asset with the installed Node runtime, without executing site code.
jsfiles=list(ROOT.rglob('*.js'))
for p in jsfiles:
    r=subprocess.run(['node','--check',str(p)],capture_output=True,text=True)
    if r.returncode: flag(p,'javascript_syntax',r.stderr[:600],'error')
# Catalog and search integrity, parse their JSON assignments rather than evaluating JS.
for name,key in [('catalog.js','NEXUS_CATALOG'),('search-index.js','NEXUS_SEARCH')]:
    p=ROOT/'assets'/name
    try:
        raw=p.read_text(); start=raw.index('window.'+key+'=')+len('window.'+key+'=')
        data,_=json.JSONDecoder().raw_decode(raw[start:].lstrip())
        urls=[x['path'] if isinstance(x,dict) else x[1] for x in data]
        for u,n in Counter(urls).items():
            if n>1: flag(p,'duplicate_index_entry',f'{u}: {n}')
        for u in urls:
            r=resolve(p,'/'+u)
            if r and not r[0].is_file(): flag(p,'missing_index_target',u,'error')
    except Exception as e: flag(p,'index_parse',str(e),'error')
from xml.etree import ElementTree as ET
try:
    urls=[x.text for x in ET.parse(ROOT/'sitemap.xml').findall('.//{*}loc')]
    for u in urls:
        r=resolve(ROOT/'index.html',u)
        if r and not r[0].is_file(): flag(ROOT/'sitemap.xml','missing_sitemap_target',u,'error')
        elif r and r[0] in pages and 'noindex' in pages[r[0]].meta.get('robots',''): flag(ROOT/'sitemap.xml','noindex_in_sitemap',u)
except Exception as e: flag(ROOT/'sitemap.xml','sitemap_parse',str(e),'error')
# O1: verify sitemap coverage and metadata consistency on every release.
# The sitemap describes intended public canonical URLs, not Google's actual index.
from html import unescape
expected_urls=set()
excluded=[]
seo_issues=[]
social_variants=[]
def seo_flag(p,kind,detail):
    seo_issues.append({'page':route(p),'type':kind,'detail':detail})
    flag(p,kind,detail,'error')
for p,parser in pages.items():
    robots=parser.meta.get('robots','').lower()
    canonical='https://nexustimeline.com'+route(p)
    if 'noindex' in robots or p.name=='404.html':
        excluded.append(route(p))
        continue
    if parser.canonical==[canonical]:
        expected_urls.add(canonical)
    title=' '.join(parser.title).strip()
    description=parser.meta.get('description','').strip()
    for k,v in [('og:title',title),('og:description',description)]:
        value=parser.meta.get(k,'').strip()
        if not value:
            seo_flag(p,'missing_social_metadata',k)
        elif value!=v:
            social_variants.append({'page':route(p),'field':k})
    if parser.meta.get('og:url')!=canonical:
        seo_flag(p,'seo_canonical_social_url_mismatch','og:url')
    raw=p.read_text(encoding='utf-8')
    for block in re.findall(r"""<script\b[^>]*type=["']application/ld\+json["'][^>]*>([\s\S]*?)</script>""",raw,re.I):
        try:
            json.loads(block)
        except ValueError as e:
            seo_flag(p,'invalid_json_ld',str(e))
try:
    sitemap_urls=[x.text for x in ET.parse(ROOT/'sitemap.xml').findall('.//{*}loc')]
    for u,n in Counter(sitemap_urls).items():
        if n>1:seo_flag(ROOT/'sitemap.xml','duplicate_sitemap_url',u)
    for u in sorted(expected_urls-set(sitemap_urls)):
        seo_flag(ROOT/'sitemap.xml','missing_public_canonical_in_sitemap',u)
    for u in sorted(set(sitemap_urls)-expected_urls):
        seo_flag(ROOT/'sitemap.xml','unexpected_sitemap_url',u)
except Exception as e:
    sitemap_urls=[]
    seo_flag(ROOT/'sitemap.xml','seo_sitemap_parse',str(e))
# Crawl graph: count real hrefs, excluding images, assets, fragments and noindex destinations.
public={p for p in pages if 'https://nexustimeline.com'+route(p) in expected_urls}
edges={p:set() for p in public}
incoming={p:set() for p in public}
for p in public:
    for tag,k,u,_ in pages[p].refs:
        if tag!='a' or k!='href':continue
        try: dest=resolve(p,u)
        except ValueError:continue
        if dest and dest[0] in public and dest[0]!=p:
            edges[p].add(dest[0]);incoming[dest[0]].add(p)
from collections import deque
home=ROOT/'index.html'
depth={home:0};queue=deque([home])
while queue:
    p=queue.popleft()
    for target in edges.get(p,()):
        if target not in depth:
            depth[target]=depth[p]+1;queue.append(target)
description_groups=defaultdict(list)
for p in public:
    d=' '.join(pages[p].meta.get('description','').split())
    if d:description_groups[d].append(route(p))
crawl_report={'reachable_from_home':len(public & set(depth)),'unreachable_public_routes':sorted(route(p) for p in public if p not in depth),'depth_distribution':dict(Counter(str(depth[p]) for p in public if p in depth)),'few_inbound_links':sorted([{'page':route(p),'inbound_pages':len(incoming[p])} for p in public if len(incoming[p])<=1 and p!=home],key=lambda x:(x['inbound_pages'],x['page'])),'duplicate_descriptions':[sorted(v) for v in description_groups.values() if len(v)>1],'scope':'Static crawlable anchors including navigation; not a Google crawl or ranking metric. Review low-link pages for genuinely useful context links.'}
(OUT/'seo-crawl-graph.json').write_text(json.dumps(crawl_report,indent=2),encoding='utf-8')
print('O2 CRAWL GRAPH',json.dumps({'reachable':crawl_report['reachable_from_home'],'unreachable':len(crawl_report['unreachable_public_routes']),'depth_distribution':crawl_report['depth_distribution'],'few_inbound_links':len(crawl_report['few_inbound_links']),'duplicate_description_groups':len(crawl_report['duplicate_descriptions'])}))
seo_summary={'html_pages':len(pages),'public_self_canonical_pages':len(expected_urls),'sitemap_entries':len(sitemap_urls),'excluded_routes':sorted(excluded),'issues':seo_issues,'social_title_description_variants':social_variants,'scope':'Source-level checks only; actual Google index, traffic and rich results not verified.'}
(OUT/'seo-audit.json').write_text(json.dumps(seo_summary,indent=2),encoding='utf-8')
print('O1 SEO AUDIT',json.dumps(seo_summary))

# O3: static resource budget. Raw and gzip estimates are not measured network transfer or Core Web Vitals.
import gzip
asset_sizes={}
def asset_size(p):
    if p not in asset_sizes:
        b=p.read_bytes()
        asset_sizes[p]=(len(b),len(gzip.compress(b,compresslevel=6)))
    return asset_sizes[p]
resource_rows=[]
for p in sorted(public):
    raw=p.read_text(encoding='utf-8')
    css=[]
    js=[]
    external=set()
    image_tags=re.findall(r'<img\b[^>]*>',raw,re.I)
    for tag,k,u,_ in pages[p].refs:
        if (tag,k) not in (('link','href'),('script','src')):continue
        try:dest=resolve(p,u)
        except ValueError:continue
        if not dest:
            host=urlsplit(u).netloc
            if host:external.add(host)
            continue
        f=dest[0]
        if not f.is_file():continue
        if tag=='link' and f.suffix=='.css':css.append(f)
        if tag=='script' and f.suffix=='.js':js.append(f)
    unique=set(css+js)
    row={'page':route(p),'html_bytes':p.stat().st_size,'local_css_files':len(set(css)),'local_js_files':len(set(js)),'css_bytes':sum(asset_size(f)[0] for f in set(css)),'js_bytes':sum(asset_size(f)[0] for f in set(js)),'asset_gzip_estimate_bytes':sum(asset_size(f)[1] for f in unique),'external_link_script_hosts':sorted(external),'img_elements':len(image_tags),'lazy_images':sum(bool(re.search(r'\bloading=["\x27]lazy["\x27]',s,re.I)) for s in image_tags),'duplicate_css_or_js_refs':len(css)+len(js)-len(unique)}
    resource_rows.append(row)
resource_report={'scope':'Source-level public-page asset inventory; excludes dynamic fetches, network behavior, external font bytes, image transfer, and runtime/field performance. Gzip estimates are not observed transfer sizes.','public_pages':len(resource_rows),'pages_with_duplicate_asset_refs':sum(r['duplicate_css_or_js_refs']>0 for r in resource_rows),'homepage':next((r for r in resource_rows if r['page']=='/'),{}),'largest_css_js_pages':sorted(resource_rows,key=lambda r:r['css_bytes']+r['js_bytes'],reverse=True)[:20],'pages':resource_rows}
(OUT/'seo-resource-budget.json').write_text(json.dumps(resource_report,indent=2),encoding='utf-8')
print('O3 RESOURCE BUDGET',json.dumps({k:v for k,v in resource_report.items() if k not in ('pages','largest_css_js_pages')}))
print('O3 LOW INBOUND PAGES',json.dumps(crawl_report['few_inbound_links']))
# O4: validate curated image sitemap and on-page editorial article metadata.
image_issues=[]
image_entries=0
try:
    ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9','i':'http://www.google.com/schemas/sitemap-image/1.1'}
    root=ET.parse(ROOT/'image-sitemap.xml').getroot()
    for entry in root.findall('s:url',ns):
        url=entry.findtext('s:loc',namespaces=ns)
        result=resolve(ROOT/'index.html',url)
        if url not in expected_urls or not result or result[0] not in public:
            raise ValueError('Non-public image landing page: '+str(url))
        p=result[0];raw=p.read_text(encoding='utf-8')
        for image in entry.findall('i:image/i:loc',ns):
            image_entries+=1
            src=image.text
            target=resolve(p,src)
            if not target or not target[0].is_file():raise ValueError('Missing image: '+str(src))
            path=urlsplit(src).path
            if not any(tag=='img' and k=='src' and u==path for tag,k,u,_ in pages[p].refs):raise ValueError('Image not in page: '+path)
            tags=re.findall(r'<img\\b[^>]*>',raw,re.I)
            tag=next((t for t in tags if 'src="'+path+'"' in t),'')
            if not re.search(r'alt="[^"]+"',tag) or 'width="1280"' not in tag or 'height="720"' not in tag:raise ValueError('Missing dimensions or meaningful alt: '+path)
            if 'max-image-preview:large' not in pages[p].meta.get('robots',''):raise ValueError('Large preview not enabled: '+url)
            schemas=[json.loads(b) for b in re.findall(r'<script[^>]*type="application/ld\\+json"[^>]*>([\\s\\S]*?)</script>',raw)]
            if not any(s.get('@type')=='Article' and s.get('image')==src and s.get('author',{}).get('name')=='Nexus Timeline' for s in schemas):raise ValueError('Missing article image/author: '+url)
            if 'nux-editorial-credit' not in raw:raise ValueError('No visible editorial credit: '+url)
except Exception as e:
    image_issues.append(str(e));flag(ROOT/'image-sitemap.xml','image_seo_integrity',str(e),'error')
(OUT/'seo-image-audit.json').write_text(json.dumps({'image_entries':image_entries,'issues':image_issues,'scope':'Static curated image and editorial metadata checks; not Google indexing or rich-result eligibility.'},indent=2),encoding='utf-8')
print('O4 IMAGE SEO AUDIT',json.dumps({'image_entries':image_entries,'issues':image_issues}))
def writecsv(name,rows,fields):
    with (OUT/name).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
writecsv('page-inventory.csv',inventory,list(inventory[0]))
writecsv('issues.csv',issue,['page','type','severity','detail'])
writecsv('external-source-register.csv',[{'url':u,'page_references':n,'verification':'pending external verification'} for u,n in ext.most_common()],['url','page_references','verification'])
summary={'pages':len(pages),'files':sum(p.is_file() for p in ROOT.rglob('*')),'js_checked':len(jsfiles),'css_files':len(list(ROOT.rglob('*.css'))),'sections':dict(Counter(x['section'] for x in inventory)),'issues_by_type':dict(Counter(x['type'] for x in issue)),'issues_by_severity':dict(Counter(x['severity'] for x in issue)),'unique_external_urls':len(ext),'largest_pages':sorted([{'page':x['page'],'bytes':x['bytes']} for x in inventory],key=lambda x:-x['bytes'])[:10],'scope':'Every HTML page parsed; technical and editorial triage only. External link response, real browser behavior, factual accuracy and computed contrast not certified.'}
(OUT/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print('M29 AUDIT SUMMARY')
print(json.dumps(summary,indent=2))
print('M29 ISSUE SAMPLE')
for x in issue[:40]: print(json.dumps(x,ensure_ascii=False))
