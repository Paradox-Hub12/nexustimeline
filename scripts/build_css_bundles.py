#!/usr/bin/env python3
"""Production-only stylesheet bundling. Preserve order and bytes, keep source CSS.
Run on the disposable deployment checkout, after source normalization.
Only adjacent plain same-directory stylesheet links are eligible. Special
stylesheets, imports, namespace declarations and charset directives are retained.
"""
import argparse, hashlib, json, re, gzip
from collections import Counter
from pathlib import Path

LINK = re.compile(r'<link rel="stylesheet" href="(/assets/[A-Za-z0-9_-]+\.css)">')
RUN = re.compile(r'(?:<link rel="stylesheet" href="/assets/[A-Za-z0-9_-]+\.css">[ \t\r\n]*){2,}')
ANY_LOCAL_CSS = re.compile(r'<link\b[^>]*\bhref=["\x27](/assets/[^"\x27<>]+\.css)["\x27][^>]*>', re.I)
UNSAFE = re.compile(rb'@(?:charset|import|namespace)\b', re.I)
WORKER_ANCHOR = "self.addEventListener('install',"

def bundle(root):
    root=Path(root)
    assets=root/'assets'
    worker=root/'sw.js'
    worker_text=worker.read_text(encoding='utf-8')
    if '/* P5 generated CSS core */' in worker_text:
        raise ValueError('Already bundled; start from the unmodified source checkout.')
    if WORKER_ANCHOR not in worker_text:
        raise ValueError('Unexpected service worker layout.')
    content_cache={}
    def contents(url):
        if url not in content_cache:
            content_cache[url]=(root/url.lstrip('/')).read_bytes()
        return content_cache[url]
    manifest={}
    rows=[]
    original_usage=Counter()
    optimized_usage=Counter()
    skipped=Counter()
    for page in sorted(root.rglob('*.html')):
        raw=page.read_text(encoding='utf-8')
        head_end=raw.find('</head>')
        if head_end<0:
            raise ValueError('Missing head: '+str(page))
        head=raw[:head_end]
        before=ANY_LOCAL_CSS.findall(head)
        original_usage.update(before)
        def merge(match):
            urls=LINK.findall(match.group())
            chunks=[contents(u) for u in urls]
            # Conservative skip even if a directive happens to occur in a comment.
            if any(UNSAFE.search(c) for c in chunks):
                skipped['special_directive']+=1
                return match.group()
            # All original and bundled stylesheets share /assets, preserving relative URLs.
            # Explicit separators preserve valid end-of-file token boundaries and cascade order.
            data=b'\n'.join(chunks)+b'\n'
            name='nexus-css-'+hashlib.sha256(data).hexdigest()[:24]+'.css'
            path=assets/name
            if path.exists() and path.read_bytes()!=data:
                raise ValueError('Bundle digest collision: '+name)
            if not path.exists():path.write_bytes(data)
            url='/assets/'+name
            content_cache[url]=data
            record={'sources':urls,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
            if url in manifest and manifest[url]['sources']!=urls:
                # Identical bytes may arise from a different source sequence; preserve provenance.
                sequences=manifest[url].setdefault('additional_source_sequences',[])
                if urls not in sequences:sequences.append(urls)
            else:manifest.setdefault(url,record)
            tail=match.group()[len(match.group().rstrip()):]
            return '<link rel="stylesheet" href="'+url+'">'+tail
        transformed=RUN.sub(merge,head)
        after=ANY_LOCAL_CSS.findall(transformed)
        optimized_usage.update(after)
        if transformed!=head:
            page.write_text(transformed+raw[head_end:],encoding='utf-8')
        before_bytes=sum(len(contents(u)) for u in set(before))
        after_bytes=sum(len(contents(u)) for u in set(after))
        def gzip_bytes(urls):return sum(len(gzip.compress(contents(u),compresslevel=6,mtime=0)) for u in set(urls))
        path=page.relative_to(root).as_posix()
        route='/'+(path[:-10] if path.endswith('index.html') else path)
        rows.append({'page':route,'before_requests':len(before),'after_requests':len(after),'before_bytes':before_bytes,'after_bytes':after_bytes,'before_gzip_estimate':gzip_bytes(before),'after_gzip_estimate':gzip_bytes(after)})
    # Core pages must retain offline CSS. Derive only their bundle URLs from the
    # original core array, rather than precaching every possible page-specific bundle.
    m=re.search(r'\bcore=(\[[^\n]*?\]);',worker_text)
    if not m:raise ValueError('Service worker core array not found')
    core_paths=re.findall(r"'([^']*)'",m.group(1))
    required=set()
    for rel in core_paths:
        if rel=='' or rel.endswith('/'):
            p=root/rel/'index.html'
            if not p.is_file():raise ValueError('Missing core page '+rel)
            required.update(u.lstrip('/') for u in ANY_LOCAL_CSS.findall(p.read_text(encoding='utf-8')) if u in manifest)
    inject='/* P5 generated CSS core */\ncore.push(...'+json.dumps(sorted(required))+');\n'
    worker.write_text(worker_text.replace(WORKER_ANCHOR,inject+WORKER_ANCHOR,1),encoding='utf-8')
    report={'scope':'Production build only. Stylesheet concatenation preserves source order and retains original CSS; no generic dead-rule deletion. Gzip estimates are not network timings.','html_pages':len(rows),'pages_with_fewer_css_requests':sum(r['after_requests']<r['before_requests'] for r in rows),'total_css_references_before':sum(r['before_requests'] for r in rows),'total_css_references_after':sum(r['after_requests'] for r in rows),'bundle_count':len(manifest),'offline_core_bundles':sorted(required),'skipped_runs':dict(skipped),'homepage':next((r for r in rows if r['page']=='/'),{}),'source_usage':dict(original_usage),'optimized_usage':dict(optimized_usage),'bundles':manifest,'pages':rows}
    if not manifest:raise ValueError('No eligible stylesheet runs found')
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',default='docs')
    p.add_argument('--out',default='audit-results/css-bundles.json')
    args=p.parse_args()
    r=bundle(Path(args.root))
    out=Path(args.out);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print('P5 CSS BUNDLE',json.dumps({k:r[k] for k in ('html_pages','pages_with_fewer_css_requests','total_css_references_before','total_css_references_after','bundle_count','homepage','skipped_runs')}))
if __name__=='__main__':main()
