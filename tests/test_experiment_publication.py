"""Source-backed outgoing preservation, independent of working-tree viewer edits."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
PLUGIN=Path(os.environ.get('SHOWCASE_PLUGIN_SCRIPT',ROOT/'tools/engineering-story/scripts/showcase.py'))


def put(root,path,data):
    target=root/path;target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(data if isinstance(data,bytes) else data.encode())
    return {'path':path,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}


def git(root,*args):return subprocess.check_output(['git',*args],cwd=root,text=True).strip()


class ExperimentPublicationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        self.source={'repository':'https://github.com/example/docs','commit':'a'*40,'path':'index.html'}
        cards=[];nodes=[]
        for i in range(3):
            ident=f'run-{i}';preview=put(self.root,f'results/{ident}.svg','<svg/>')
            put(self.root,f'future/{ident}/view.html','<script type="module" src="view.js"></script><a href="../../history/graph.html">History</a>')
            put(self.root,f'future/{ident}/view.js','import "../../shared/render.js"; fetch("data.json")')
            put(self.root,f'future/{ident}/data.json','{"value":1}')
            put(self.root,f'history/stages/{ident}.html','<h1>Notebook</h1>')
            cards.append({'node_id':ident,'title':ident,'caption':'Recorded simulation','why_featured':'Explains behavior',
                          'preview':preview,'experiment_page':f'history/stages/{ident}.html',
                          'interactive':{'path':f'future/{ident}/view.html','source':self.source}})
            nodes.append({'id':ident,'status':'completed','evidence_kind':'simulation',
                          'software':[{'name':'Tool','version':'1','evidence':'run manifest'}],
                          'sources':[self.source],'artifacts':[preview]})
        put(self.root,'index.html','<h1>Confirmed homepage</h1><img src="results/run-0.svg"><a href="history/graph.html">History</a>')
        put(self.root,'shared/render.js','export const version="1";')
        put(self.root,'history/graph.html','<h1>Graph</h1>')
        put(self.root,'research/showcase-selection.json',json.dumps({'id':'outgoing','cards':cards}))
        put(self.root,'research/registry.json',json.dumps({'nodes':nodes,'edges':[]}))
        put(self.root,'research/software.json',json.dumps({'schema_version':1,'tools':[{'id':'tool','name':'Tool','matches':['Tool'],
            'repository_url':'https://github.com/example/tool','documentation_url':'https://example.org/tool',
            'license_evidence':'https://example.org/license'}]}))
        put(self.root,'research/showcase.json',json.dumps({'schema_version':1,'output':'.showcase-build','research_graph':'history/graph.html','editions':[]}))
        git(self.root,'init','-q');git(self.root,'add','.')
        git(self.root,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Confirmed synthetic deployed source')
        self.commit=git(self.root,'rev-parse','HEAD')
        self.cards=cards
        self.proposal={'cards':copy.deepcopy(cards),'publication_experiments':[{'node_id':'run-0','major':True,'interactive':cards[0]['interactive']}],
                       'reviews':[{'node_id':'run-0','decision':'feature','rationale':'Reviewed engineering scope'}], 'software_reconciled':True}
        self.proposal['cards'][0]['caption']='New proposed claim'

    def test_generic_viewer_dependencies_and_exact_git_html_are_preserved(self):
        from archive_showcase import archive
        original=(self.root/'future/run-0/view.html').read_bytes()
        (self.root/'future/run-0/view.html').write_text('Unpublished working viewer')
        output=archive(self.root,self.commit,'checkpoint',interactive=True)
        paths={a['path'] for a in output['assets']}
        base='showcase/archive/checkpoint/'
        self.assertIn(base+'shared/render.js',paths)
        self.assertEqual((self.root/base/'future/run-0/view.js').read_text(),'import "../../shared/render.js"; fetch("data.json")')
        raw=self.root/base/'source-bytes/future/run-0/view.html.txt'
        self.assertEqual(raw.read_bytes(),original)
        manifest=json.loads((self.root/base/'archive-manifest.json').read_text())
        self.assertEqual(manifest['commit'],self.commit)
        self.assertEqual(manifest['repository'],'https://github.com/pwdel/autonomous-crawler-docs')

    def test_missing_dependency_fails_without_partial_archive(self):
        from archive_showcase import archive
        put(self.root,'shared/render.js','import "./missing.js";')
        git(self.root,'add','.');git(self.root,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Missing dependency')
        with self.assertRaisesRegex(ValueError,'missing|Missing'):
            archive(self.root,git(self.root,'rev-parse','HEAD'),'invalid',interactive=True)
        self.assertFalse((self.root/'showcase/archive/invalid').exists())

    def test_browser_module_base_paths_and_documentation_comments(self):
        from archive_showcase import archive
        put(self.root,'future/run-0/assets/view.js',"/* Example: import 'missing/example.js'; */ const prefix='data/'; fetch(prefix+'trace.json');")
        put(self.root,'future/run-0/data/trace.json','{"value":2}')
        put(self.root,'future/run-0/view.html','<script src="assets/view.js"></script>')
        git(self.root,'add','.');git(self.root,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Document-relative browser data')
        result=archive(self.root,git(self.root,'rev-parse','HEAD'),'context',interactive=True)
        self.assertIn('showcase/archive/context/future/run-0/data/trace.json',{item['path'] for item in result['assets']})

    def test_inline_css_assets_are_part_of_the_archive(self):
        from archive_showcase import archive
        put(self.root,'future/run-0/view.html','<style>body{background:url(../../shared/background.png)}</style><div style="background:url(../../shared/inline.png)"></div>')
        put(self.root,'shared/background.png',b'background');put(self.root,'shared/inline.png',b'inline')
        git(self.root,'add','.');git(self.root,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Inline style assets')
        result=archive(self.root,git(self.root,'rev-parse','HEAD'),'inline',interactive=True)
        paths={item['path'] for item in result['assets']}
        self.assertIn('showcase/archive/inline/shared/background.png',paths)
        self.assertIn('showcase/archive/inline/shared/inline.png',paths)

    def test_root_relative_runtime_urls_fail_closed_before_archiving(self):
        from archive_showcase import archive
        put(self.root,'future/run-0/view.html','<script src=" /shared/render.js"></script>')
        git(self.root,'add','.');git(self.root,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Root-relative runtime dependency')
        with self.assertRaisesRegex(ValueError,'root-relative|Root-relative'):
            archive(self.root,git(self.root,'rev-parse','HEAD'),'root-url',interactive=True)
        self.assertFalse((self.root/'showcase/archive/root-url').exists())

    def test_failed_checkpoint_append_rolls_back_owned_archive_for_retry(self):
        with patch('prepare_experiment_publication.append_checkpoint',side_effect=ValueError('Fixture append failure')):
            with self.assertRaisesRegex(ValueError,'Fixture append failure'):self.prepare(preserve=True)
        self.assertFalse((self.root/'showcase/archive/pre-solar-checkpoint').exists())
        self.assertTrue(self.prepare(preserve=True)['ready'])

    def prepare(self,**kwargs):
        import prepare_experiment_publication as pub
        return pub.prepare(self.root,self.proposal,PLUGIN,self.commit,
                           'https://example.org/confirmed-deployment','2026-12-02T10:00:00Z',
                           'pre-solar-checkpoint',recorded_at='2026-12-02T11:00:00Z',**kwargs)

    def test_read_only_plan_then_automatic_prior_confirmed_checkpoint(self):
        self.assertFalse(self.prepare()['ready'])
        self.assertFalse((self.root/'showcase/archive/pre-solar-checkpoint').exists())
        result=self.prepare(preserve=True)
        self.assertTrue(result['ready'])
        self.assertFalse(result['published'])
        self.assertEqual(result['state'],'prepared')
        edition=json.loads((self.root/'research/showcases/pre-solar-checkpoint.json').read_text())
        self.assertEqual(edition['source']['commit'],self.commit)
        self.assertEqual(edition['published_at'],'2026-12-02T10:00:00Z')
        self.assertEqual(edition['cards'][0]['caption'],'Recorded simulation')
        before=(self.root/'research/showcases/pre-solar-checkpoint.json').read_bytes()
        self.assertTrue(self.prepare(preserve=True)['ready'])
        self.assertEqual(before,(self.root/'research/showcases/pre-solar-checkpoint.json').read_bytes())

    def test_unfinished_review_blocks_archive_creation_even_with_preserve(self):
        self.proposal['reviews']=[]
        result=self.prepare(preserve=True)
        self.assertFalse(result['ready'])
        self.assertIn('showcase-review:run-0',result['blockers'])
        self.assertFalse((self.root/'showcase/archive/pre-solar-checkpoint').exists())

    def test_missing_deployment_proof_and_unpinned_commit_cannot_write(self):
        import prepare_experiment_publication as pub
        for commit,evidence in [('HEAD','proof'),(self.commit,'')]:
            with self.subTest(commit=commit),self.assertRaises(ValueError):
                pub.prepare(self.root,self.proposal,PLUGIN,commit,evidence,'2026-12-02T10:00:00Z','bad',preserve=True)
        self.assertFalse((self.root/'showcase/archive/bad').exists())

    def test_newer_registry_does_not_reinterpret_deployed_experiment(self):
        registry=json.loads((self.root/'research/registry.json').read_text())
        registry['nodes'][0]['software'][0]['version']='2'
        put(self.root,'research/registry.json',json.dumps(registry))
        self.prepare(preserve=True)
        edition=json.loads((self.root/'research/showcases/pre-solar-checkpoint.json').read_text())
        self.assertEqual(edition['cards'][0]['experiment_snapshot']['software'][0]['version'],'1')

    def test_viewer_index_does_not_hide_dynamically_selected_sibling_data(self):
        put(self.root,'future/run-0/index.html','<h1>Directory landing</h1>')
        put(self.root,'future/run-0/data/trace.json','{"retained":true}')
        put(self.root,'future/run-0/view.js','const id="trace"; fetch(`data/${id}.json`);')
        git(self.root,'add','.');git(self.root,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Computed runtime path')
        commit=git(self.root,'rev-parse','HEAD')
        from scripts.archive_showcase import archive
        archived=archive(self.root,commit,'directory-data',interactive=True)
        self.assertTrue((self.root/'showcase/archive/directory-data/future/run-0/data/trace.json').is_file())
