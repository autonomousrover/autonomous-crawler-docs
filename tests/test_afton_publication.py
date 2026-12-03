"""Publication safety and provenance checks against real temporary Git objects."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from scripts import build_afton_mission as afton


class AftonPublicationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.lab, self.root = self.base / 'lab', self.base / 'docs'
        self.lab.mkdir()
        subprocess.run(['git', 'init', '-q', str(self.lab)], check=True)
        self.mesh = b'exact-native-mesh-gzip-bytes\x00\xff'
        self.raw_html = b'<!doctype html>\r\n<link href="photos.css" rel="stylesheet">\r\n<a href="../../results/afton/summary.json">raw</a>\r\n'
        for page in afton.PAGES:
            self.put('web/afton/' + page, self.raw_html)
        self.put('web/afton/photos.css', b'body{color:green}\r\n')
        self.put('web/afton/vendor/three.module.js', b'export const version="fixture";\n')
        self.put('results/afton/summary.json', b'{"record":"frozen"}\n')
        self.put('results/afton/images/replay/photo.jpg', b'RESIZED-JPEG')
        self.put('results/afton/original-image-manifest.json', b'{"original_sha256":"metadata is retained"}')
        self.put(afton.MESH, self.mesh)
        self.put('results/afton/mission.json', json.dumps({'rover': {
            'mesh_path': '../../' + afton.MESH,
            'mesh_sha256': hashlib.sha256(self.mesh).hexdigest()}}).encode())
        self.sha = self.commit()

    def put(self, name, value):
        p = self.lab / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(value)

    def commit(self):
        subprocess.run(['git', '-C', str(self.lab), 'add', '.'], check=True)
        subprocess.run(['git', '-C', str(self.lab), '-c', 'user.name=Fixture',
                        '-c', 'user.email=fixture@example.invalid', 'commit', '-qm', 'Fixture'], check=True)
        return subprocess.check_output(['git', '-C', str(self.lab), 'rev-parse', 'HEAD'], text=True).strip()

    def test_explicit_old_commit_copies_exact_blobs_not_current_result_files(self):
        original_sha = self.sha
        self.put('web/afton/route.html', b'NEW COMMITTED HTML')
        self.put('results/afton/summary.json', b'{"record":"new head"}')
        self.commit()
        manifest = afton.build(self.root, self.lab, original_sha)
        self.assertEqual(manifest['source_commit'], original_sha)
        self.assertEqual((self.root / 'engineering/afton/route.html').read_bytes(), self.raw_html)
        self.assertEqual((self.root / 'results/afton/summary.json').read_bytes(), b'{"record":"frozen"}\n')
        self.assertEqual((self.root / afton.MESH).read_bytes(), self.mesh)
        self.assertTrue((self.root / 'engineering/afton/vendor/three.module.js').is_file())
        for row in manifest['copied_files']:
            self.assertEqual(hashlib.sha256((self.root / row['public_path']).read_bytes()).hexdigest(), row['sha256'])
        self.assertEqual(json.loads((self.root / afton.MANIFEST).read_text()), manifest)

    def test_dirty_lab_and_short_revisions_fail_before_outputs_change(self):
        self.root.mkdir()
        sentinel = self.root / 'index.html'
        sentinel.write_bytes(b'PREEXISTING PAGE')
        self.put('untracked.txt', b'dirty')
        with self.assertRaisesRegex(ValueError, 'working-tree'):
            afton.build(self.root, self.lab, self.sha)
        self.assertEqual(sentinel.read_bytes(), b'PREEXISTING PAGE')
        self.assertFalse((self.root / 'engineering/afton').exists())
        (self.lab / 'untracked.txt').unlink()
        with self.assertRaisesRegex(ValueError, 'full 40-character'):
            afton.build(self.root, self.lab, self.sha[:8])

    def test_original_photo_and_archive_guards(self):
        for name in ['results/afton/images/original/photo.jpg',
                     'results/afton/images/replay/nested/photo.jpg',
                     'results/afton/images/full.jpg',
                     'results/afton/originals/photo.jpg',
                     'results/afton/photos.zip']:
            with self.subTest(name=name), self.assertRaises(ValueError):
                afton.validate_source_path(name)
        self.put('results/afton/images/original/photo.jpg', b'ORIGINAL PHOTOGRAPH')
        self.sha = self.commit()
        with self.assertRaisesRegex(ValueError, 'Original photographs'):
            afton.build(self.root, self.lab, self.sha)
        self.assertFalse(self.root.exists())

    def test_original_bytes_cannot_be_renamed_as_an_allowed_rendition(self):
        original = b'UNRESIZED SOURCE PHOTOGRAPH'
        self.put('results/afton/original-image-manifest.json', json.dumps({'files': [
            {'path': 'local-original.jpg', 'sha256': hashlib.sha256(original).hexdigest()}]}).encode())
        self.put('results/afton/images/replay/photo.jpg', original)
        self.sha = self.commit()
        with self.assertRaisesRegex(ValueError, 'Original photo bytes'):
            afton.build(self.root, self.lab, self.sha)
        self.assertFalse(self.root.exists())

    def test_mesh_mismatch_and_missing_relative_asset_fail_before_writing(self):
        self.put(afton.MESH, b'WRONG MESH')
        self.sha = self.commit()
        with self.assertRaisesRegex(ValueError, 'mesh path/hash'):
            afton.build(self.root, self.lab, self.sha)
        self.assertFalse(self.root.exists())
        self.put(afton.MESH, self.mesh)
        self.put('web/afton/route.html', b'<img src="../../results/afton/missing.png">')
        self.sha = self.commit()
        with self.assertRaisesRegex(ValueError, 'Missing committed relative'):
            afton.build(self.root, self.lab, self.sha)
        self.assertFalse(self.root.exists())

    def test_rebuild_reconciles_only_owned_roots_and_rejects_symlinks(self):
        afton.build(self.root, self.lab)
        outside = self.root / 'engineering/old-report.html'
        outside.write_bytes(b'KEEP OLD ROUTE')
        stale = self.root / 'results/afton/stale.json'
        stale.write_bytes(b'old')
        afton.build(self.root, self.lab, self.sha)
        self.assertFalse(stale.exists())
        self.assertEqual(outside.read_bytes(), b'KEEP OLD ROUTE')
        target = self.root / 'results/afton/summary.json'
        target.unlink()
        target.symlink_to(outside)
        with self.assertRaisesRegex(ValueError, 'symlink'):
            afton.build(self.root, self.lab, self.sha)
        self.assertEqual(outside.read_bytes(), b'KEEP OLD ROUTE')


class AftonSiteDerivativeTests(unittest.TestCase):
    # Reuse fixture helpers without repeating the publication test methods.
    setUp = AftonPublicationTests.setUp
    put = AftonPublicationTests.put
    commit = AftonPublicationTests.commit
    def prepare_site(self):
        afton.build(self.root, self.lab, self.sha)
        for name, value in {
            'scripts/build_research.py': b'# fixture site decorator\n',
            'research/registry.json': b'{"nodes":[]}\n',
            'research/pages.json': b'{"pages":[]}\n',
            'research/hierarchy.json': b'{"systems":[]}\n',
        }.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(value)
        for page in afton.PAGES:
            path = self.root / 'engineering/afton' / page
            path.write_bytes(path.read_bytes() + b'\n<aside>Research stage facts</aside>\n')

    def test_derivative_record_preserves_source_hashes_and_is_deterministic(self):
        self.prepare_site()
        target = self.root / afton.MANIFEST
        before = json.loads(target.read_bytes())
        result = afton.record_site_derivatives(self.root)
        self.assertEqual(result['copied_files'], before['copied_files'])
        self.assertEqual(result['source_commit'], self.sha)
        self.assertEqual(len(result['site_postprocessing']), 5)
        originals = {r['public_path']: r for r in before['copied_files']}
        for row in result['site_postprocessing']:
            self.assertEqual(row['source_sha256'], originals[row['public_path']]['sha256'])
            self.assertNotEqual(row['source_sha256'], row['public_sha256'])
            self.assertEqual(row['transformation'], afton.SITE_TRANSFORMATION)
            self.assertEqual([v['path'] for v in row['inputs']], [
                'scripts/build_research.py', 'research/registry.json',
                'research/pages.json', 'research/hierarchy.json'])
        declared = target.read_bytes()
        afton.record_site_derivatives(self.root)
        self.assertEqual(target.read_bytes(), declared)
        self.assertEqual(afton.record_site_derivatives(self.root, check=True), result)
        self.assertEqual(target.read_bytes(), declared)

    def test_check_detects_output_input_and_metadata_tampering_without_writes(self):
        self.prepare_site()
        afton.record_site_derivatives(self.root)
        target = self.root / afton.MANIFEST
        declared = target.read_bytes()
        for name in ['engineering/afton/terrain.html', 'scripts/build_research.py',
                     'research/registry.json', 'research/pages.json', 'research/hierarchy.json']:
            path = self.root / name
            original = path.read_bytes()
            path.write_bytes(original + b'CHANGED')
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'differ'):
                afton.record_site_derivatives(self.root, check=True)
            self.assertEqual(target.read_bytes(), declared)
            path.write_bytes(original)
        data = json.loads(declared)
        data['site_postprocessing'][0]['transformation'] = 'Undeclared transform'
        target.write_text(json.dumps(data))
        changed = target.read_bytes()
        with self.assertRaisesRegex(ValueError, 'differ'):
            afton.record_site_derivatives(self.root, check=True)
        self.assertEqual(target.read_bytes(), changed)

    def test_missing_html_and_outside_routes_are_refused(self):
        self.prepare_site()
        afton.record_site_derivatives(self.root)
        target = self.root / afton.MANIFEST
        declared = target.read_bytes()
        path = self.root / 'engineering/afton/route.html'
        original = path.read_bytes()
        path.unlink()
        with self.assertRaisesRegex(ValueError, 'Missing decorated'):
            afton.record_site_derivatives(self.root)
        self.assertEqual(target.read_bytes(), declared)
        path.write_bytes(original)
        for mutate in [lambda d: d['routes'].append('engineering/old-report.html'),
                       lambda d: d['site_postprocessing'].append({'public_path': 'index.html'})]:
            data = json.loads(declared)
            mutate(data)
            target.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'outside'):
                afton.record_site_derivatives(self.root)



class PublishedAftonInventoryTests(unittest.TestCase):
    def test_every_declared_public_file_is_tracked_for_clean_checkout(self):
        root = Path(__file__).resolve().parents[1]
        manifest = json.loads((root / afton.MANIFEST).read_text())
        tracked = set(subprocess.check_output(
            ['git', 'ls-files', '-z'], cwd=root).decode().split('\0'))
        missing = sorted(item['public_path'] for item in manifest['copied_files']
                         if item['public_path'] not in tracked)
        self.assertEqual(missing, [], 'Declared evidence would be absent from deployment')


    def test_every_frozen_showcase_asset_is_tracked_for_clean_checkout(self):
        root = Path(__file__).resolve().parents[1]
        config = json.loads((root / 'research/showcase.json').read_text())
        tracked = set(subprocess.check_output(
            ['git', 'ls-files', '-z'], cwd=root).decode().split('\0'))
        declared = set()
        for reference in config['editions']:
            edition = json.loads((root / reference['path']).read_text())
            declared.add(reference['path'])
            declared.add(edition['homepage_snapshot']['path'])
            declared.update(a['path'] for a in edition['assets'])
        self.assertEqual(sorted(declared - tracked), [],
                         'Frozen historical evidence would be absent from deployment')


if __name__ == '__main__':
    unittest.main()
