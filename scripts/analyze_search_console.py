#!/usr/bin/env python3
"""Local/private Search Console export analysis for Nexus Timeline.
No uploads, credentials or network requests. CSV directory/ZIP and Excel supported.
"""
import argparse, csv, io, json, math, re, zipfile
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

DIMENSIONS={'queries':('top queries','query','queries'),'pages':('top pages','page','pages'),
            'countries':('country','countries'),'devices':('device','devices'),
            'dates':('date','dates'),'search appearance':('search appearance',),
            'query_pages':('query','page')}
METRICS=('clicks','impressions','position')
def norm(x): return ' '.join(str(x or '').strip().lower().split())
def number(x):
    if isinstance(x,bool) or x is None: raise ValueError('Missing or invalid metric')
    if isinstance(x,str): x=x.strip().replace(',','')
    n=float(x)
    if not math.isfinite(n) or n<0: raise ValueError('Invalid numeric value')
    return n
def sheets(path):
    path=Path(path)
    def rows(data): return list(csv.reader(io.StringIO(data.decode('utf-8-sig'))))
    if path.is_dir():
        return [(f.stem,rows(f.read_bytes())) for f in sorted(path.glob('*.csv'))]
    if path.suffix.lower()=='.zip':
        with zipfile.ZipFile(path) as z:
            return [(Path(n).stem,rows(z.read(n))) for n in z.namelist() if n.lower().endswith('.csv') and not n.startswith('__MACOSX/')]
    if path.suffix.lower()=='.xlsx':
        try: from openpyxl import load_workbook
        except ImportError as e: raise ValueError('For Excel: pip install openpyxl; or export CSV ZIP') from e
        w=load_workbook(path,read_only=True,data_only=True)
        try: return [(s.title,list(s.values)) for s in w.worksheets]
        finally: w.close()
    if path.suffix.lower()=='.csv': return [(path.stem,rows(path.read_bytes()))]
    raise ValueError('Expected CSV, CSV directory, CSV ZIP or XLSX')
def iso(x):
    if isinstance(x,datetime):return x.date().isoformat()
    if isinstance(x,date):return x.isoformat()
    return date.fromisoformat(str(x).strip()).isoformat()
def parse(path):
    result={}; notes=[]; filters={}
    for name,rows in sheets(path):
        if not rows:continue
        header=[norm(v) for v in rows[0]]
        if norm(name)=='filters':
            for row in rows[1:]:
                if len(row)>=2 and row[0] is not None:filters[str(row[0])]=str(row[1])
            continue
        if not all(k in header for k in METRICS):
            notes.append('Skipped non-standard/summary sheet: '+name);continue
        q=next((k for k in ('query','top queries','queries') if k in header),None)
        p=next((k for k in ('page','top pages','pages') if k in header),None)
        if q and p:dim='query_pages';keys=[q,p]
        else:
            match=next(((k,h) for k,vals in DIMENSIONS.items() if k!='query_pages' for h in vals if h in header),None)
            if not match:notes.append('Unknown dimension: '+name);continue
            dim,key=match;keys=[key]
        if dim in result:raise ValueError('Duplicate dimension: '+dim)
        data={}
        for row in rows[1:]:
            if not row or all(v is None or v=='' for v in row):continue
            vals=dict(zip(header,row))
            raw=[vals.get(k) for k in keys]
            if any(v is None or str(v).strip()=='' for v in raw):raise ValueError('Blank dimension in '+name)
            key=tuple(iso(v) if dim=='dates' else str(v).strip() for v in raw)
            if key in data:raise ValueError('Duplicate row key in '+name+': '+str(key))
            c,i=(number(vals.get(k)) for k in ('clicks','impressions'))
            pos=number(vals.get('position')) if i or vals.get('position') not in (None,'') else 0
            if c!=int(c) or i!=int(i) or (i>0 and pos<1):raise ValueError('Invalid counts/position in '+name)
            if i==0 and c:raise ValueError('Clicks without impressions')
            data[key]={'clicks':int(c),'impressions':int(i),'position':pos if i else None,'ctr':c/i if i else None}
        result[dim]=data
        if len(data)>=1000 and dim!='dates':notes.append(dim+': >=1000 rows; UI export may be truncated')
    if not result:raise ValueError('No supported metric tables. Use separate standard exports, not comparison-column exports.')
    return result,notes,filters
def summarize(rows):
    c=sum(r['clicks'] for r in rows.values()); i=sum(r['impressions'] for r in rows.values())
    pos=sum(r['impressions']*(r['position'] or 0) for r in rows.values())
    return {'rows':len(rows),'clicks':c,'impressions':i,'ctr':c/i if i else None,'position':pos/i if i else None}
def period(start,end):
    a,b=date.fromisoformat(start),date.fromisoformat(end)
    if b<a:raise ValueError('Invalid period')
    return {'start':start,'end':end,'days':(b-a).days+1}
def verify_dates(data,p):
    for (d,) in data.get('dates',{}):
        if not p['start']<=d<=p['end']:raise ValueError('Date outside declared period: '+d)
def canonical_status(url,canon):
    u=urlsplit(url)
    if u.scheme!='https' or u.netloc!='nexustimeline.com':return 'noncanonical_host_or_scheme'
    return 'listed_public_canonical' if url in canon else 'not_in_current_sitemap_review'
def bucket(position):
    if position is None:return 'unknown'
    return '1-3' if position<=3 else '4-10' if position<=10 else '11-20' if position<=20 else '21+'
def opportunities(rows,minimum=30):
    groups=defaultdict(list)
    for key,r in rows.items():
        if r['impressions']>=minimum:groups[bucket(r['position'])].append(r)
    benchmark={b:summarize({(str(i),):r for i,r in enumerate(rs)})['ctr'] for b,rs in groups.items() if len(rs)>=5}
    items=[]
    for key,r in rows.items():
        if r['impressions']<minimum:continue
        b=bucket(r['position']);ref=benchmark.get(b)
        gap=max(0,(ref-r['ctr'])*r['impressions']) if ref is not None and r['ctr'] is not None else None
        if b in ('1-3','4-10') and gap is not None and gap>0:action='Review snippet and intent against comparable site rows'
        elif b=='11-20':action='Review content depth and relevant internal links'
        elif b=='21+':action='Review relevance and whether intent is served'
        else:action='Monitor; inspect actual search results before editing'
        items.append({'key':list(key),**r,'position_band':b,'site_band_ctr':ref,'illustrative_click_gap':round(gap,2) if gap is not None else None,'recommendation':action})
    return sorted(items,key=lambda x:(-(x['illustrative_click_gap'] or 0),-x['impressions'],x['key']))
def compare(now,old):
    out=[]
    for key in set(now)|set(old):
        n=now.get(key);o=old.get(key)
        out.append({'key':list(key),'current':n,'previous':o,'click_delta':n['clicks']-o['clicks'] if n and o else None,'impression_delta':n['impressions']-o['impressions'] if n and o else None,'coverage':'both' if n and o else 'one export only; absence is not zero'})
    return sorted(out,key=lambda x:(-(abs(x['click_delta']) if x['click_delta'] is not None else -1),x['key']))
def overlap(rows,minimum):
    by=defaultdict(list)
    for (q,p),r in rows.items():
        if r['impressions']>=minimum:by[q].append({'page':p,**r})
    return [{'query':q,'pages':sorted(rs,key=lambda r:-r['impressions']),'note':'Multiple landing pages are a review signal, not proof of cannibalization.'} for q,rs in sorted(by.items()) if len(rs)>1]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('current');p.add_argument('--start',required=True);p.add_argument('--end',required=True)
    p.add_argument('--previous');p.add_argument('--previous-start');p.add_argument('--previous-end')
    p.add_argument('--search-type',required=True,choices=['web','image','video','news','discover','googleNews','webMultimodal'])
    p.add_argument('--property',required=True,choices=['sc-domain:nexustimeline.com','https://nexustimeline.com/'])
    p.add_argument('--filters',default='none',help='Describe filters; use the same filters for both exports')
    p.add_argument('--min-impressions',type=int,default=30);p.add_argument('--out',default='private-seo-results/report.json')
    args=p.parse_args()
    if args.min_impressions<1:p.error('minimum must be positive')
    cur,notes,filters=parse(args.current);cp=period(args.start,args.end);verify_dates(cur,cp)
    report={'source':'user-provided Search Console export','property':args.property,'search_type':args.search_type,'declared_filters':args.filters,'export_filters':filters,'period':cp,'notes':notes,'dimension_totals':{k:summarize(v) for k,v in cur.items()},'limitations':['Tables use different aggregation; never add across dimensions. Query tables may omit anonymized queries and exports may be truncated.','Position is an impression-weighted average, not a fixed ranking. Site band CTR uses at least five eligible rows, not a universal CTR benchmark.','Illustrative click gap is a prioritization estimate, not a forecast. Do not attribute changes to a specific deployment without further evidence.','Google data is typically delayed; choose finalized comparable dates. Missing exported rows are not zero.']}
    canon={x.text for x in ET.parse('docs/sitemap.xml').findall('.//{*}loc')}
    report['opportunities']={k:opportunities(cur[k],args.min_impressions) for k in ('queries','pages') if k in cur}
    report['page_inventory']=[{'page':key[0],'status':canonical_status(key[0],canon),**v} for key,v in cur.get('pages',{}).items()]
    report['query_page_overlap']=overlap(cur['query_pages'],args.min_impressions) if 'query_pages' in cur else None
    if args.previous:
        if not args.previous_start or not args.previous_end:p.error('previous dates required')
        pp=period(args.previous_start,args.previous_end)
        if pp['days']!=cp['days'] or pp['end']>=cp['start']:p.error('Use equal-length non-overlapping periods')
        prev,pnotes,pfilters=parse(args.previous);verify_dates(prev,pp)
        # Different date filter values expected; check remaining reported filters if both exports provide them.
        def comparable(f):return {norm(k):norm(v) for k,v in f.items() if 'date' not in norm(k)}
        if filters and pfilters and comparable(filters)!=comparable(pfilters):p.error('Reported filters differ')
        report['previous_period']=pp;report['previous_export_filters']=pfilters;report['notes']+=pnotes
        report['previous_dimension_totals']={k:summarize(v) for k,v in prev.items()}
        report['comparison']={k:compare(cur[k],prev[k]) for k in ('queries','pages','devices','countries') if k in cur and k in prev}
    out=Path(args.out).resolve()
    if out.is_relative_to(Path('docs').resolve()):p.error('Private reports cannot be written to docs')
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print('Private report written:',out)
if __name__=='__main__': main()
