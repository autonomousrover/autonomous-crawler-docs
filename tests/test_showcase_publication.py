"""The homepage is a visitor-facing view of registered evidence."""
import hashlib
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))


class ShowcasePublicationTests(unittest.TestCase):
    def test_selection_requires_executed_layout_provenance(self):
        from build_showcase_site import presentation
        source = dict(repository='https://github.com/pwdel/autonomous-crawler-lab',
                      commit='a019ecfc63d7610c69892f09fd2868c2f7ef4444',
                      path='experiments/interconnect_carrier_run.py')
        software = dict(name='KiCad', version='10.0.8', evidence='results/junction-carrier/run-05/manifest.json')
        preview = dict(path='preview.png', sha256=hashlib.sha256(b'fixture').hexdigest())
        layout = dict(id='junction-carrier-046', stage='layout', evidence_kind='documentation',
                      status='completed', sources=[source], software=[software], artifacts=[preview])
        others = [dict(layout, id=name, evidence_kind='simulation') for name in ('one','two','three')]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            research = root/'research'
            research.mkdir()
            def save(name, value):
                (research/(name+'.json')).write_text(json.dumps(value))
            (root/'preview.png').write_bytes(b'fixture')
            (root/'page.html').write_text('<main>Fixture</main>')
            save('registry', dict(nodes=[layout]+others))
            save('software', json.loads((ROOT/'research/software.json').read_text()))
            save('showcase', dict(schema_version=1, editions=[], research_graph='page.html', output='out'))
            save('showcase-selection', dict(cards=[
                dict(node_id=n['id'], preview=preview, experiment_page='page.html', results_page='page.html',
                     interactive=dict(path='page.html', source=source)) for n in [layout]+others]))
            data = presentation(root)
            self.assertEqual(data['registry']['nodes'][0], layout)
            self.assertEqual(data['selection']['cards'][0]['node_id'], layout['id'])
            for change in (dict(status='planned'), dict(stage='research'), dict(sources=[]),
                           dict(artifacts=[]), dict(software=[]), dict(software=[dict(software,version=None)]),
                           dict(software=[dict(software,evidence='')])):
                with self.subTest(change=change):
                    save('registry',dict(nodes=[dict(layout,**change)]+others))
                    with self.assertRaisesRegex(ValueError,'Selected experiment lacks executed evidence'):
                        presentation(root)

    def test_latest_visual_evidence_precedes_legacy_images(self):
        from build_showcase_site import review_page
        text=review_page('<main><h1>Visual evidence</h1><img src="old.jpg"></main>',ROOT)
        self.assertLess(text.index('id="homepage-showcase"'),text.index('src="old.jpg"'))

    def test_modern_archive_contains_previews_and_cad_module(self):
        from archive_showcase import archive
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            files={'index.html':'<main><img src="results/preview.png"></main>',
                   'assets/site.css':'body{}','engineering/packaging.html':'<main>CAD</main>',
                   'engineering/loaded.html':'<main>Replay</main>','engineering/electronics.html':'<main>Circuits</main>',
                   'showcase/demos/cad.html':'<main><script src="cad.js"></script></main>',
                   'showcase/demos/cad.js':'// synthetic renderer dependency',
                   'results/preview.png':'synthetic preview bytes',
                   'research/showcase-selection.json':json.dumps({'cards':[{'preview':{'path':'results/preview.png'}}]})}
            for path,content in files.items():
                target=root/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(content)
            def git(*args):return subprocess.check_output(['git',*args],cwd=root,text=True)
            git('init','-q');git('add','.');git('-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Synthetic archive source')
            archive(root,git('rev-parse','HEAD').strip(),'modern',interactive=True)
            for path in ['results/preview.png','showcase/demos/cad.js']:
                self.assertEqual((root/'showcase/archive/modern'/path).read_bytes(),(root/path).read_bytes())

    def test_gallery_and_software_precede_system_hierarchy(self):
        from build_showcase_site import homepage
        registry=json.loads((ROOT/'research/registry.json').read_text())
        text=homepage((ROOT/'index.html').read_text(),ROOT,registry)
        self.assertEqual(text.count('data-featured-experiment='),4)
        self.assertLess(text.index('id="demonstrations"'),text.index('data-milestone-overview'))
        self.assertLess(text.index('id="simulation-software"'),text.index('data-milestone-overview'))
        self.assertIn('engineering/afton/mission.html',text)
        self.assertNotIn('data-open-cad',text.split('id="mechanical-r2"')[0])
        self.assertEqual(text.count('data-open-cad'),1)
        self.assertIn('data-demo-src="engineering/mechanical-r2/index.html"',text)
        self.assertEqual(text.count('data-afton-phase='),5)
        phases=['afton-imagery-route-030','afton-terrain-gis-031','afton-colmap-032','afton-camera-tunnel-033','afton-rover-replay-034']
        positions=[text.index('data-afton-phase=\"'+ident+'\"') for ident in phases]
        self.assertEqual(positions,sorted(positions))
        self.assertIn('N/A',text)
        self.assertIn('history/stages/enclosure-complete-opening-013.html',text)

    def test_non_cad_feature_opens_its_actual_experiment(self):
        from unittest.mock import patch
        import copy
        import build_showcase_site as site
        data=copy.deepcopy(site.presentation(ROOT))
        data['selection']['cards'][0]['interactive']['path']='engineering/afton/mission.html'
        data['selection']['cards'][0]['results_page']='engineering/afton/mission.html'
        with patch.object(site,'presentation',return_value=data):
            text=site.homepage((ROOT/'index.html').read_text(),ROOT,data['registry'])
        self.assertNotIn('data-open-cad',text.split('id="mechanical-r2"')[0])
        self.assertEqual(text.count('data-open-cad'),1)
        self.assertIn('data-demo-src="engineering/mechanical-r2/index.html"',text)
        self.assertIn('href="engineering/afton/mission.html"',text)

    def test_non_cad_feature_keeps_the_existing_cad_demo(self):
        from unittest.mock import patch
        import build_showcase_site as site
        data=json.loads((ROOT/'research/showcase-selection.json').read_text())
        self.assertNotEqual(data['cards'][0]['interactive']['path'],'showcase/demos/cad.html')
        self.assertTrue((ROOT/'showcase/demos/cad.html').is_file())
        self.assertEqual(site.cad_demo(ROOT),{})

    def test_usage_is_evidence_derived_and_all_tools_are_accounted_for(self):
        from build_showcase_site import presentation
        data=presentation(ROOT)
        self.assertIn('loaded-crawler-011',data['usage']['mujoco'])
        self.assertEqual(data['usage']['freecad'],[])
        self.assertEqual(data['usage']['esp-idf'],[])
        self.assertIn('enclosure-complete-opening-013',data['usage']['build123d'])
        self.assertIn('lab-carrier-layout-v1',data['usage']['kicad'])
        self.assertIn('v1-browser-gallery',data['usage']['three'])
        self.assertEqual(len(data['selection']['cards']),4)

    def test_history_precedes_original_graph_and_preserves_archives(self):
        from build_showcase_site import history,frozen_pages
        original='<main><h1>Directed research history</h1><svg id="original-research-dag"></svg></main>'
        text=history(original,ROOT)
        self.assertLess(text.index('id="showcase-history"'),text.index('id="original-research-dag"'))
        self.assertIn('first-planning',text)
        self.assertIn('systems-overview',text)
        self.assertIn('data-showcase-edge="first-planning:systems-overview"',text)
        self.assertTrue(frozen_pages(ROOT))
        config=json.loads((ROOT/'research/showcase.json').read_text())
        for ref in config['editions']:
            self.assertEqual(hashlib.sha256((ROOT/ref['path']).read_bytes()).hexdigest(),ref['sha256'])

    def test_every_public_route_has_owner_including_frozen_archives(self):
        from build_showcase_site import frozen_pages
        pages=json.loads((ROOT/'research/pages.json').read_text())['pages']
        for path in frozen_pages(ROOT)|{'showcase/demos/cad.html'}:
            self.assertIn(path,pages,path)
        self.assertIn('homepage-showcase-publication-v1',pages['index.html'])
