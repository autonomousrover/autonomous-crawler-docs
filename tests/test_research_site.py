"""Research registration and preserved-URL integration tests."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import hashlib
import shutil
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))


class ResearchSiteTests(unittest.TestCase):
    def test_controller_is_framed_as_executed_host_experiment(self):
        text=(ROOT/'controller/index.html').read_text()
        self.assertIn('data-controller-experiment="EXP-001"',text)
        pages=json.loads((ROOT/'research/pages.json').read_text())['pages']
        self.assertIn('controller-command-replay-001',pages['controller/index.html'])
        self.assertIn('v1-controller-guide',pages['controller/index.html'])

    def test_software_catalog_and_focused_program_are_generated(self):
        from build_controller_study import catalog_body,program_body
        registry=json.loads((ROOT/'research/registry.json').read_text())
        catalog=json.loads((ROOT/'research/software-platforms.json').read_text())
        sources=json.loads((ROOT/'research/evidence/software-platform-sources-2026-12-01.json').read_text())
        body=catalog_body(catalog,sources)
        self.assertEqual(body.count('data-platform='),len(catalog['platforms']))
        self.assertIn('4.0.1',body)
        self.assertIn('Candidate; version not selected',body)
        program=program_body(registry)
        self.assertIn('pi-lifecycle-002',program)
        self.assertIn('gnss-uart-breadboard-003',program)
        self.assertIn('edge-cloud-hybrid-005',program)
        self.assertIn('planned',program)

    def test_program_progress_tracks_completed_followup(self):
        from build_controller_study import program_body
        registry=json.loads((ROOT/'research/registry.json').read_text())
        next(n for n in registry['nodes'] if n['id']=='pi-lifecycle-002')['status']='completed'
        program=program_body(registry)
        self.assertIn('3 completed; 6 planned',program)
        self.assertNotIn('EXP-002 through EXP-008 remain planned',program)

    def test_history_build_preserves_unmanaged_files(self):
        from build_research import publish_history
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)/'history';output.mkdir()
            (output/'.research-generated').write_text('owned\n')
            (output/'index.html').write_bytes(b'old generated page')
            duplicate=output/'graph 2.html';duplicate.write_bytes(b'user sync copy')
            expected={Path('.research-generated'):b'owned\n',Path('index.html'):b'new generated page'}
            publish_history(output,expected,{Path('.research-generated'),Path('index.html')})
            self.assertEqual(duplicate.read_bytes(),b'user sync copy')
            self.assertEqual((output/'index.html').read_bytes(),b'new generated page')
            publish_history(output,expected,set(expected),check=True)

    def test_build_and_every_page_registration(self):
        result=subprocess.run([sys.executable,str(ROOT/'scripts/build_research.py'),'--check'],cwd=ROOT,text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        report=json.loads(result.stdout)
        self.assertGreaterEqual(report['registered_pages'],12)
        self.assertGreaterEqual(report['nodes'],23)
        self.assertEqual(report['broken_links'],[])

    def test_original_routes_and_stage_facts_remain(self):
        pages=json.loads((ROOT/'research/pages.json').read_text())['pages']
        for path in ['index.html','controller/index.html','visuals/index.html','experiments/mechanics.html',
                     'experiments/drive-navigation.html','experiments/energy-compute.html',
                     'experiments/electrical-pcb.html','experiments/mission.html','experiments/index.html',
                     'experiments/hardware-sources.html','experiments/power-architecture.html','404.html']:
            self.assertIn(path,pages)
            text=(ROOT/path).read_text()
            self.assertIn('research-stage-facts',text,path)
            self.assertIn('history/graph.html',text,path)

    def test_nested_404_keeps_research_links_at_site_root(self):
        from build_research import panel
        from urllib.parse import urljoin
        registry=json.loads((ROOT/'research/registry.json').read_text())
        text=panel('404.html',['research-site-organization-v1'],registry)
        self.assertIn('href="/autonomous-crawler-docs/history/graph.html"',text)
        self.assertEqual(urljoin('https://pwdel.github.io/autonomous-crawler-docs/a/missing',
                                '/autonomous-crawler-docs/history/graph.html'),
                         'https://pwdel.github.io/autonomous-crawler-docs/history/graph.html')

    def test_future_local_artifacts_and_links_become_pinned_evidence(self):
        import sync_research
        with tempfile.TemporaryDirectory() as directory:
            lab=Path(directory)
            def git(*args):
                return subprocess.check_output(['git',*args],cwd=lab)
            git('init','-q')
            (lab/'research/notebooks').mkdir(parents=True)
            (lab/'results').mkdir()
            raw=b'input,value\nload,1\n'
            (lab/'results/new.csv').write_bytes(raw)
            (lab/'results/plot.png').write_bytes(b'synthetic image fixture')
            (lab/'research/notebooks/prior.md').write_text('# Prior\n## Question\n')
            notebook='research/notebooks/future.md'
            (lab/notebook).write_text('# Future\n[Trace](../../results/new.csv)\n![Plot](../../results/plot.png)\n[Prior](prior.md#question)\n')
            git('add','.')
            git('-c','user.name=Research Test','-c','user.email=research@example.invalid','commit','-qm','Synthetic source snapshot')
            sha=git('rev-parse','HEAD').decode().strip()
            node={'id':'future','notebook':notebook,'artifacts':[{'path':'results/new.csv','sha256':hashlib.sha256(raw).hexdigest(),'description':'Synthetic trace'}]}
            prepared,text=sync_research.prepare_lab_node(lab,sha,node,{notebook,'research/notebooks/prior.md'},'https://github.com/example/lab')
            self.assertEqual(prepared['artifacts'][0]['commit'],sha)
            self.assertIn('/blob/'+sha+'/results/new.csv',text.decode())
            self.assertIn('raw.githubusercontent.com/example/lab/'+sha+'/results/plot.png',text.decode())
            self.assertIn('(prior.md#question)',text.decode())
            self.assertNotIn('repository',node['artifacts'][0])

    def test_lab_owned_version_metadata_cannot_diverge_silently(self):
        import sync_research
        lab=Path(os.environ['CRAWLER_LAB_REPO']) if os.environ.get('CRAWLER_LAB_REPO') else ROOT/'_sources/autonomous-crawler-lab'
        if not lab.is_dir(): lab=ROOT.parent/'autonomous-crawler-lab'
        with tempfile.TemporaryDirectory() as directory:
            target=Path(directory)
            shutil.copytree(ROOT/'research',target/'research')
            path=target/'research/registry.json'
            registry=json.loads(path.read_text())
            node=next(n for n in registry['nodes'] if n['id']=='lab-mechanics-v1')
            node['software'][0]['version']='999.0'
            path.write_text(json.dumps(registry))
            with patch.object(sync_research,'ROOT',target):
                with self.assertRaisesRegex(ValueError,'metadata'):
                    sync_research.sync(lab,check=True)


if __name__=='__main__':
    unittest.main()
