"""Visual evidence must preserve the actual archived replay, including inhibited outputs."""
import json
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


if __name__=='__main__': unittest.main()
