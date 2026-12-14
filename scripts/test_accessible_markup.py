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
if __name__=='__main__':unittest.main()
