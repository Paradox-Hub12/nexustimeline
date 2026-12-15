#!/usr/bin/env python3
"""Conservative production markup cleanup plus static accessibility inventory.
Keep source files intact. The inventory is a triage tool, not WCAG certification.
"""
import json,re
from html.parser import HTMLParser
from pathlib import Path
from collections import Counter
ROOT=Path('docs')
OUT=Path('audit-results')
class Inspect(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.ids=set();self.labels=set();self.controls=[];self.main=0;self.skip=False;self.quick=0;self.v5_hooks=0;self.v5_scripts=0
        self.label_depth=0;self.daily_hooks=0;self.scripts=[];self.inline_executable=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if a.get('id'):self.ids.add(a['id'])
        if a.get('id') in ('n6-quiz','n8-practice') or any(k in a for k in ('data-weekly-spotlight','data-daily-teaser','data-n6-stats')):self.daily_hooks+=1
        if tag=='script':
            if a.get('src'):self.scripts.append(a['src'])
            elif a.get('type') not in ('application/ld+json','application/json'):self.inline_executable=True
        if tag=='label':
            if a.get('for'):self.labels.add(a['for'])
            self.label_depth+=1
        if tag=='main':self.main+=1
        if tag=='a' and a.get('href')=='#main' and 'skip' in a.get('class','').split():self.skip=True
        if 'data-quick' in a:self.quick+=1
        if 'data-n7-copy-calendar' in a or 'data-n7-filter' in a:self.v5_hooks+=1
        if tag=='script' and a.get('src')=='/assets/nexus-v5.js':self.v5_scripts+=1
        if tag in ('input','select','textarea') and a.get('type','').lower() not in ('hidden','submit','reset','button','image'):
            self.controls.append((tag,a,self.label_depth>0,self.getpos()[0]))
    def handle_endtag(self,tag):
        if tag=='label':self.label_depth=max(0,self.label_depth-1)
def inspect(raw):
    p=Inspect();p.feed(raw);p.close();return p
# Conservative allowlist: inspected scripts and plain data assignments only.
# v4 must stay for offline/install and stats functionality; it tolerates absent quiz data.
DAILY_SAFE={'/assets/'+x+'.js' for x in ('search-index','catalog','episode-data','app','nexus-v3','nexus-v4','nexus-v5','nexus-motion','comic-pop','daily-data')}
def transform(root):
    root=Path(root);report={'pages':0,'quick_view_pages':0,'v5_removed_pages':0,'v5_retained_pages':0,'daily_data_removed_pages':0,'daily_data_bytes_avoided_per_page':0,'skip_targets_enhanced':0,'static_form_label_candidates':[],'landmark_candidates':[]}
    for page in sorted(root.rglob('*.html')):
        raw=page.read_text(encoding='utf-8');p=inspect(raw);route='/'+page.relative_to(root).as_posix().removesuffix('index.html')
        report['pages']+=1
        if p.quick:report['quick_view_pages']+=1
        # nexus-v5.js binds only existing calendar-copy and update filter nodes on execution.
        # It has no exports or dynamically invoked API. Preserve on pages with either hook.
        if p.v5_scripts and not p.v5_hooks:
            new,n=re.subn(r'<script src="/assets/nexus-v5\.js"(?: defer)?></script>\s*','',raw)
            if n==p.v5_scripts:raw=new;report['v5_removed_pages']+=1
            else:report['v5_retained_pages']+=1
        elif p.v5_scripts:report['v5_retained_pages']+=1
        # Do not remove data on uninspected script combinations or executable inline code.
        # This reduces unnecessary payload without touching quiz, practice or spotlight pages.
        daily='/assets/daily-data.js'
        if daily in p.scripts and not p.daily_hooks and not p.inline_executable and set(p.scripts)<=DAILY_SAFE:
            raw,n=re.subn(r'<script src="/assets/daily-data\.js"(?: defer)?>\s*</script>\s*','',raw)
            if n:report['daily_data_removed_pages']+=1
        if p.skip and p.main==1:
            raw,n=re.subn(r'<main id="main">','<main id="main" tabindex="-1">',raw,count=1)
            report['skip_targets_enhanced']+=n
        if p.main!=1 or not p.skip:report['landmark_candidates'].append({'page':route,'main_count':p.main,'skip_link':p.skip})
        for tag,a,nested,line in p.controls:
            refs=a.get('aria-labelledby','').split()
            name=bool(a.get('aria-label','').strip() or (refs and all(x in p.ids for x in refs)) or nested or a.get('id') in p.labels or a.get('title','').strip())
            if not name:report['static_form_label_candidates'].append({'page':route,'tag':tag,'id':a.get('id',''),'line':line})
        if raw!=page.read_text(encoding='utf-8'):page.write_text(raw,encoding='utf-8')
    bank=root/'assets/daily-data.js'
    report['daily_data_bytes_avoided_per_page']=bank.stat().st_size if bank.is_file() and report['daily_data_removed_pages'] else 0
    return report
if __name__=='__main__':
    r=transform(ROOT);OUT.mkdir(exist_ok=True)
    (OUT/'accessibility-source.json').write_text(json.dumps(r,indent=2)+'\n')
    print('P5B SOURCE REVIEW',json.dumps({k:len(v) if isinstance(v,list) else v for k,v in r.items()}))
