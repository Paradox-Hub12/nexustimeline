#!/usr/bin/env python3
"""Review and optionally submit an explicit changed-page manifest to IndexNow.
Dry-run by default. No automatic repeated notification. The ownership key is public.
"""
import argparse, json, re, urllib.request
from urllib.parse import urlsplit
from pathlib import Path
from xml.etree import ElementTree as ET
p=argparse.ArgumentParser()
p.add_argument('--manifest',default='audit/indexnow-o4-manifest.json')
p.add_argument('--submit',action='store_true',help='Send reviewed URLs after live ownership and publication checks')
args=p.parse_args()
m=json.loads(Path(args.manifest).read_text())
host='nexustimeline.com'
origin='https://'+host
assert m['host']==host
keyurl=m['keyLocation']
key=urlsplit(keyurl).path.strip('/').removesuffix('.txt')
assert re.fullmatch(r'[a-f0-9]{32}',key) and keyurl==origin+'/'+key+'.txt'
urls=[r['url'] for r in m['urls']]
assert 0<len(urls)<=10000 and len(set(urls))==len(urls)
for url in urls:
    u=urlsplit(url)
    assert u.scheme=='https' and u.netloc==host and not u.query and not u.fragment and u.path.endswith('/')
    assert not u.path.startswith(('/my-nexus/','/marvel-wrapped/'))
assert all(r.get('marker') for r in m['urls'])
if not args.submit:
    print(json.dumps({'mode':'dry-run','host':host,'urlList':urls,'submitted':False},indent=2))
    raise SystemExit(0)
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'NexusTimelineIndexNow/1.0'}),timeout=25) as r:
        if urlsplit(r.geturl()).netloc!=host or urlsplit(r.geturl()).scheme!='https':raise ValueError('Unexpected redirect')
        return r.read()
assert fetch(keyurl).decode().strip()==key,'Live ownership key not published'
live=set(x.text for x in ET.fromstring(fetch(origin+'/sitemap.xml')).findall('.//{*}loc'))
for item in m['urls']:
    assert item['url'] in live,'Not listed in live sitemap'
    assert item['marker'] in fetch(item['url']).decode('utf-8'),'Changed content not yet verified live'
payload=json.dumps({'host':host,'key':key,'keyLocation':keyurl,'urlList':urls}).encode()
req=urllib.request.Request('https://api.indexnow.org/indexnow',data=payload,headers={'Content-Type':'application/json; charset=utf-8'},method='POST')
with urllib.request.urlopen(req,timeout=30) as r:
    print(json.dumps({'mode':'submit','status':r.status,'url_count':len(urls),'note':'Acceptance is not indexing confirmation.'}))
