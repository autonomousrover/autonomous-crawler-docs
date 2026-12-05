"""Exercise importer reads, pinning and failure handling in disposable repositories."""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import sync_research as importer
from model import SECTIONS

REPO = 'https://github.com/example/lab'
NOTE = 'research/notebooks/fixture.md'
BLOB = 'raw/data.bin'
INDEX = 'research/registry.json'


class ImportBatchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.lab = Path(tmp.name) / 'lab'
        self.site = Path(tmp.name).resolve() / 'site'
        for directory in (self.lab, self.site):
            (directory / NOTE).parent.mkdir(parents=True)
        (self.lab / BLOB).parent.mkdir()
        (self.lab / 'raw/new file.png').write_bytes(b'path with spaces')
        self.text = '# Fixture\n' + '\n'.join('## '+s+'\nFixture.' for s in SECTIONS)
        self.text += '\n[Artifact](../../raw/data.bin#sample) ![Plot](../../raw/new%20file.png)\n'
        self.text += '[Self](fixture.md#question) [External](https://example.org/)\n'
        self.git('init', '-q')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'user.name', 'Fixture')
        self.old = self.snapshot(b'first\x00\nblob 42\n')
        self.new = self.snapshot(b'second\xff\x00\n')
        self.enterContext(patch.object(importer, 'ROOT', self.site))

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.lab)

    def commit(self):
        self.git('add', '.')
        self.git('commit', '-qm', 'Fixture')
        return self.git('rev-parse', 'HEAD').decode().strip()

    def snapshot(self, raw):
        artifact = dict(path=BLOB, sha256=hashlib.sha256(raw).hexdigest(), description='Binary evidence')
        (self.lab / BLOB).write_bytes(raw)
        (self.lab / NOTE).write_text(self.text)
        stamp = '2026-01-01T00:00:00Z'
        node = dict(id='fixture', title='Fixture', question='Question?', outcome='Result',
                    next_steps='Steps', metadata_notes='Metadata', stage='research', status='planned',
                    evidence_kind='documentation', created_at=stamp, updated_at=stamp,
                    notebook=NOTE, sources=[], software=[], parts=[], artifacts=[artifact]*3)
        (self.lab / INDEX).write_text(json.dumps(dict(schema_version=1, nodes=[node], edges=[])))
        return self.commit()

    def expected(self, sha):
        registry = json.loads(self.git('show', sha+':'+INDEX))
        for a in registry['nodes'][0]['artifacts']:
            a.update(repository=REPO, commit=sha)
            self.assertEqual(a['sha256'], hashlib.sha256(self.git('show', sha+':'+a['path'])).hexdigest())
        text = self.text.replace('../../raw/data.bin', REPO+'/blob/'+sha+'/raw/data.bin')
        text = text.replace('../../raw/new%20file.png', 'https://raw.githubusercontent.com/example/lab/'+sha+'/raw/new%20file.png')
        return registry, {NOTE:text.encode()}

    @contextmanager
    def tracked(self):
        started = []
        real = subprocess.Popen
        def start(*args, **kwargs):
            proc = real(*args, **kwargs)
            started.append(proc)
            return proc
        with patch.object(subprocess, 'Popen', side_effect=start):
            yield started
        for proc in started:
            self.assertIsNotNone(proc.poll())
            for stream in (proc.stdin,proc.stdout):
                if stream:
                    self.assertTrue(stream.closed)

    def seed(self, sha):
        registry, notes = self.expected(sha)
        (self.site / INDEX).write_text(json.dumps(registry))
        (self.site / NOTE).write_bytes(notes[NOTE])
        imported = dict(repository=REPO, commit=sha, node_ids=['fixture'],
                        notebook_sha256={NOTE:hashlib.sha256(notes[NOTE]).hexdigest()})
        (self.site / 'research/lab-import.json').write_text(json.dumps(imported))
        (self.site / 'research/project.json').write_text(json.dumps({'schema_version':1,'name':'Fixture'}))
        (self.site / 'research/events.jsonl').write_bytes(b'')

    def files(self):
        return {p:p.read_bytes() for p in self.site.rglob('*') if p.is_file()}

    def test_preparation_matches_original_git_reads_for_both_pins(self):
        for sha in (self.old,self.new):
            expected = self.expected(sha)
            with self.tracked() as started:
                self.assertEqual(importer.prepare_history(self.lab,sha,REPO),expected)
            self.assertEqual([p.args[1] for p in started],['cat-file'])

    def test_sync_and_same_pin_check_preserve_state(self):
        self.seed(self.old)
        self.assertTrue(importer.sync(self.lab)['changed'])
        registry,notes=self.expected(self.new)
        self.assertEqual(json.loads((self.site/INDEX).read_bytes()),registry)
        self.assertEqual((self.site/NOTE).read_bytes(),notes[NOTE])
        before=self.files()
        with self.tracked() as started:
            self.assertFalse(importer.sync(self.lab,check=True)['changed'])
        self.assertEqual(self.files(),before)
        self.assertEqual([p.args[1] for p in started],['status','rev-parse','cat-file'])

    def test_missing_target_and_conflicting_duplicate_hash_close_reader(self):
        self.seed(self.old)
        before=self.files()
        (self.lab/NOTE).write_text(self.text+'[Missing](../../raw/missing.bin)')
        self.commit()
        with self.tracked(), self.assertRaisesRegex((ValueError,subprocess.CalledProcessError),'missing.bin'):
            importer.sync(self.lab)
        self.assertEqual(self.files(),before)
        reg=json.loads((self.lab/INDEX).read_bytes())
        reg['nodes'][0]['artifacts'][1]['sha256']='0'*64
        (self.lab/INDEX).write_text(json.dumps(reg))
        self.commit()
        with self.tracked(), self.assertRaisesRegex(ValueError,'hash mismatch'):
            importer.sync(self.lab)
        self.assertEqual(self.files(),before)

    def test_dirty_lab_ownership_and_validation_rollback(self):
        self.seed(self.old)
        before=self.files()
        (self.lab/NOTE).write_text('# Incomplete sections')
        with self.assertRaisesRegex(ValueError,'Commit the lab'):
            importer.sync(self.lab)
        self.commit()
        with self.assertRaisesRegex(ValueError,'notebook missing section'):
            importer.sync(self.lab)
        self.assertEqual(self.files(),before)
        (self.site/NOTE).write_text('Edited')
        edited=self.files()
        with self.assertRaisesRegex(ValueError,'Lab-owned notebook'):
            importer.sync(self.lab)
        self.assertEqual(self.files(),edited)
