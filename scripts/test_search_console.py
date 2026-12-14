#!/usr/bin/env python3
"""Synthetic fixtures only; these are NOT actual Nexus performance figures."""
import tempfile, unittest, csv, sys, json, subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import analyze_search_console as a
class TestSearchConsole(unittest.TestCase):
    def test_weighting_and_missing(self):
        rows={('a',):{'clicks':1,'impressions':10,'position':2,'ctr':.1},('b',):{'clicks':5,'impressions':100,'position':10,'ctr':.05}}
        self.assertAlmostEqual(a.summarize(rows)['ctr'],6/110)
        self.assertAlmostEqual(a.summarize(rows)['position'],1020/110)
        self.assertIsNone(a.compare(rows,{('a',):rows[('a',)]})[1]['click_delta'])
    def test_no_universal_ctr(self):
        r={('a',):{'clicks':1,'impressions':100,'position':3,'ctr':.01}}
        self.assertIsNone(a.opportunities(r)[0]['site_band_ctr'])
    def test_export_and_cli(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);f=root/'Queries.csv'
            f.write_text('Top queries,Clicks,Impressions,CTR,Position\nnexus synthetic,2,100,2%,7\n',encoding='utf-8')
            data,notes,filters=a.parse(f)
            self.assertEqual(data['queries'][('nexus synthetic',)]['ctr'],.02)
            out=root/'report.json'
            subprocess.run([sys.executable,'scripts/analyze_search_console.py',str(f),'--start','2026-11-01','--end','2026-11-28','--property','sc-domain:nexustimeline.com','--search-type','web','--out',str(out)],check=True)
            self.assertEqual(json.loads(out.read_text())['dimension_totals']['queries']['clicks'],2)
    def test_zero_impression_day_blank_position(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'Chart.csv'
            f.write_text('Date,Clicks,Impressions,CTR,Position\n2026-11-01,0,0,,\n2026-11-02,2,100,2%,7\n')
            data,_,_=a.parse(f)
            self.assertIsNone(data['dates'][('2026-11-01',)]['position'])
            self.assertEqual(a.summarize(data['dates'])['position'],7)
            f.write_text('Date,Clicks,Impressions,CTR,Position\n2026-11-02,2,100,2%,\n')
            with self.assertRaises(ValueError):a.parse(f)
    def test_duplicate_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'Queries.csv';f.write_text('Query,Clicks,Impressions,Position\na,1,10,3\na,1,10,3\n')
            with self.assertRaises(ValueError):a.parse(f)
    def test_overlap_requires_combined_dimension(self):
        self.assertEqual(len(a.overlap({('q','p1'):{'impressions':50},('q','p2'):{'impressions':60}},30)),1)
if __name__=='__main__':unittest.main()
