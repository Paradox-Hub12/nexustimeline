#!/usr/bin/env python3
"""Create page-specific Comic Pop JPEG previews and static social metadata before deployment."""
from pathlib import Path
from html.parser import HTMLParser
from html import escape
from hashlib import sha256
import re, json
from PIL import Image, ImageDraw, ImageFont

ROOT=Path('docs')
VERSION='comic-pop-v30'
OUT=ROOT/'assets/social'/VERSION
OUT.mkdir(parents=True,exist_ok=True)
ORIGIN='https://nexustimeline.com'
INK='#171721'; CREAM='#fff7df'; WHITE='#fffdf4'
W,H=1200,630
FONTDIR=Path('/usr/share/fonts/truetype/dejavu')
BOLD=str(FONTDIR/'DejaVuSans-Bold.ttf')
REG=str(FONTDIR/'DejaVuSans.ttf')
def font(size,bold=True):
    return ImageFont.truetype(BOLD if bold else REG,size)
class Meta(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.meta={}; self.title=[]; self.h1=[]; self.in_title=False; self.in_h1=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='meta':
            key=a.get('property') or a.get('name')
            if key: self.meta[key.lower()]=a.get('content','')
        if tag=='title' and not self.title: self.in_title=True
        if tag=='h1' and not self.h1: self.in_h1=True
    def handle_endtag(self,tag):
        if tag=='title': self.in_title=False
        if tag=='h1': self.in_h1=False
    def handle_data(self,s):
        if self.in_title: self.title.append(s)
        if self.in_h1: self.h1.append(s)
def norm(s): return ' '.join(s.split())
def width(d,s,f): return d.textlength(s,font=f)
def lines_for(d,s,f,maxw):
    lines=[]; line=''
    for word in s.split():
        if width(d,word,f)>maxw:
            if line: lines.append(line);line=''
            piece=''
            for c in word:
                if piece and width(d,piece+c,f)>maxw: lines.append(piece);piece=c
                else: piece+=c
            line=piece
        else:
            trial=(line+' '+word).strip()
            if line and width(d,trial,f)>maxw: lines.append(line);line=word
            else: line=trial
    if line: lines.append(line)
    return lines
def fit(d,s,maxw,maxh,maxsize=76,minsize=30):
    for size in range(maxsize,minsize-1,-2):
        f=font(size); step=int(size*1.2); lines=lines_for(d,s,f,maxw)
        if len(lines)*step<=maxh: return f,lines,step
    f=font(minsize); step=int(minsize*1.2); lines=lines_for(d,s,f,maxw)
    cap=max(1,maxh//step)
    if len(lines)>cap:
        lines=lines[:cap]; last=lines[-1]
        while last and width(d,last+'…',f)>maxw: last=last[:-1]
        lines[-1]=last+'…'
    return f,lines,step
OVERRIDES={
    'index.html':('Marvel. In full colour.','Your Marvel timeline, watch order and multiverse guide.','THE MARVEL COMPANION','#ffcf36'),
    'fan-theories/index.html':('Fan theories & wild predictions','Explore the clues. Make your prediction.','FAN THEORY LAB','#ff82bd'),
    'doomsday-character-guide/index.html':('Doomsday character guide','Who they are. What they did. Where they are now.','ROAD TO DOOMSDAY','#8abaff'),
    'avengers-doomsday-guide/index.html':('Avengers: Doomsday','Everything to know before you watch.','EVENT GUIDE','#ff514c'),
    'road-to-doomsday/index.html':('Road to Doomsday','Avengers. X-Men. Fantastic Four.','STORY RECAP','#ffcf36'),
    'doctor-doom-explained/index.html':('Doctor Doom explained','The villain, the clues and the multiverse.','NEXUS EXPLAINED','#31dcac'),
    'comics/battleworld/index.html':('Battleworld: the complete guide','All 41 Secret Wars domains and their people.','COMICS GUIDE','#8abaff'),
    'comics/how-doom-built-battleworld/index.html':('How Doom built Battleworld','The Secret Wars comics story, 1984 to today.','COMICS STORY','#31dcac'),
    'explained/index.html':('Marvel explained','Understand the connections.','NEXUS EXPLAINED','#8abaff'),
    'watch-planner/index.html':('Marvel watch planner','Build your own viewing schedule.','MY NEXUS','#ffcf36'),
    'mcu-watch-order/index.html':('MCU watch order','Find your next Marvel story.','WATCH ORDER','#ffcf36'),
    'mcu-timeline/index.html':('MCU timeline','Explore the stories in chronological order.','TIMELINE','#8abaff'),
    'release-calendar/index.html':('Marvel release calendar','Films, series and upcoming releases.','RELEASE CALENDAR','#31dcac'),
    'updates/index.html':('Marvel updates','Source-checked news and announcements.','NEXUS NEWS','#ff82bd'),
}
def page_info(rel,m):
    if rel in OVERRIDES: return OVERRIDES[rel]
    parts=rel.split('/'); group=parts[0]
    title=norm(m.meta.get('og:title') or ''.join(m.title) or ''.join(m.h1))
    title=re.sub(r'\s*\|\s*(?:Nexus Timeline|My Nexus)\s*$','',title,flags=re.I)
    title=re.split(r'\s+[–—]\s+',title,maxsplit=1)[0]
    if group=='characters' and len(parts)>2:
        return title,'Origins, screen journey and connections.','CHARACTER FILE','#ff82bd'
    if group=='movies' and len(parts)>2:
        return norm(''.join(m.h1)) or title,'Story, timeline and character connections.','MOVIE FILE','#ffcf36'
    if group=='shows' and len(parts)>2:
        return norm(''.join(m.h1)) or title,'Story, episodes and character connections.','SERIES FILE','#8abaff'
    if group=='places' and len(parts)>2:
        return norm(''.join(m.h1)) or title,'Locations, worlds and screen appearances.','NEXUS ATLAS','#31dcac'
    if group=='my-nexus':
        return ('My Nexus' if len(parts)==2 else 'My Nexus: '+title),'Your personal Marvel viewing collection.','PERSONAL COLLECTION','#d9d0ff'
    if 'challenge' in group or group=='daily-nexus':
        return title,'Test your Marvel knowledge.','NEXUS CHALLENGE','#ffcf36'
    return title or norm(''.join(m.h1)) or 'Nexus Timeline','Discover the Marvel multiverse.','NEXUS GUIDE','#8abaff'
def render(title,sub,category,accent,dest):
    im=Image.new('RGB',(W,H),CREAM);d=ImageDraw.Draw(im)
    # Outer comic border, dramatic split-color right panel and halftone.
    d.rectangle((17,17,1182,612),fill=INK)
    d.rectangle((23,23,1176,606),fill=CREAM)
    d.polygon([(865,23),(1176,23),(1176,606),(765,606)],fill=accent)
    d.polygon([(1032,23),(1176,23),(1176,255),(883,425)],fill='#617cff')
    d.polygon([(765,606),(1176,606),(1176,420)],fill='#ff514c')
    for y in range(35,600,16):
        for x in range(790,1175,16):
            if x>865-(y-23)*100/583:
                d.ellipse((x,y,x+3,y+3),fill=INK)
    # Original abstract portal motif, no third-party character art.
    cx,cy=1006,308
    for r,fill in [(145,INK),(136,WHITE),(109,INK),(103,'#ffcf36'),(79,INK),(74,'#ff82bd'),(48,INK),(42,'#31dcac')]:
        d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=fill)
    for x,y in [(1124,128),(890,461),(1120,502)]:
        d.polygon([(x,y-22),(x+6,y-6),(x+22,y),(x+6,y+6),(x,y+22),(x-6,y+6),(x-22,y),(x-6,y-6)],fill=WHITE,outline=INK,width=3)
    # Main copy area intentionally clear, sized for a small chat preview.
    d.rectangle((56,49,363,103),fill=INK)
    d.text((70,58),'NEXUS TIMELINE',font=font(29),fill=WHITE)
    catf=font(23); cw=int(width(d,category,catf))+30
    d.rectangle((56,130,56+cw,169),fill=accent,outline=INK,width=3)
    d.text((70,136),category,font=catf,fill=INK)
    f,lines,step=fit(d,title,725,255)
    y=197
    for line in lines:
        d.text((53,y),line,font=f,fill=INK)
        y+=step
    sf,sl,ss=fit(d,sub,695,84,30,23)
    for i,line in enumerate(sl): d.text((57,466+i*ss),line,font=sf,fill=INK)
    d.line((56,552,735,552),fill=INK,width=3)
    d.text((57,563),'nexustimeline.com',font=font(25),fill=INK)
    im.save(dest,'JPEG',quality=87,optimize=True,progressive=False,subsampling=0)
    with Image.open(dest) as check:
        if check.size!=(1200,630) or check.format!='JPEG': raise ValueError(f'Invalid preview: {dest}')
def social_tag(match):
    m=re.search(r'\b(?:property|name)\s*=\s*["\']([^"\']+)["\']',match.group(0),re.I)
    if not m: return match.group(0)
    key=m.group(1).lower()
    return '' if key=='og:image' or key.startswith('og:image:') or key=='twitter:image' or key.startswith('twitter:image:') else match.group(0)
report=[]
for path in sorted(ROOT.rglob('*.html')):
    raw=path.read_text(encoding='utf-8')
    rel=path.relative_to(ROOT).as_posix()
    m=Meta();m.feed(raw)
    title,sub,category,accent=page_info(rel,m)
    name=sha256(json.dumps([rel,VERSION,title,sub,category,accent],ensure_ascii=False).encode()).hexdigest()[:24]+'.jpg'
    dest=OUT/name
    render(title,sub,category,accent,dest)
    url=f'{ORIGIN}/assets/social/{VERSION}/{name}'
    alt=escape(f'Nexus Timeline Comic Pop preview: {title}',quote=True)
    tags=f'<meta property="og:image" content="{url}"><meta property="og:image:secure_url" content="{url}"><meta property="og:image:type" content="image/jpeg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="{alt}"><meta name="twitter:image" content="{url}"><meta name="twitter:image:alt" content="{alt}">'
    # Update actual server-served HTML, not browser JS. Preserve all other metadata.
    head_end=raw.lower().find('</head>')
    if head_end<0: raise ValueError(f'No head: {rel}')
    head=re.sub(r'<meta\b[^>]*>',social_tag,raw[:head_end],flags=re.I)
    new=head+tags+'\n'+raw[head_end:]
    path.write_text(new,encoding='utf-8')
    if new.count('property="og:image"')!=1 or new.count('name="twitter:image"')!=1: raise ValueError(f'Duplicate social metadata: {rel}')
    report.append({'page':rel,'title':title,'image':url,'bytes':dest.stat().st_size})
if len({r['image'] for r in report})!=len(report): raise ValueError('Duplicate image URL')
Path('audit-results').mkdir(exist_ok=True)
Path('audit-results/social-previews.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('COMIC POP SOCIAL PREVIEWS')
print(json.dumps({'pages':len(report),'unique_images':len(report),'total_bytes':sum(r['bytes'] for r in report),'largest_bytes':max(r['bytes'] for r in report),'sample':[r for r in report if r['page'] in OVERRIDES]},ensure_ascii=False,indent=2))
