"""Visual evidence must preserve the actual archived replay, including inhibited outputs."""
import json
import hashlib
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))


class ControllerResultsTests(unittest.TestCase):
    def test_all_cases_and_rows_survive_visual_publication(self):
        from render_controller_results import load_recording,results_body
        rows,summary,origin=load_recording(ROOT)
        self.assertEqual(len(rows),466)
        self.assertEqual(len({row['scenario'] for row in rows}),8)
        self.assertIsNone(rows[0]['esc_us'])
        self.assertEqual(rows[0]['time_ms'],rows[1]['time_ms'])
        self.assertEqual(origin['commit'],'ea2df8973e9ece6291877d6fb122f14630e0b34c')
        text=results_body(rows,summary,origin)
        self.assertEqual(text.count('data-event-row='),466)
        self.assertEqual(text.count('data-case='),8)
        self.assertIn('Inhibited',text)
        self.assertIn('Node 26.13.1',text)
        self.assertIn('not a new simulation',text)

    def test_figures_and_screenshots_match_their_manifests(self):
        figures=ROOT/'controller/assets/results'
        manifest=json.loads((figures/'render-manifest.json').read_text())
        self.assertEqual(len(manifest['output_sha256']),16)
        for name,digest in manifest['output_sha256'].items():
            self.assertEqual(hashlib.sha256((figures/name).read_bytes()).hexdigest(),digest)
        screenshots=ROOT/'review/screenshots'
        capture=json.loads((screenshots/'capture-manifest.json').read_text())
        self.assertEqual(len(capture['screenshots']),16)
        self.assertEqual(sum(s['category']=='Recorded EXP-001 trace' for s in capture['screenshots']),8)
        for shot in capture['screenshots']:
            self.assertEqual(hashlib.sha256((screenshots/shot['file']).read_bytes()).hexdigest(),shot['screenshot_sha256'])


if __name__=='__main__': unittest.main()
