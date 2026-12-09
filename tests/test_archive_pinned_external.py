"""Pinned remote helper requests never turn missing local imports into success."""
from pathlib import Path
import sys,unittest,hashlib,tempfile,subprocess
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from archive_showcase_v3 import dependencies,pinned_external_runtime,VERIFIED_EXTERNAL_MODULES,archive
BASE='https://raw.githubusercontent.com/owner/repo/'+'a'*40+'/results/run/'
def module(base=BASE):
 return "const base=new URL('"+base+"');const url=name=>new URL(name,base).href;async function get(name){return fetch(url(name))};get('mesh.json.gz');const downloads={'Stock':'stock.json'};"
def fixture_dependencies(text):
 # Fixture-only reviewed hash; production permits only the exact R2 module.
 with patch.dict(VERIFIED_EXTERNAL_MODULES,{'viewer/app.js':hashlib.sha256(text.encode()).hexdigest()},clear=True):
  return dependencies('viewer/app.js',text.encode(),set(),set())
class PinnedExternalArchive(unittest.TestCase):
 def test_pinned_helper_arguments_are_external(self):
  ref=pinned_external_runtime(module());self.assertEqual(ref['base'],BASE);self.assertEqual(ref['declared_helper_inputs'],['mesh.json.gz','stock.json']);self.assertEqual(fixture_dependencies(module()),[])
 def test_local_import_remains_missing(self):
  d=fixture_dependencies(module()+"import x from './missing.js';");self.assertIn('viewer/missing.js',d)
 def test_same_spelling_direct_fetch_remains_local(self):
  d=fixture_dependencies(module()+"fetch('mesh.json.gz');");self.assertIn('viewer/mesh.json.gz',d)
 def test_mutable_source_never_qualifies(self):
  self.assertIsNone(pinned_external_runtime(module(BASE.replace('a'*40,'main'))));self.assertIn('viewer/mesh.json.gz',fixture_dependencies(module(BASE.replace('a'*40,'main'))))
 def test_unproved_helper_never_qualifies(self):
  s=module().replace('fetch(url(name))','fetch(name)');self.assertIsNone(pinned_external_runtime(s));self.assertIn('viewer/mesh.json.gz',fixture_dependencies(s))
 def test_unreviewed_module_is_never_exempt(self):
  self.assertIn('viewer/mesh.json.gz',dependencies('viewer/app.js',module().encode(),set(),set()))
 def test_same_name_module_url_stays_local(self):
  self.assertIn('viewer/mesh.json.gz',fixture_dependencies(module()+"new URL('mesh.json.gz',import.meta.url);"))
 def test_commented_helper_is_not_proof(self):
  s='/*'+module()+'*/' + "async function get(name){return fetch(name)};get('mesh.json.gz');"
  self.assertIsNone(pinned_external_runtime(s));self.assertIn('viewer/mesh.json.gz',fixture_dependencies(s))
 def test_real_r2_source_matches_reviewed_hash(self):
  p=Path(__file__).resolve().parents[1]/'engineering/mechanical-r2/app.js';raw=p.read_bytes()
  self.assertEqual(hashlib.sha256(raw).hexdigest(),VERIFIED_EXTERNAL_MODULES['engineering/mechanical-r2/app.js'])
  self.assertIsNotNone(pinned_external_runtime(raw.decode()))
  orbit='engineering/assets/lab/web/solar/vendor/OrbitControls.js'
  self.assertEqual(dependencies('engineering/mechanical-r2/app.js',raw,{orbit},{orbit}),[orbit])
 def test_dynamic_suffix_binds_only_real_selected_files(self):
  selected={'results/run/a-steps.csv.gz','results/run/b-steps.csv.gz'}
  d=dependencies('viewer/app.js',b"const suffix=initial ? '.csv' : '-steps.csv.gz';",selected,selected)
  self.assertEqual(set(d),selected)
 def test_direct_suffix_request_stays_local(self):
  selected={'results/run/a-steps.csv.gz'}
  d=dependencies('viewer/app.js',b"fetch('-steps.csv.gz');",selected,selected)
  self.assertEqual(d,['viewer/-steps.csv.gz'])
 def test_inline_slash_string_operations_are_not_urls(self):
  s=b"<script>const id=family+'/'+name;const parts=id.split('/');</script>"
  self.assertEqual(dependencies('viewer/index.html',s,set(),set()),[])
 def test_root_image_url_remains_fatal(self):
  with self.assertRaises(ValueError):dependencies('viewer/index.html',b'<img src="/">',set(),set())
 def test_dynamic_dotted_suffix_uses_concrete_selected_files(self):
  selected={'results/cases/one.json.gz'}
  self.assertEqual(dependencies('viewer/app.js',b"const ending=compressed ? '.json.gz' : '.json';",selected,selected),list(selected))
 def test_navigation_is_separate_from_runtime(self):
  nav=[];raw=b'<a href="../systems/index.html">Systems</a><iframe src="scene.html"></iframe><link rel="stylesheet" href="style.css">'
  self.assertEqual(dependencies('viewer/index.html',raw,set(),set(),nav),['viewer/scene.html','viewer/style.css'])
  self.assertEqual(nav,[('viewer/index.html','../systems/index.html')])
 def test_navigation_bridge_preserves_viewer_bytes(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);files={'index.html':'<main><a href="./">Project</a><iframe src="viewer/index.html"></iframe></main>','viewer/index.html':'<main><a href="../systems/index.html">Systems</a></main>','systems/index.html':'<main>Canonical system reference</main>'}
   for name,content in files.items():p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(content)
   def git(*args):return subprocess.check_output(['git',*args],cwd=root,text=True).strip()
   git('init','-q');git('add','.');git('-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Synthetic runtime closure')
   archive(root,git('rev-parse','HEAD'),'fixture',False)
   frozen=root/'showcase/archive/fixture';self.assertEqual((frozen/'viewer/index.html').read_bytes(),(root/'viewer/index.html').read_bytes())
   self.assertIn('Continue to the current project reference',(frozen/'systems/index.html').read_text())
   self.assertIn('location.search+location.hash',(frozen/'systems/index.html').read_text())
if __name__=='__main__':unittest.main()
