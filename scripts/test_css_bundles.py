#!/usr/bin/env python3
"""Synthetic tests for safe stylesheet merging and offline core registration."""
import json, tempfile, unittest
from pathlib import Path
from build_css_bundles import bundle
class TestCSSBundles(unittest.TestCase):
    def test_order_bytes_and_offline(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/'assets';a.mkdir()
            (a/'base.css').write_bytes(b'a{color:red}')
            (a/'override.css').write_bytes(b'a{color:blue;background:url(icon.svg)}')
            (a/'special.css').write_bytes(b'@import "extra.css";a{color:green}')
            (a/'extra.css').write_bytes(b'b{color:red}')
            (root/'sw.js').write_text("const core=['','other/'];\nself.addEventListener('install',()=>{});")
            head='<link rel="stylesheet" href="/assets/base.css">\n<link rel="stylesheet" href="/assets/override.css">\n'
            (root/'index.html').write_text('<html><head>'+head+'</head><body><p>Unchanged</p></body></html>')
            (root/'other').mkdir()
            (root/'other/index.html').write_text('<head><link rel="stylesheet" href="/assets/special.css"><link rel="stylesheet" href="/assets/base.css"></head>')
            r=bundle(root)
            self.assertEqual(r['homepage']['before_requests'],2)
            self.assertEqual(r['homepage']['after_requests'],1)
            self.assertEqual(r['skipped_runs']['special_directive'],1)
            self.assertEqual(r['bundle_count'],1)
            url=next(iter(r['bundles']))
            self.assertEqual((root/url.lstrip('/')).read_bytes(),b'a{color:red}\na{color:blue;background:url(icon.svg)}\n')
            self.assertIn(url.lstrip('/'),(root/'sw.js').read_text())
            self.assertIn('<body><p>Unchanged</p></body>',(root/'index.html').read_text())
            self.assertTrue((a/'base.css').is_file())
            with self.assertRaises(ValueError):bundle(root)
    def test_special_links_break_run(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/'assets';a.mkdir()
            for n in ('a','b','c'):(a/(n+'.css')).write_text('a{color:'+n+'}')
            (root/'sw.js').write_text("const core=[''];\nself.addEventListener('install',()=>{});")
            (root/'index.html').write_text('<head><link rel="stylesheet" href="/assets/a.css"><link rel="stylesheet" href="/assets/b.css" media="print"><link rel="stylesheet" href="/assets/c.css"><link rel="stylesheet" href="/assets/a.css"></head>')
            r=bundle(root)
            self.assertEqual(r['homepage']['before_requests'],4)
            self.assertEqual(r['homepage']['after_requests'],3)
            self.assertIn('media="print"',(root/'index.html').read_text())
if __name__=='__main__':unittest.main()
