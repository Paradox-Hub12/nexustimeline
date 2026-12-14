#!/usr/bin/env python3
"""Validate registered explorer data without asserting factual canon."""
from pathlib import Path
import json
from collections import Counter
root=Path('docs')
def load(name):return json.loads((root/'assets'/name).read_text())
def valid(p):return isinstance(p,str) and not p.startswith('/') and '..' not in p.split('/') and (root/p/'index.html').is_file()
def check(p):assert valid(p), f'Missing registered route: {p}'
g=load('relationship-seed.json')
ids=[n['id'] for n in g['nodes']]
assert len(ids)==len(set(ids)), 'Duplicate graph node'
for p in ids:check(p)
idset=set(ids)
keys=[]
for e in g['edges']:
    assert e['from'] in idset and e['to'] in idset, e
    assert e['from']!=e['to'] and e['kind'] in ('screen_context','editorial_related'), e
    assert e['source_registers'], e
    for s in e['source_registers']:assert Path(s).is_file(),s
    keys.append((e['from'],e['to'],e['kind']))
assert len(keys)==len(set(keys)), 'Duplicate directed graph edge'
j=load('nexus-journeys.json')
for group in ('artifacts','characters'):
    assert len({r['id'] for r in j[group]})==len(j[group])
    for r in j[group]:
        check(r['id'])
        for p in r.get('viewing',[])+r.get('related',[]):check(p)
        for t in r['tracks']:
            assert t['steps']
            for s in t['steps']:
                if s.get('title'):check(s['title'])
a=load('nexus-events-atlas.json')
for r in a['events']+a['locations']:
    check(r['id'])
    for k in ('people','objects','related','screen','places','events'):
        for p in r.get(k,[]):check(p)
for c in a['chains']:
    for p in c['steps']:check(p)
c=load('nexus-comparisons.json')
for w in c['worlds']:
    for p in w['titles']+w['related']:check(p)
for r in c['comparisons']:
    for v in r['versions']:
        for p in v['titles']:check(p)
        if v.get('entry'):check(v['entry'])
summary={'graph_nodes':len(ids),'graph_edges':len(keys),'journeys':len(j['artifacts'])+len(j['characters']),'events':len(a['events']),'locations':len(a['locations']),'world_comparisons':len(c['worlds']),'identity_groups':len(c['comparisons']),'scope':'Structural validation only'}
out=Path('audit-results');out.mkdir(exist_ok=True)
(out/'interactive-data.json').write_text(json.dumps(summary,indent=2))
print('M39 INTERACTIVE DATA',json.dumps(summary))
