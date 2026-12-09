"""Deployment transport preserves source evidence and exact asset bytes."""
from pathlib import Path
import hashlib
import importlib.util
import json
import subprocess
import tempfile
import unittest

SCRIPT=Path(__file__).resolve().parents[1]/'scripts/package_pages.py'
RUNTIME=SCRIPT.with_name('pages_transport_runtime.js')

class PagesPackageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()/'repo';self.root.mkdir();self.out=Path(self.tmp.name).resolve()/'bundle'
        self.git('init','-q');self.git('config','user.email','test@example.invalid');self.git('config','user.name','Test')
        self.asset=b'\x00\xff exact payload\r\n'*9000
        self.write('assets/data.json',self.asset);self.write('showcase/archive/edition/assets/copy.json',self.asset)
        self.write('index.html',b'<html><head><title>Example</title><script type="module" src="main.js"></script></head><body><img src="assets/data.json?v=3"><a href="assets/data.json#raw">raw</a><iframe src="showcase/archive/edition/page.html"></iframe></body></html>')
        self.write('showcase/archive/edition/page.html',b'<html><head></head><body><img src="assets/copy.json"><script type="module" src="main.js"></script></body></html>')
        self.write('assets/style.css',b'body{background:url("data.json?v=3")}')
        self.write('main.js',b'fetch("assets/data.json?v=3")');self.write('showcase/archive/edition/main.js',b'fetch("assets/copy.json")')
        self.write('small.txt',b'small');self.write('.nojekyll',b'');self.write('scripts/secret.txt',b'not deployable')
        self.write('scripts/pages_transport_runtime.js',RUNTIME.read_bytes()if RUNTIME.exists()else b'/* runtime not implemented */')
        self.git('add','.');self.git('commit','-qm','source fixture')
        self.source=self.git('rev-parse','HEAD').strip()
    def git(self,*args):return subprocess.check_output(['git','-C',str(self.root),*args],text=True)
    def write(self,path,data):
        p=self.root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    def build(self,**kw):
        self.assertTrue(SCRIPT.exists(),'package_pages implementation is missing')
        spec=importlib.util.spec_from_file_location('package_pages',SCRIPT);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        return module.build(self.root,self.out,source=self.source,**kw)
    def test_small_repeated_summaries_and_native_downloads_pool_without_byte_changes(self):
        payload=b'exact native or summary bytes\r\n'*180
        names=['summary.json','model.stp','schematics.zip','fixture.fzz']
        for name in names:
            self.write('downloads/'+name,payload)
            self.write('showcase/archive/edition/'+name,payload)
            self.write('showcase/archive/other/'+name,payload)
        self.write('downloads.html',('<head></head>'+''.join('<a href="showcase/archive/edition/'+n+'">Open</a>'for n in names)).encode())
        self.git('add','.');self.git('commit','-qm','Small native downloads')
        self.source=self.git('rev-parse','HEAD').strip()
        result=self.build()
        for name in names:
            self.assertNotIn('downloads/'+name,result['aliases'])
            self.assertEqual((self.out/'downloads'/name).read_bytes(),payload)
            a=result['aliases']['showcase/archive/edition/'+name]
            self.assertEqual(a,result['aliases']['showcase/archive/other/'+name])
            self.assertEqual((self.out/a).read_bytes(),payload)
            self.assertEqual((self.root/'downloads'/name).read_bytes(),payload)
            if not name.endswith('.json'):
                self.assertIn('download="'+name+'"',(self.out/'downloads.html').read_text())

    def test_archive_source_pooling_preserves_canonical_files_and_bytes(self):
        payload=b'exact source/evidence bytes\r\n'*400
        extensions=['md','log','py','geojson','gpx','qgz']
        for ext in extensions:
            self.write('data/source.'+ext,payload)
            self.write('showcase/archive/edition/source.'+ext,payload)
            self.write('showcase/archive/other/source.'+ext,payload)
        self.git('add','.');self.git('commit','-qm','Archive plain sources');self.source=self.git('rev-parse','HEAD').strip()
        result=self.build()
        for ext in extensions:
            self.assertNotIn('data/source.'+ext,result['aliases'])
            self.assertEqual((self.out/('data/source.'+ext)).read_bytes(),payload)
            target=result['aliases']['showcase/archive/edition/source.'+ext]
            self.assertEqual(target,result['aliases']['showcase/archive/other/source.'+ext])
            self.assertEqual((self.out/target).read_bytes(),payload)

    def test_compact_wire_map_roundtrips_all_paths_and_targets(self):
        spec=importlib.util.spec_from_file_location('package_wire',SCRIPT);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        aliases={'root.json':'assets/preserved/a.json','showcase/archive/one/a b.json':'assets/preserved/a.json','showcase/archive/one/other.json':'assets/preserved/b.json','showcase/archive/two/Unicode-µ.json':'assets/preserved/a.json'}
        wire=module.compact_alias_config(aliases)
        decoded={prefix+name:wire['targets'][index] for prefix,items in wire['groups'] for name,index in items}
        self.assertEqual(decoded,aliases)
        self.assertEqual(len(wire['targets']),2)
        self.assertEqual(wire,module.compact_alias_config(dict(reversed(list(aliases.items())))))

    def test_medium_native_traces_pool_across_showcase_editions(self):
        payload=b'native trace bytes\r\n'*2000
        self.write('results/native.csv.gz',payload)
        self.write('showcase/archive/edition/native.csv.gz',payload)
        self.git('add','.');self.git('commit','-qm','medium exact evidence')
        self.source=self.git('rev-parse','HEAD').strip()
        result=self.build();aliases=result['aliases']
        self.assertIn('results/native.csv.gz',aliases)
        self.assertEqual(aliases['results/native.csv.gz'],aliases['showcase/archive/edition/native.csv.gz'])
        self.assertEqual((self.out/aliases['results/native.csv.gz']).read_bytes(),payload)

    def test_duplicate_static_svg_preserves_internal_references_and_transport(self):
        path = 'assets/plot.svg'
        archive = 'showcase/archive/edition/plot.svg'
        second = 'showcase/archive/other/plot.svg'
        payload = (b'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">'
                   b'<defs><path id="point" d="M0 0"/><clipPath id="clip"><rect width="20" height="20"/></clipPath></defs>'
                   b'<style>.sample{clip-path:url("#clip")}</style><use class="sample" xlink:href="#point"/>'
                   + b' '*17000 + b'</svg>')
        for name in (path,archive,second):
            self.write(name,payload)
        unique='showcase/archive/edition/unique.svg'
        self.write(unique,payload+b'\n')
        page = 'showcase/archive/edition/plot.html'
        self.write(page,b'<head></head><img src="plot.svg?v=2#point"><a href="plot.svg" download>Plot</a>')
        self.write('assets/plot.css',b'body{background:url(plot.svg#point)}')
        archive_style = 'showcase/archive/edition/plot.css'
        self.write(archive_style,b'body{background:url(plot.svg#point)}')
        self.write('reference.json',json.dumps({'drawing':path}).encode())
        self.git('add','.');self.git('commit','-qm','portable plot')
        self.source=self.git('rev-parse','HEAD').strip()
        result=self.build()
        self.assertFalse(path in result['aliases'], 'canonical SVG must remain directly addressable')
        direct=json.loads((self.out/'reference.json').read_bytes())['drawing']
        self.assertEqual((self.out/direct).read_bytes(),payload)
        pool=result['aliases'][archive]
        self.assertEqual(pool,result['aliases'][second])
        self.assertTrue(pool.endswith('.svg'))
        self.assertEqual((self.out/pool).read_bytes(),payload)
        for name in (archive,second):
            self.assertEqual((self.root/name).read_bytes(),payload)
            row=next(r for r in result['assets'] if r['path']==name)
            self.assertEqual(row['original_sha256'],hashlib.sha256(payload).hexdigest())
            self.assertEqual(row['original_sha256'],row['pool_sha256'])
        self.assertIn('../../../'+pool+'?v=2#point',(self.out/page).read_text())
        self.assertIn('download="plot.svg"',(self.out/page).read_text())
        self.assertIn('../../../'+pool+'#point',(self.out/archive_style).read_text())
        self.assertIn('url(plot.svg#point)',(self.out/'assets/plot.css').read_text())
        self.assertNotIn(unique,result['aliases'])

    def test_location_dependent_or_active_duplicate_svgs_stay_in_place(self):
        prefix=b'<svg xmlns="http://www.w3.org/2000/svg">'
        suffix=b' '*17000+b'</svg>'
        drawings=[prefix+data+suffix for data in (
            b'<image href="../media.png"/>',b'<use href="glyphs.svg#x"/>',
            b'<style>.a{fill:url(colors.svg#g)}</style>',b'<style>@import "colors.css";</style>',
            b'<g xml:base="other/"/>',b'<g onload="draw()"/>',b'<script/>',
            b'<foreignObject/>',b'<animate/>',b'<broken>',b'<style>.s{background:image-set("icon.svg")}</style>')]
        drawings.append(b'<?xml-stylesheet href="plot.css"?>'+prefix+suffix)
        drawings.append(b'<!DOCTYPE svg SYSTEM "plot.dtd">'+prefix+suffix)
        paths={}
        for i,raw in enumerate(drawings):
            for folder in ('assets','showcase/archive/edition','showcase/archive/other'):
                name=f'{folder}/plot{i}.svg';self.write(name,raw);paths[name]=raw
        self.git('add','.');self.git('commit','-qm','location-dependent drawings')
        self.source=self.git('rev-parse','HEAD').strip()
        result=self.build()
        for name,raw in paths.items():
            self.assertNotIn(name,result['aliases'])
            self.assertEqual((self.out/name).read_bytes(),raw)

    def test_pinned_binary_identity_dedupe_and_source_archive_preservation(self):
        original=(self.root/'showcase/archive/edition/page.html').read_bytes()
        self.write('assets/data.json',b'working edit');self.write('untracked-original.jpg',b'private original')
        result=self.build();m=json.loads((self.out/'assets/pages-transport-manifest.json').read_text());aliases=m['aliases']
        self.assertEqual(m['source_commit'],self.source)
        self.assertEqual(aliases['assets/data.json'],aliases['showcase/archive/edition/assets/copy.json'])
        self.assertEqual((self.out/aliases['assets/data.json']).read_bytes(),self.asset)
        self.assertFalse((self.out/'assets/data.json').exists());self.assertFalse((self.out/'untracked-original.jpg').exists());self.assertFalse((self.out/'scripts/secret.txt').exists())
        self.assertEqual((self.root/'showcase/archive/edition/page.html').read_bytes(),original)
        self.assertEqual((self.out/'main.js').read_bytes(),b'fetch("assets/data.json?v=3")')
        self.assertTrue((self.out/'.nojekyll').exists());self.assertGreater(m['counts']['source_bytes'],m['counts']['bundle_bytes'])
    def test_html_css_urls_bootstrap_order_and_archive_relative_paths(self):
        self.build();m=json.loads((self.out/'assets/pages-transport-manifest.json').read_text());pool=m['aliases']['assets/data.json']
        html=(self.out/'index.html').read_text();archive=(self.out/'showcase/archive/edition/page.html').read_text()
        self.assertIn(f'src="{pool}?v=3"',html);self.assertIn(f'href="{pool}#raw"',html)
        self.assertLess(html.index(m['transport_policy']['runtime_path']),html.index('type="module"'))
        self.assertIn('src="../../../'+pool+'"',archive)
        self.assertIn('url("'+pool.removeprefix('assets/')+'?v=3")',(self.out/'assets/style.css').read_text())
        self.assertIn('showcase/archive/edition/page.html',html)
        transformed={r['path']:r for r in m['transformed']};self.assertIn('index.html',transformed);self.assertIn('assets/style.css',transformed)
        self.assertEqual(transformed['index.html']['public_sha256'],hashlib.sha256((self.out/'index.html').read_bytes()).hexdigest())
    def test_bootstrap_url_changes_between_deployments_to_avoid_stale_alias_maps(self):
        first = self.build()
        before = first['transport_policy'].get('runtime_path')
        self.assertEqual(before, 'assets/pages-transport-' + self.source + '.js')
        self.assertIn('src="' + before + '"', (self.out / 'index.html').read_text())
        self.write('showcase/archive/new/data.json', self.asset)
        self.git('add', '.'); self.git('commit', '-qm', 'new archive aliases')
        self.source = self.git('rev-parse', 'HEAD').strip()
        second = self.build(); after = second['transport_policy']['runtime_path']
        self.assertNotEqual(before, after)
        self.assertIn('src="' + after + '"', (self.out / 'index.html').read_text())
        self.assertIn('showcase/archive/new/data.json', second['aliases'])
        compatibility=(self.out/'assets/pages-transport.js').read_text()
        self.assertIn(Path(after).name,compatibility)
        self.assertNotIn(Path(before).name,compatibility)
        self.assertLess(len(compatibility),1024)

    def test_inline_css_and_inline_script_are_handled_in_their_own_contexts(self):
        original=b"<html><head><style>.x{background:url(assets/data.json)}</style><script>const template='<img src=\"assets/data.json\">';</script></head><body style=\"background:url('assets/data.json')\"></body></html>"
        self.write('inline.html',original);self.git('add','.');self.git('commit','-qm','inline fixture');self.source=self.git('rev-parse','HEAD').strip()
        self.build();m=json.loads((self.out/'assets/pages-transport-manifest.json').read_text());public=(self.out/'inline.html').read_text();pool=m['aliases']['assets/data.json']
        self.assertIn('background:url('+pool+')',public);self.assertIn("background:url('"+pool+"')",public)
        self.assertIn("const template='<img src=\"assets/data.json\">';",public)

    def test_downloads_keep_original_basename_without_forcing_json_downloads(self):
        self.write('data/terrain.tif',self.asset)
        self.write('download.html',b'<html><head></head><a href="data/terrain.tif?x=1">DEM</a><a href="assets/data.json">inspect</a><a href="assets/data.json" download>download</a></html>')
        self.git('add','.');self.git('commit','-qm','download fixture');self.source=self.git('rev-parse','HEAD').strip()
        self.build();text=(self.out/'download.html').read_text()
        self.assertIn('download="terrain.tif"',text);self.assertIn('download="data.json"',text)
        self.assertIn('>inspect</a>',text);self.assertEqual(text.count('download='),2)

    def test_output_refuses_unowned_cleanup_symlinks_and_traversal(self):
        self.out.mkdir();(self.out/'keep').write_text('keep')
        with self.assertRaises(ValueError):self.build()
        self.assertEqual((self.out/'keep').read_text(),'keep')
        self.out=Path(self.tmp.name)/'link';self.out.symlink_to(self.root,target_is_directory=True)
        with self.assertRaises(ValueError):self.build()
        self.out=Path(self.tmp.name)/'child'/'..'/'escape'
        with self.assertRaises(ValueError):self.build()
    def test_owned_rebuild_is_safe_and_size_budget_enforced(self):
        self.build();(self.out/'stale.txt').write_text('stale');self.build()
        self.assertFalse((self.out/'stale.txt').exists())
        with self.assertRaisesRegex(ValueError,'budget|limit|large'):self.build(max_bytes=100)
    def test_runtime_aliases_fetch_request_xhr_images_and_only_known_local_gets(self):
        self.assertTrue(RUNTIME.exists(),'runtime implementation is missing')
        test=Path(__file__).with_name('pages_transport_runtime.test.js')
        self.assertTrue(test.exists(),'runtime semantic test is missing')
        result=subprocess.run(['node',str(test),str(RUNTIME)],text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

if __name__=='__main__':unittest.main()
