import tempfile,unittest
from pathlib import Path
from optimize_accessible_markup import transform
class TestMarkup(unittest.TestCase):
    def test_prune_and_labels(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d)
            (r/'index.html').write_text('<a class="skip" href="#main">Skip</a><main id="main"><label for="a">A</label><input id="a"><input id="b"><label>C<select id="c"></select></label></main><script src="/assets/nexus-v5.js" defer></script>')
            (r/'other.html').write_text('<main id="main"><button data-n7-filter="all">All</button></main><script src="/assets/nexus-v5.js"></script>')
            report=transform(r)
            self.assertEqual(report['v5_removed_pages'],1)
            self.assertEqual(report['v5_retained_pages'],1)
            self.assertEqual(report['skip_targets_enhanced'],1)
            self.assertEqual([x['id'] for x in report['static_form_label_candidates']],['b'])
            self.assertIn('tabindex="-1"',(r/'index.html').read_text())
            self.assertIn('nexus-v5.js',(r/'other.html').read_text())
    def test_daily_data_conservative_pruning(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d)
            bank='<script src="/assets/daily-data.js"></script>'
            runtime='<script src="/assets/nexus-v4.js" data-mode="prod"></script>'
            variants={'plain':'','quiz':'<div id="n6-quiz"></div>','spot':'<div data-weekly-spotlight></div>','other':'<script src="/assets/unknown.js"></script>','inline':'<script>window.example=1</script>','practice':'<div id="n8-practice"></div>'}
            for name,extra in variants.items():
                (r/(name+'.html')).write_text('<main id="main">'+extra+'</main>'+bank+runtime)
            report=transform(r)
            self.assertEqual(report['daily_data_removed_pages'],1)
            self.assertNotIn('daily-data.js',(r/'plain.html').read_text())
            self.assertIn('nexus-v4.js',(r/'plain.html').read_text())
            for name in variants:
                if name!='plain':self.assertIn('daily-data.js',(r/(name+'.html')).read_text())
if __name__=='__main__':unittest.main()
