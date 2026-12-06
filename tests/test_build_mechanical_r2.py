"""Small Git fixtures; no native solve, browser, import or full site build."""
import hashlib
import gzip
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts/build_mechanical_r2.py'
GIT = '/Library/Developer/CommandLineTools/usr/bin/git'
if not Path(GIT).exists():
    GIT = 'git'
PRODUCER = 'a' * 40
RUNS = ('048', '051', '052', '053', '054')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


class MechanicalPublication(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SCRIPT.exists(), 'Mechanical R2 publication adapter is missing')
        sys.path.insert(0, str(ROOT / 'scripts'))
        spec = importlib.util.spec_from_file_location('build_mechanical_r2', SCRIPT)
        self.adapter = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.adapter)
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.lab, self.site = self.base / 'lab', self.base / 'site'
        self.lab.mkdir()
        self.site.mkdir()
        self.git('init', '-q')
        self.git('config', 'user.email', 'fixture@example.invalid')
        self.git('config', 'user.name', 'Fixture')
        viewer = 'web/mechanical-r2/'
        html = '<html><head><script type="importmap">{"imports":{"three":"../solar/vendor/three.module.js"}}</script></head><main><a href="../solar/revision-cad.html">Earlier</a></main></html>'
        self.write(viewer + 'index.html', html)
        self.write(viewer + 'subassemblies.html', html)
        self.write(viewer + 'app.js', "import { OrbitControls } from '../solar/vendor/OrbitControls.js';\nconst base=new URL('../../results/mechanical-r2/054-run-01/',import.meta.url);\nconst url=name=>new URL(name,base).href, $=id=>document.getElementById(id);\n")
        self.write(viewer + 'subassemblies.js', "import {OrbitControls} from '../solar/vendor/OrbitControls.js';\nconst base=new URL(`../../results/mechanical-r2/${runs[runId]?runId:'048-run-01'}/`,import.meta.url);\nconst sources=[new URL('../../research/sources/mechanical-r2-2026-12-05/baseline-harness-bom.json',import.meta.url),new URL('../../research/sources/mechanical-r2-2026-12-05/mechanical-followup-observations.json',import.meta.url),new URL(`../../research/evidence/${run.evidence}/installed-part-sources.json`,import.meta.url)];\n$('notebook').href='../../research/notebooks/'+run.notebook+'.md';\n")
        for name in ('style.css', 'subassemblies.css'):
            self.write(viewer + name, 'body{color:#123}')
        for stage in ('052', '053'):
            self.write(viewer + 'trials/' + stage + '.html', '<html><main><a href="../../../results/mechanical-r2/' + stage + '-run-01/manifest.json">Manifest</a><a href="../../../results/mechanical-r2/' + stage + '-run-01/runtime-coverage.json">Audit</a><a href="../../../results/mechanical-r2/' + stage + '-run-01/execution-failure.json">Exception</a><img src="../../../research/evidence/failure-' + stage + '/figure.svg"></main><script>const base=new URL(\'../../../results/mechanical-r2/' + stage + '-run-01/\',location.href);</script></html>')
            self.write('research/evidence/failure-' + stage + '/figure.svg', '<svg/>')
        for stage in RUNS:
            folder = 'results/mechanical-r2/' + stage + '-run-01/'
            outputs = {'mesh.json.gz': b'fixture mesh', 'runtime-coverage.json': b'{}', 'execution-failure.json': b'{}'}
            if stage in ('048', '051'):
                outputs['design.json'] = b'{"stations":{"battery":{}}}'
                for name in ('assembly.step', 'assembly.glb', 'plan.svg', 'report.json', 'mesh.json.gz'):
                    outputs['subassemblies/battery/' + name] = b'fixture station asset'
            if stage == '054':
                files = ('report.json', 'inventory.json', 'stock-schedule.json', 'unit-schedule.json',
                         'assembly.step.gz', 'assembly.glb', 'all-plan.svg.gz', 'all-elevation.svg.gz',
                         'wire-schedule.json', 'wire-loads.json', 'fastener-schedule.json', 'native-properties.json')
                outputs.update({name: b'{}' for name in files})
                cases = ('nominal-selected', 'worst-supplier-print-tolerance', 'service-extraction',
                         'old-box-negative-control', 'commercial-comparator', 'larger-pack-adverse')
                outputs['report.json'] = json.dumps({'cases': {key: {'report': 'cases/' + key + '.json'} for key in cases}}).encode()
                for key in cases:
                    outputs['cases/' + key + '.json'] = b'{}'
                for key in ('old-box-negative-control', 'commercial-comparator', 'larger-pack-adverse'):
                    outputs['cases/' + key + '.mesh.json.gz'] = gzip.compress(b'{"objects":[]}', mtime=0)
                outputs.update({'features.html': b'<html><section id="tray--floor"><a href="parts/floor.step.gz">STEP</a></section></html>', 'parts/floor.step.gz': b'fixture STEP', 'cut-schedule.json': b'{"tray/floor":{"features":"features.html#tray--floor"}}'})
            for name, raw in outputs.items():
                self.write(folder + name, raw)
            self.write(folder + 'manifest.json', json.dumps({'source_commit': PRODUCER, 'run_id': stage + '-run-01', 'status': 'execution_failed' if stage in ('052', '053') else 'executed', 'outputs': [{'path': name, 'sha256': digest(raw), 'bytes': len(raw)} for name, raw in outputs.items()]}))
        for name in ('baseline-harness-bom.json', 'mechanical-followup-observations.json'):
            self.write('research/sources/mechanical-r2-2026-12-05/' + name, '[]')
        for stage in ('mechanical-subassemblies-048', 'mechanical-subassemblies-retention-051'):
            self.write('research/evidence/' + stage + '/installed-part-sources.json', '{}')
        for name in ('three.module.js', 'three.core.js', 'OrbitControls.js'):
            self.write('web/solar/vendor/' + name, '// fixture ' + name)
            target = self.site / 'engineering/assets/lab/web/solar/vendor' / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text('// fixture ' + name)
        self.write('unrelated/native-huge.step', 'outside viewer closure')
        self.commit = self.commit_all()
        (self.site / 'research').mkdir()
        (self.site / 'research/lab-import.json').write_text(json.dumps({'repository': self.adapter.REPOSITORY, 'commit': self.commit}))

    def git(self, *args):
        env = dict(os.environ, GIT_NO_LAZY_FETCH='1')
        return subprocess.check_output([GIT, '-c', 'gc.auto=0', '-C', str(self.lab), *args], env=env, stderr=subprocess.PIPE).decode().strip()

    def write(self, path, raw):
        target = self.lab / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw.encode() if isinstance(raw, str) else raw)

    def commit_all(self):
        self.git('add', '.')
        self.git('commit', '-qm', 'fixture')
        return self.git('rev-parse', 'HEAD')

    def future_active(self, stage='055', protocol=True):
        original = self.lab / 'results/mechanical-r2/054-run-01'
        active = original.parent / (stage + '-run-01')
        shutil.copytree(original, active)
        record = json.loads((active / 'manifest.json').read_text())
        record['run_id'] = stage + '-run-01'
        (active / 'manifest.json').write_text(json.dumps(record))
        shutil.rmtree(original)
        outputs = {'runtime-coverage.json': b'{}', 'execution-failure.json': b'{"traceback":"native construction failed"}', 'runtime.json': b'{}'}
        for name, raw in outputs.items():
            self.write('results/mechanical-r2/054-run-01/' + name, raw)
        self.write('results/mechanical-r2/054-run-01/manifest.json', json.dumps({
            'source_commit': PRODUCER, 'run_id': '054-run-01', 'status': 'execution_failed',
            'cases': list(self.adapter.SYSTEM_CASES),
            'outputs': [{'path': name, 'sha256': digest(raw), 'bytes': len(raw)} for name, raw in outputs.items()]}))
        replay = (self.lab / 'web/mechanical-r2/trials/052.html').read_text().replace('052', '054')
        self.write('web/mechanical-r2/trials/054.html', replay)
        self.write('research/evidence/failure-054/figure.svg', '<svg/>')
        app = self.lab / 'web/mechanical-r2/app.js'
        app.write_text(app.read_text().replace('054-run-01', stage + '-run-01'))
        if protocol:
            self.write('configs/mechanical-r2/protocol.json', json.dumps({'system_execution': {'run_id': stage + '-run-01'}}))
        return self.commit_all()

    def test_active_054_is_recorded_from_exact_viewer_base(self):
        record = self.adapter.build(self.site, self.lab)
        self.assertEqual(record.get('active_run'), '054-run-01')

    def test_future_active_055_preserves_failed_054_as_separate_replay(self):
        selected = self.future_active()
        try:
            record = self.adapter.build(self.site, self.lab, source=selected)
        except ValueError as exc:
            self.fail('Active 055 with preserved failed 054 is unsupported: ' + str(exc))
        self.assertEqual(record.get('active_run'), '055-run-01')
        self.assertEqual(record.get('failed_runs'), ['052-run-01', '053-run-01', '054-run-01'])
        self.assertEqual(len(record['routes']), 6)
        self.assertIn(self.adapter.PREFIX + 'trials/054.html', record['routes'])
        app = (self.site / self.adapter.PREFIX / 'app.js').read_text()
        self.assertIn('/' + selected + '/results/mechanical-r2/055-run-01/', app)
        replay = (self.site / self.adapter.PREFIX / 'trials/054.html').read_text()
        self.assertIn('/' + selected + '/results/mechanical-r2/054-run-01/', replay)
        self.assertIn('/' + selected + '/research/evidence/failure-054/figure.svg', replay)
        (self.site / 'research/lab-import.json').write_text(json.dumps({
            'repository': self.adapter.REPOSITORY, 'commit': selected}))
        self.adapter.record_site_derivatives(self.site)
        self.adapter.audit_sources(self.site, self.lab)
        self.adapter.build(self.site, self.lab, source=selected, check=True)

    def test_future_active_056_can_fall_back_to_exact_viewer_base(self):
        selected = self.future_active(stage='056', protocol=False)
        record = self.adapter.build(self.site, self.lab, source=selected)
        self.assertEqual(record['active_run'], '056-run-01')
        self.assertIn('054-run-01', record['failed_runs'])

    def test_failed_054_missing_consumed_record_is_rejected(self):
        self.future_active()
        path = self.lab / 'results/mechanical-r2/054-run-01/manifest.json'
        record = json.loads(path.read_text())
        record['outputs'] = [row for row in record['outputs'] if row['path'] != 'execution-failure.json']
        path.write_text(json.dumps(record))
        (path.parent / 'execution-failure.json').unlink()
        with self.assertRaisesRegex(ValueError, 'verified output'):
            self.adapter.build(self.site, self.lab, source=self.commit_all())

    def test_active_protocol_and_viewer_mismatch_fails_closed(self):
        self.write('configs/mechanical-r2/protocol.json', '{"system_execution":{"run_id":"055-run-01"}}')
        with self.assertRaisesRegex(ValueError, 'active.*mismatch'):
            self.adapter.build(self.site, self.lab, source=self.commit_all())

    def test_failed_054_case_request_list_is_not_executed_case_results(self):
        path = self.lab / 'results/mechanical-r2/054-run-01/manifest.json'
        record = json.loads(path.read_text())
        record.update(status='execution_failed', cases=list(self.adapter.SYSTEM_CASES))
        path.write_text(json.dumps(record))
        with self.assertRaisesRegex(ValueError, 'Active integrated run.*execution_failed'):
            self.adapter.build(self.site, self.lab, source=self.commit_all())

    def test_failed_054_replay_members_require_verified_output_closure(self):
        self.future_active()
        path = self.lab / 'results/mechanical-r2/054-run-01/manifest.json'
        record = json.loads(path.read_text())
        record['outputs'] = [row for row in record['outputs'] if row['path'] != 'runtime-coverage.json']
        path.write_text(json.dumps(record))
        self.write('results/mechanical-r2/054-run-01/runtime-coverage.json', b'undeclared changed runtime')
        with self.assertRaisesRegex(ValueError, 'closure'):
            self.adapter.build(self.site, self.lab, source=self.commit_all())

    def add_sourcing(self):
        folder = 'research/sources/mechanical-r2-2026-12-05/'
        names = ('battery-options.json', 'battery-decision.md', 'baseline-manifest.json',
                 'baseline-harness-bom.json', 'baseline-placement-register.csv', 'sourcing-observations.json',
                 'battery-gea352s60x6gt-manufacturer.html', 'battery-gea352s60x6gt-eu-manufacturer.html',
                 'battery-family-operating-instructions.pdf')
        for name in names:
            raw = b'{}' if name.endswith('.json') else b'retained source bytes'
            if name.endswith('manufacturer.html'):
                raw = b'x' * 1_100_000
            self.write(folder + name, raw)
        archive = b'retained observation PDF'
        self.write(folder + 'raw/source.pdf', archive)
        self.write(folder + 'sourcing-observations.json', json.dumps({'items': [{
            'raw_archive_status': 'retained', 'raw_archive_file': 'raw/source.pdf',
            'raw_archive_sha256': digest(archive)}]}))
        self.write('configs/mechanical-r2/selection.json', '{}')
        historical = self.commit_all()
        inputs = []
        for path in [folder + name for name in names] + ['configs/mechanical-r2/selection.json']:
            raw = (self.lab / path).read_bytes()
            inputs.append({'path': path, 'sha256': digest(raw), 'bytes': len(raw),
                           'repository': self.adapter.REPOSITORY, 'commit': historical})
        self.write('research/evidence/mechanical-sourcing-047/source-record.json', json.dumps({
            'schema_version': 1, 'stage_id': 'mechanical-sourcing-047', 'evidence_kind': 'documentation',
            'source_commit': historical, 'inputs': inputs, 'screenshot': {'status': 'pending'}}))
        self.write('research/evidence/mechanical-sourcing-047/battery-comparison.svg', '<svg/>')
        self.write('web/mechanical-r2/sourcing.html', '<html><head><script src="sourcing.js" defer></script></head><main><img src="../../research/evidence/mechanical-sourcing-047/battery-comparison.svg"><a href="../../research/sources/mechanical-r2-2026-12-05/battery-options.json">Options</a><a href="../../research/notebooks/mechanical-sourcing-047.md">Notebook</a><a href="../../research/evidence/mechanical-sourcing-047/source-record.json">Record</a></main></html>')
        self.write('web/mechanical-r2/sourcing.js', "const base = new URL('../../', location.href);\nconst sourceDir='research/sources/mechanical-r2-2026-12-05/';\n")
        return historical, self.commit_all()

    def test_sourcing_is_seventh_small_route_with_historical_input_proof(self):
        self.future_active()
        historical, selected = self.add_sourcing()
        record = self.adapter.build(self.site, self.lab, source=selected)
        self.assertIn(self.adapter.PREFIX + 'sourcing.html', record['routes'])
        self.assertEqual(len(record['routes']), 7)
        self.assertEqual(record['sourcing']['producer_commit'], historical)
        public = self.site / self.adapter.PREFIX
        page = (public / 'sourcing.html').read_text()
        script = (public / 'sourcing.js').read_text()
        self.assertIn('/' + selected + '/research/evidence/mechanical-sourcing-047/battery-comparison.svg', page)
        self.assertIn('../../history/stages/mechanical-sourcing-047.html', page)
        self.assertIn('/' + selected + '/', script)
        self.assertNotIn("new URL('../../', location.href)", script)
        paths = {row['source_path']: row for row in record['remote_outputs']}
        for path in ('research/sources/mechanical-r2-2026-12-05/baseline-placement-register.csv',
                     'research/sources/mechanical-r2-2026-12-05/raw/source.pdf',
                     'configs/mechanical-r2/selection.json'):
            row = paths[path]
            self.assertEqual(row['source_sha256'], digest((self.lab / path).read_bytes()))
            self.assertEqual(row['source_bytes'], (self.lab / path).stat().st_size)
            self.assertIn('/' + selected + '/', row['url'])
        self.assertLess(record['package_bytes'], 100000)
        self.assertFalse(any(path.suffix == '.pdf' for path in public.rglob('*')))
        (self.site / 'research/lab-import.json').write_text(json.dumps({
            'repository': self.adapter.REPOSITORY, 'commit': selected}))
        self.adapter.record_site_derivatives(self.site)
        self.adapter.build(self.site, self.lab, source=selected, check=True)
        self.adapter.audit_sources(self.site, self.lab)

    def test_sourcing_rejects_consumer_drift_from_recorded_historical_inputs(self):
        self.add_sourcing()
        self.write('research/sources/mechanical-r2-2026-12-05/battery-options.json', '{"changed":true}')
        with self.assertRaisesRegex(ValueError, 'sourcing input'):
            self.adapter.build(self.site, self.lab, source=self.commit_all())

    def test_sourcing_rejects_corrupt_retained_archive(self):
        self.add_sourcing()
        self.write('research/sources/mechanical-r2-2026-12-05/raw/source.pdf', 'corrupt archive')
        with self.assertRaisesRegex(ValueError, 'sourcing archive'):
            self.adapter.build(self.site, self.lab, source=self.commit_all())

    def test_sourcing_requires_linked_inputs_in_the_historical_index(self):
        self.add_sourcing()
        path = self.lab / 'research/evidence/mechanical-sourcing-047/source-record.json'
        record = json.loads(path.read_text())
        record['inputs'] = [row for row in record['inputs'] if not row['path'].endswith('battery-decision.md')]
        path.write_text(json.dumps(record))
        with self.assertRaisesRegex(ValueError, 'sourcing input closure'):
            self.adapter.build(self.site, self.lab, source=self.commit_all())

    def test_pinned_shell_remote_bulk_and_local_fragment_route(self):
        record = self.adapter.build(self.site, self.lab)
        root = self.site / self.adapter.PREFIX
        app = (root / 'app.js').read_text()
        self.assertIn('/' + self.commit + '/results/mechanical-r2/054-run-01/', app)
        self.assertIn("new URL('features.html',import.meta.url)", app)
        features = (root / 'features.html').read_text()
        self.assertIn('crypto.subtle.digest', features)
        self.assertIn('hashchange', features)
        self.assertIn('/' + self.commit + '/results/mechanical-r2/054-run-01/features.html', features)
        self.assertFalse((root / 'mesh.json.gz').exists())
        self.assertNotIn('unrelated/native-huge.step', str(record))
        self.assertEqual(record['consumer_commit'], self.commit)
        self.assertEqual(record['producers']['054-run-01'], PRODUCER)
        self.assertEqual(record['routes'], [route for route in self.adapter.ROUTES if not route.endswith(('trials/054.html', 'sourcing.html'))])
        self.assertIn('../solar-cad.html', (root / 'index.html').read_text())
        self.assertIn('../../history/stages/', (root / 'subassemblies.js').read_text())
        self.assertLess(record['package_bytes'], 100_000)
        self.assertEqual(record, self.adapter.build(self.site, self.lab, check=True))

    def test_every_published_source_mapping_has_blob_hash_size_and_pin(self):
        record = self.adapter.build(self.site, self.lab)
        for row in record['copied_files'] + record['remote_outputs'] + record['vendor_files']:
            raw = subprocess.check_output([GIT, '-C', str(self.lab), 'show', self.commit + ':' + row['source_path']])
            self.assertEqual(row['source_sha256'], digest(raw))
            self.assertEqual(row['source_bytes'], len(raw))
            self.assertEqual(row['source_commit'], self.commit)
        for row in record['remote_outputs']:
            self.assertIn('/' + self.commit + '/', row['url'])
        self.adapter.audit_sources(self.site, self.lab)
        (self.site / self.adapter.PREFIX / 'app.js').write_text('tampered derivative')
        with self.assertRaisesRegex(ValueError, 'stale'):
            self.adapter.audit_sources(self.site, self.lab)

    def test_source_audit_rejects_changed_selected_import_pin(self):
        self.adapter.build(self.site, self.lab)
        self.write('unrelated/next-selected.txt', 'new selected import')
        selected = self.commit_all()
        path = self.site / 'research/lab-import.json'
        path.write_text(json.dumps({'repository': self.adapter.REPOSITORY, 'commit': selected}))
        with self.assertRaisesRegex(ValueError, 'selected.*pin'):
            self.adapter.audit_sources(self.site, self.lab)
        path.write_text(json.dumps({'repository': self.adapter.REPOSITORY, 'commit': self.commit}))
        self.assertEqual(self.adapter.audit_sources(self.site, self.lab)['consumer_commit'], self.commit)

    def test_explicit_candidate_build_requires_matching_selection_for_source_audit(self):
        self.write('unrelated/candidate.txt', 'candidate source')
        candidate = self.commit_all()
        record = self.adapter.build(self.site, self.lab, source=candidate)
        self.assertEqual(record['consumer_commit'], candidate)
        with self.assertRaisesRegex(ValueError, 'selected.*pin'):
            self.adapter.audit_sources(self.site, self.lab)
        (self.site / 'research/lab-import.json').write_text(json.dumps({
            'repository': self.adapter.REPOSITORY, 'commit': candidate}))
        self.assertEqual(self.adapter.audit_sources(self.site, self.lab)['consumer_commit'], candidate)

    def test_selected_import_does_not_follow_new_head(self):
        self.write('unrelated/next.txt', 'new head')
        self.commit_all()
        self.assertEqual(self.adapter.build(self.site, self.lab)['consumer_commit'], self.commit)

    def test_rejects_symbolic_pin_dirty_lab_and_vendor_drift(self):
        with self.assertRaisesRegex(ValueError, '40-character'):
            self.adapter.build(self.site, self.lab, source='HEAD')
        self.write('unrelated/untracked.txt', 'dirty')
        with self.assertRaisesRegex(ValueError, 'working-tree'):
            self.adapter.build(self.site, self.lab)
        (self.lab / 'unrelated/untracked.txt').unlink()
        (self.site / 'engineering/assets/lab/web/solar/vendor/three.core.js').write_text('drift')
        with self.assertRaisesRegex(ValueError, 'vendor'):
            self.adapter.build(self.site, self.lab)

    def test_rejects_changed_source_patterns_before_writing(self):
        self.write('web/mechanical-r2/app.js', 'unexpected upstream redesign')
        pin = self.commit_all()
        with self.assertRaisesRegex(ValueError, 'transformation'):
            self.adapter.build(self.site, self.lab, source=pin)
        self.assertFalse((self.site / self.adapter.PREFIX).exists())

    def test_rejects_unindexed_altered_native_link_in_build_and_audit(self):
        self.adapter.build(self.site, self.lab)
        path = self.lab / 'results/mechanical-r2/054-run-01/manifest.json'
        record = json.loads(path.read_text())
        record['outputs'] = [row for row in record['outputs'] if row['path'] != 'parts/floor.step.gz']
        path.write_text(json.dumps(record))
        self.write('results/mechanical-r2/054-run-01/parts/floor.step.gz', b'undeclared altered native file')
        selected = self.commit_all()
        public_manifest = self.site / self.adapter.MANIFEST
        published = json.loads(public_manifest.read_text())
        published['consumer_commit'] = selected
        public_manifest.write_text(json.dumps(published))
        (self.site / 'research/lab-import.json').write_text(json.dumps({
            'repository': self.adapter.REPOSITORY, 'commit': selected}))
        with self.subTest(operation='build'):
            with self.assertRaisesRegex(ValueError, 'closure'):
                self.adapter.build(self.site, self.lab, source=selected)
        with self.subTest(operation='audit_sources'):
            with self.assertRaisesRegex(ValueError, 'closure'):
                self.adapter.audit_sources(self.site, self.lab)

    def test_rejects_consumed_mesh_missing_from_tree_and_index(self):
        path = self.lab / 'results/mechanical-r2/054-run-01/manifest.json'
        record = json.loads(path.read_text())
        record['outputs'] = [row for row in record['outputs'] if row['path'] != 'mesh.json.gz']
        path.write_text(json.dumps(record))
        (path.parent / 'mesh.json.gz').unlink()
        selected = self.commit_all()
        with self.assertRaisesRegex(ValueError, 'verified output'):
            self.adapter.build(self.site, self.lab, source=selected)
        self.assertFalse((self.site / self.adapter.PREFIX).exists())

    def test_rejects_linked_native_missing_from_tree_and_index(self):
        path = self.lab / 'results/mechanical-r2/054-run-01/manifest.json'
        record = json.loads(path.read_text())
        record['outputs'] = [row for row in record['outputs'] if row['path'] != 'parts/floor.step.gz']
        path.write_text(json.dumps(record))
        (path.parent / 'parts/floor.step.gz').unlink()
        with self.assertRaisesRegex(ValueError, 'verified output'):
            self.adapter.build(self.site, self.lab, source=self.commit_all())

    def test_rejects_unindexed_data_driven_schedule_case_and_comparison_links(self):
        updates = {
            'cut-schedule.json': b'{"part":{"step":"parts/missing.step.gz"}}',
            'unit-schedule.json': b'{"unit":{"step":"units/missing.step.gz"}}',
            'cases/larger-pack-adverse.mesh.json.gz': gzip.compress(b'{"objects":[{"comparison_step":"cases/missing.step.gz"}]}', mtime=0),
        }
        report = json.loads((self.lab / 'results/mechanical-r2/054-run-01/report.json').read_text())
        report['cases']['nominal-selected']['report'] = 'cases/missing.json'
        updates['report.json'] = json.dumps(report).encode()
        for name, raw in updates.items():
            with self.subTest(member=name):
                self.git('reset', '--hard', self.commit)
                self.write('results/mechanical-r2/054-run-01/' + name, raw)
                path = self.lab / 'results/mechanical-r2/054-run-01/manifest.json'
                record = json.loads(path.read_text())
                for row in record['outputs']:
                    if row['path'] == name:
                        row.update(sha256=digest(raw), bytes=len(raw))
                path.write_text(json.dumps(record))
                with self.assertRaisesRegex(ValueError, 'verified output'):
                    self.adapter.build(self.site, self.lab, source=self.commit_all())

    def test_historical_post_run_audit_is_separately_verified_and_indexed(self):
        folder = self.lab / 'results/mechanical-r2/051-run-01'
        manifest_raw = (folder / 'manifest.json').read_bytes()
        manifest = json.loads(manifest_raw)
        audit = {'original_manifest_sha256': digest(manifest_raw), 'source_commit': PRODUCER,
                 'verified_output_files': len(manifest['outputs'])}
        audit_path = folder / 'independent-export-audit.json'
        audit_path.write_text(json.dumps(audit))
        record = self.adapter.build(self.site, self.lab, source=self.commit_all())
        self.assertIn('results/mechanical-r2/051-run-01/independent-export-audit.json',
                      [row['source_path'] for row in record['remote_outputs']])
        audit['verified_output_files'] = 0
        audit_path.write_text(json.dumps(audit))
        with self.assertRaisesRegex(ValueError, 'post-run audit'):
            self.adapter.build(self.site, self.lab, source=self.commit_all())

    def test_rejects_output_hash_and_feature_fragment_mismatch(self):
        path = 'results/mechanical-r2/054-run-01/parts/floor.step.gz'
        self.write(path, 'changed')
        pin = self.commit_all()
        with self.assertRaisesRegex(ValueError, 'output'):
            self.adapter.build(self.site, self.lab, source=pin)
        self.write(path, b'fixture STEP')
        self.write('results/mechanical-r2/054-run-01/cut-schedule.json', '{"x":{"features":"features.html#missing"}}')
        manifest_path = self.lab / 'results/mechanical-r2/054-run-01/manifest.json'
        manifest = json.loads(manifest_path.read_text())
        for row in manifest['outputs']:
            raw = (manifest_path.parent / row['path']).read_bytes()
            row.update(sha256=digest(raw), bytes=len(raw))
        manifest_path.write_text(json.dumps(manifest))
        pin = self.commit_all()
        with self.assertRaisesRegex(ValueError, 'fragment'):
            self.adapter.build(self.site, self.lab, source=pin)

    def test_check_detects_changes_and_preserves_unowned_files(self):
        self.adapter.build(self.site, self.lab)
        page = self.site / self.adapter.PREFIX / 'app.js'
        page.write_text('changed')
        with self.assertRaisesRegex(ValueError, 'stale'):
            self.adapter.build(self.site, self.lab, check=True)
        extra = self.site / self.adapter.PREFIX / 'unowned.txt'
        extra.write_text('keep')
        with self.assertRaisesRegex(ValueError, 'Unowned'):
            self.adapter.build(self.site, self.lab)
        self.assertEqual(extra.read_text(), 'keep')

    def test_registered_site_postprocessing_retains_auditable_content(self):
        self.assertTrue(hasattr(self.adapter, 'record_site_derivatives'), 'Missing postprocessing provenance hook')
        self.adapter.build(self.site, self.lab)
        path = self.site / self.adapter.ROUTES[0]
        path.write_text(path.read_text().replace('</main>', '<!-- research-stage-facts:start -->Registered facts<!-- research-stage-facts:end --></main>'))
        self.adapter.record_site_derivatives(self.site)
        self.adapter.record_site_derivatives(self.site, check=True)
        self.adapter.build(self.site, self.lab, check=True)
        self.adapter.audit_sources(self.site, self.lab)
        path.write_text(path.read_text().replace('Earlier', 'Changed claim'))
        with self.assertRaisesRegex(ValueError, 'content'):
            self.adapter.record_site_derivatives(self.site)

    def test_rejects_active_feature_html(self):
        path = self.lab / 'results/mechanical-r2/054-run-01/features.html'
        path.write_text('<html><script>alert(1)</script><section id="tray--floor"></section></html>')
        manifest_path = path.parent / 'manifest.json'
        manifest = json.loads(manifest_path.read_text())
        for row in manifest['outputs']:
            raw = (path.parent / row['path']).read_bytes()
            row.update(sha256=digest(raw), bytes=len(raw))
        manifest_path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, 'active feature'):
            self.adapter.build(self.site, self.lab, source=self.commit_all())

    def test_large_feature_source_keeps_local_delivery_bounded(self):
        path = self.lab / 'results/mechanical-r2/054-run-01/features.html'
        path.write_text('<html><section id="tray--floor">' + 'dimension ' * 130000 + '</section></html>')
        manifest_path = path.parent / 'manifest.json'
        manifest = json.loads(manifest_path.read_text())
        for row in manifest['outputs']:
            raw = (path.parent / row['path']).read_bytes()
            row.update(sha256=digest(raw), bytes=len(raw))
        manifest_path.write_text(json.dumps(manifest))
        record = self.adapter.build(self.site, self.lab, source=self.commit_all())
        self.assertLess(record['package_bytes'], 100000)
        self.assertLess((self.site / self.adapter.PREFIX / 'features.html').stat().st_size, 10000)

    def test_rejects_path_escape_and_budget_overflow(self):
        for path in ('../x', '/x', './x', 'a//b', 'a%2fb', 'a#b', 'a\\b'):
            with self.assertRaises(ValueError):
                self.adapter.validate_path(path)
        self.write('web/mechanical-r2/style.css', b'x' * 1_048_576)
        pin = self.commit_all()
        with self.assertRaisesRegex(ValueError, 'budget'):
            self.adapter.build(self.site, self.lab, source=pin)


if __name__ == '__main__':
    unittest.main()
