#!/usr/bin/env python3
"""Idempotent static migration: remove obsolete disclosure UI, normalize navigation.
Only targeted changes; do not delete shared layout rules or user data."""
from pathlib import Path
from html.parser import HTMLParser
from html import escape, unescape
import re,json
ROOT=Path('docs')
OUT=Path('audit-results'); OUT.mkdir(exist_ok=True)
class Parser(HTMLParser):
    def __init__(self,s):
        super().__init__(convert_charrefs=True); self.s=s
        self.offsets=[0]+[m.end() for m in re.finditer('\n',s)]
        self.stack=[]; self.blocks=[]
    def pos(self):
        line,col=self.getpos(); return self.offsets[line-1]+col
    def handle_starttag(self,tag,attrs):
        if tag in ('details','summary'):
            start=self.pos(); self.stack.append((tag,start,start+len(self.get_starttag_text()),dict(attrs)))
    def handle_endtag(self,tag):
        if tag not in ('details','summary'): return
        if not self.stack or self.stack[-1][0]!=tag: raise ValueError('Unbalanced '+tag)
        t,start,body,a=self.stack.pop(); end=self.pos(); close=self.s.index('>',end)+1
        self.blocks.append((t,start,body,end,close,a))
def normalize(s):
    for a,b in [
        ('A spoiler-controlled guide','A complete guide'),
        ('Spoiler-controlled guide','Story guide'),
        (', spoiler controls',''),
        ('with spoiler controls and','with'),
        ('spoiler-controlled recaps','story recaps'),
        (' — spoiler-controlled',''),
        ('without major story spoilers','using character clues'),
        ('. Contains MCU spoilers.','.'),
        ('Story facts may contain spoilers. ',''),
        ('Ending spoilers for earlier titles. ',''),
        ('Episode numbers only, to avoid plot spoilers.','Episode numbers are used for consistent tracking.'),
        ('<strong>Recap spoilers:</strong> ',''),
        ('<strong>Recap spoilers:</strong>',''),
        ('Scene counts and placements are visible first. Reveal a film only when you are ready for spoilers.','Scene counts, placements, recaps and connections are listed together.'),
        ('Scene explanations are collapsed by default. Choose a team or search for a title or character, then reveal the clue when you are ready.','Choose a team or search for a title or character to explore the story clues.'),
    ]: s=s.replace(a,b)
    return s
def migrate(s):
    p=Parser(s);p.feed(s);p.close()
    if p.stack: raise ValueError('Unclosed details/summary')
    changes=[];count=0
    for tag,start,body,end,close,a in p.blocks:
        if tag!='details':continue
        summary=next((x for x in p.blocks if x[0]=='summary' and x[1]>=body and x[4]<=end and not s[body:x[1]].strip()),None)
        if not summary:continue
        label=unescape(re.sub(r'<[^>]+>','',s[summary[2]:summary[3]])).strip()
        if not (set(a.get('class','').split())&{'n11-spoiler','n3-spoiler'} or 'data-recap' in a or re.search(r'\bspoilers?\b|^Reveal (?:connection explanations|story recap|the scene|recap &|current status|life timeline)|^Announced story information$',label,re.I)):continue
        title=label
        for x,y in [('Read character biography','Biography'),('Reveal current status','Current status'),('Reveal life timeline','Life timeline'),('Reveal connection explanations','Connection explanations'),('Reveal story recap','Story recap'),('Reveal the scene','Scene'),('Reveal recap','Recap'),('Explore character connections','Character connections')]:
            title=re.sub('^'+re.escape(x),y,title,flags=re.I)
        title=re.sub(r'\s*\(spoilers?\)|\s*·\s*(?:major\s+)?spoilers?\s*$','',title,flags=re.I)
        status=title.lower()=='current status'
        attrs=''.join(' '+k+('="'+escape(v,quote=True)+'"' if v is not None else '') for k,v in a.items() if k not in ('class','open','data-recap-state','data-recap'))
        head='<div class="open-archive-section'+(' open-archive-status' if status else '')+'"'+attrs+'>'+('' if status else '<h3 class="open-archive-heading">'+escape(title)+'</h3>')
        changes.extend([(start,summary[4],head),(end,close,'</div>')]);count+=1
    for a,b,t in sorted(changes,reverse=True):s=s[:a]+t+s[b:]
    s=re.sub(r'<p\b[^>]*class="[^"]*\bn11-spoiler-warning\b[^"]*"[^>]*>[\s\S]*?</p>','',s)
    s=normalize(s)
    s=s.replace('n11-spoiler-inner','archive-story-content')
    s=re.sub(r'\sdata-recap="[^"]*"','',s)
    return s,count
EXPLAINED={'explained','comics','infinity-stones','marvel-events','sacred-timeline-explained','road-to-doomsday','doctor-doom-explained','doomsday-character-guide','doomsday-post-credit-scenes','marvel-post-credit-scenes','multiverse-saga-post-credit-scenes','avengers-doomsday-guide','multiverse-earth-numbers'}
def section(rel):
    key=rel.split('/')[0]
    if rel=='index.html':return '/'
    if key in EXPLAINED:return '/explained/'
    if key in ('my-nexus','marvel-wrapped'):return '/my-nexus/'
    if key in ('updates','weekly-nexus'):return '/updates/'
    if key in ('fan-theories','watch-planner','mcu-watch-order','release-calendar'):return '/'+key+'/'
    if key in ('about','privacy-policy','editorial-standards','404.html'):return ''
    return '/explore/'
def nav(s,rel):
    active=section(rel)
    def update(block,mobile=False):
        if not mobile and 'href="/fan-theories/"' not in block:
            block=re.sub(r'(<a href="/explained/"[^>]*>Explained</a>)',r'\1<a href="/fan-theories/">Fan theories</a>',block,count=1)
        if mobile and 'href="/explained/"' not in block:
            a='<a href="/explained/"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 6c-3-3-6-3-9-2v15c3-1 6-1 9 2 3-3 6-3 9-2V4c-3-1-6-1-9 2zm0 0v15"/></svg><span>Explained</span></a>'
            block=block.replace('<a href="/release-calendar/"',a+'<a href="/release-calendar/"',1)
        target={'/watch-planner/':'/mcu-watch-order/','/updates/':'/explore/','/fan-theories/':'/explained/'}.get(active,active) if mobile else active
        def link(m):
            raw=m.group(0);raw=re.sub(r'\saria-current="[^"]*"','',raw)
            if m.group(1)==target and target: raw=raw[:-1]+' aria-current="'+('page' if target==active else 'location')+'">'
            return raw
        return re.sub(r'<a\b[^>]*href="([^"]+)"[^>]*>',link,block)
    s=re.sub(r'<div class="tabs" id="main-tabs">[\s\S]*?</div>',lambda m:update(m.group(0)),s,count=1)
    s=re.sub(r'<nav class="mobile-dock"[^>]*>[\s\S]*?</nav>',lambda m:update(m.group(0),True),s,count=1)
    return s
stats={'pages':0,'changed_pages':0,'disclosures_removed':0,'assets_changed':[],'removed_unused_rules':0}
for p in sorted(ROOT.rglob('*.html')):
    old=p.read_text(encoding='utf-8');s,n=migrate(old);s=nav(s,p.relative_to(ROOT).as_posix())
    stats['pages']+=1;stats['disclosures_removed']+=n
    if s!=old:p.write_text(s,encoding='utf-8');stats['changed_pages']+=1
# Remove obsolete runtime transforms only after all source pages have been migrated.
p=ROOT/'assets/app.js';old=p.read_text();s=old
s=re.sub(r'/\* Milestone 24 — Open Archive\.[\s\S]*?(?=/\* Milestone 25 —)', '',s,count=1)
s=re.sub(r'/\* Milestone 25 — one navigation state[\s\S]*?(?=  /\* ---------- release status)', '',s,count=1)
s=s.replace('    nexusOpenArchive(node);\n','')
if 'nexusOpenArchive(' in s or 'nexusNavigation(' in s:raise ValueError('Unexpected remaining runtime migration')
if s!=old:p.write_text(s);stats['assets_changed'].append(str(p))
# Remove selectors known to belong solely to removed markup; retain shared layout selectors.
for p in sorted((ROOT/'assets').glob('*.css')):
    old=p.read_text();s=old.replace('n11-spoiler-inner','archive-story-content')
    # Known exact simple rules; don't attempt generic CSS dead-code detection.
    s,n=re.subn(r'(?<![^{}\n])(?:\.n3-spoiler(?:\[open\])?(?: summary(?:::[a-z-]+)?| p)?|\.n11-spoiler-warning|\.prof-top \.n11-spoiler|\.facts dd \.n11-spoiler(?: summary)?|\.n11-spoiler\[open\]>summary|\.n11-spoiler \.ctl|\.n11-spoiler \.n8-reading,\.n11-spoiler \.n9-guide|body \.n3-spoiler summary::before)\{[^{}]*\}', '',s)
    stats['removed_unused_rules']+=n
    s=s.replace('.n11-method,.n11-spoiler{','.n11-method{').replace('.n11-method summary,.n11-spoiler summary{','.n11-method summary{').replace('.n11-spoiler summary:focus-visible,.n11-method summary:focus-visible{','.n11-method summary:focus-visible{')
    s=s.replace('.n11-spoiler-warning,#n19-hide,#n20-hide,.n5-preferences:has(#n5-reveal){display:none!important}','')
    # Remove obsolete items from shared selector lists, not the shared rules.
    for obsolete in ('.n11-spoiler','.n3-spoiler','.n5-preferences'):
        s=s.replace(','+obsolete+',',',').replace('('+obsolete+',','(').replace(','+obsolete+')',')')
    if s!=old:p.write_text(s);stats['assets_changed'].append(str(p))
# Legacy preview files remain valid for old shared URLs; generator writes new versioned assets.
(OUT/'cleanup.json').write_text(json.dumps(stats,indent=2))
print('M29 SOURCE CLEANUP',json.dumps(stats))
