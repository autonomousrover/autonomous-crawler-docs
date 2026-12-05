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

    def test_manifest_lookup_basename_resolves_to_frozen_gzip_runtime_assets(self):
        import gzip
        from archive_showcase import archive
        put(self.root,'future/run-0/view.js',"const original='assembly-meshes.json';const resolved=path.replace(original,file);fetch('data.json');")
        original=b'{"objects":[{"native":true}]}'
        encoded=gzip.compress(original,mtime=0)
        put(self.root,'future/run-0/results/native/case/assembly-meshes.json.gz',encoded)
        git(self.root,'add','.');git(self.root,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Manifest-backed gzip native mesh')
        archive(self.root,git(self.root,'rev-parse','HEAD'),'manifest-runtime',interactive=True)
        self.assertEqual((self.root/'showcase/archive/manifest-runtime/future/run-0/results/native/case/assembly-meshes.json.gz').read_bytes(),encoded)

    def test_result_root_dynamic_trace_directory_uses_frozen_runtime_closure(self):
        from archive_showcase import archive
        put(self.root,'future/run-0/view.js',"const base=new URL('results/study/',import.meta.url);const url=new URL('traces/'+caseName+'.json.gz',base);")
        put(self.root,'future/run-0/results/study/traces/case.json.gz',b'Frozen compressed trace')
        git(self.root,'add','.');git(self.root,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Trace directory relative to result root')
        archive(self.root,git(self.root,'rev-parse','HEAD'),'result-traces',interactive=True)
        self.assertEqual((self.root/'showcase/archive/result-traces/future/run-0/results/study/traces/case.json.gz').read_bytes(),b'Frozen compressed trace')

    def test_literal_filename_with_explicit_result_url_base_uses_runtime_closure(self):
        from archive_showcase import archive
        put(self.root,'future/run-0/view.js',"const base=new URL('results/study/',import.meta.url);fetch(new URL('summary.json',base));")
        put(self.root,'future/run-0/results/study/summary.json','{"retained":true}')
        git(self.root,'add','.');git(self.root,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Explicit result URL base')
        archive(self.root,git(self.root,'rev-parse','HEAD'),'result-summary',interactive=True)
        self.assertTrue((self.root/'showcase/archive/result-summary/future/run-0/results/study/summary.json').is_file())

    def test_nested_data_argument_resolves_only_inside_frozen_runtime_closure(self):
        from archive_showcase import archive
        put(self.root,'future/run-0/view.js',"const base=new URL('../../results/study/',import.meta.url);async function data(path){return fetch(new URL(path,base));}data('terrain/profile.json');")
        put(self.root,'results/study/terrain/profile.json','{"retained":true}')
        git(self.root,'add','.');git(self.root,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Nested helper result path')
        archive(self.root,git(self.root,'rev-parse','HEAD'),'nested-result',interactive=True)
        self.assertEqual((self.root/'showcase/archive/nested-result/results/study/terrain/profile.json').read_text(),'{"retained":true}')

    def test_nested_lookup_cannot_replace_a_missing_static_import(self):
        from archive_showcase import archive
        put(self.root,'future/run-0/view.js',"import './terrain/profile.json';")
        put(self.root,'future/run-0/results/study/terrain/profile.json','{"retained":true}')
        git(self.root,'add','.');git(self.root,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Missing strict nested import')
        with self.assertRaisesRegex(ValueError,'missing|Missing'):
            archive(self.root,git(self.root,'rev-parse','HEAD'),'invalid-nested-import',interactive=True)
        self.assertFalse((self.root/'showcase/archive/invalid-nested-import').exists())

    def test_missing_direct_fetch_cannot_alias_nested_helper_data(self):
        from archive_showcase import archive
        put(self.root,'future/run-0/view.js',"fetch('terrain/profile.json');")
        put(self.root,'future/run-0/results/study/terrain/profile.json','{"retained":true}')
        git(self.root,'add','.')
        git(self.root,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid',
            'commit','-qm','Missing strict direct fetch with similar helper data')
        with self.assertRaisesRegex(ValueError,'missing|Missing'):
            archive(self.root,git(self.root,'rev-parse','HEAD'),'invalid-direct-fetch',interactive=True)
        self.assertFalse((self.root/'showcase/archive/invalid-direct-fetch').exists())

    def test_missing_html_href_cannot_alias_nested_helper_data(self):
        from archive_showcase import archive
        put(self.root,'future/run-0/view.html','<a href="terrain/profile.json">Missing direct data link</a>')
        put(self.root,'future/run-0/results/study/terrain/profile.json','{"retained":true}')
        git(self.root,'add','.')
        git(self.root,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid',
            'commit','-qm','Missing strict href with similar helper data')
        with self.assertRaisesRegex(ValueError,'missing|Missing'):
            archive(self.root,git(self.root,'rev-parse','HEAD'),'invalid-href',interactive=True)
        self.assertFalse((self.root/'showcase/archive/invalid-href').exists())

    def test_missing_literal_import_cannot_alias_a_gzip_lookup_match(self):
        from archive_showcase import archive
        put(self.root,'future/run-0/view.js',"import './assembly-meshes.json';")
        put(self.root,'future/run-0/results/native/assembly-meshes.json.gz',b'Frozen compressed lookup data')
        git(self.root,'add','.');git(self.root,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Missing strict import with similar data')
        with self.assertRaisesRegex(ValueError,'missing|Missing'):
            archive(self.root,git(self.root,'rev-parse','HEAD'),'missing-import',interactive=True)
        self.assertFalse((self.root/'showcase/archive/missing-import').exists())

    def test_prior_archives_remain_canonical_without_recursive_copy(self):
        from archive_showcase import archive,BASE
        old=put(self.root,'showcase/archive/older/index.html','<h1>Immutable older edition</h1>')
        picture=put(self.root,'showcase/archive/older/preview.png',b'Original older preview')
        source='<a href="../showcase/archive/older/index.html">Earlier edition</a><img src="../showcase/archive/older/preview.png">'
        put(self.root,'history/graph.html',source)
        git(self.root,'add','.');git(self.root,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Earlier edition navigation')
        result=archive(self.root,git(self.root,'rev-parse','HEAD'),'new-edition',interactive=True)
        manifest=json.loads((self.root/'showcase/archive/new-edition/archive-manifest.json').read_text())
        self.assertFalse(any(item['source_path'].startswith('showcase/archive/') for item in manifest['files']))
        replay=(self.root/'showcase/archive/new-edition/history/graph.html').read_text()
        self.assertIn(BASE+'showcase/archive/older/index.html',replay)
        self.assertIn(BASE+'showcase/archive/older/preview.png',replay)
        self.assertEqual((self.root/'showcase/archive/new-edition/source-bytes/history/graph.html.txt').read_text(),source)
        for artifact in [old,picture]:self.assertEqual(hashlib.sha256((self.root/artifact['path']).read_bytes()).hexdigest(),artifact['sha256'])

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

    def test_inline_script_separator_does_not_become_a_runtime_url(self):
        from archive_showcase import archive
        put(self.root,'future/run-0/view.html',"<script>const parts=location.hash.split('/')</script><script src='view.js'></script>")
        git(self.root,'add','.');git(self.root,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Inline slash separator')
        archive(self.root,git(self.root,'rev-parse','HEAD'),'inline-separator',interactive=True)
        self.assertTrue((self.root/'showcase/archive/inline-separator/future/run-0/view.html').is_file())

    def test_inline_split_does_not_hide_real_root_fetch(self):
        from archive_showcase import dependencies
        with self.assertRaisesRegex(ValueError,'Root-relative'):
            dependencies('view.html',b"<script>x.split('/');fetch('/')</script>")

    def test_vendor_path_separator_is_not_a_runtime_url(self):
        from archive_showcase import dependencies
        self.assertEqual(dependencies('vendor.js',b"const i=url.lastIndexOf( '/' );"),[])
        with self.assertRaisesRegex(ValueError,'Root-relative'):
            dependencies('vendor.js',b"url.lastIndexOf('/');fetch('/');")

    def test_root_homepage_href_still_fails_closed(self):
        from archive_showcase import archive
        put(self.root,'future/run-0/view.html','<a href="/">Home</a>')
        git(self.root,'add','.');git(self.root,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Actual root href')
        with self.assertRaisesRegex(ValueError,'Root-relative'):
            archive(self.root,git(self.root,'rev-parse','HEAD'),'root-homepage',interactive=True)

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
