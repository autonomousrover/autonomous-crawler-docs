"""Exercise the publication boundary without running any real generator or push."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import prepare_mechanical_publication as publication


A = 'a' * 40
B = 'b' * 40
FEATURE = 'refs/heads/design/mechanical-r2'
LAB_URL = 'https://github.com/pwdel/autonomous-crawler-lab'


class PublicationTests(unittest.TestCase):
    def test_only_fixed_feature_branch_and_operations(self):
        for branch in ('refs/heads/main', 'refs/heads/design/another', 'refs/tags/design/mechanical-r2'):
            with self.subTest(branch=branch), self.assertRaisesRegex(ValueError, 'feature branch'):
                publication.Request('import', branch, A)
        with self.assertRaisesRegex(ValueError, 'operation'):
            publication.Request('merge', FEATURE, A)

    def test_pin_and_checkpoint_input_grammar(self):
        for pin in ('a' * 39, 'a' * 41, 'A' * 40, 'main', A + '\n', '--help', A + '^'):
            with self.subTest(pin=pin):
                with self.assertRaisesRegex(ValueError, 'Lab commit'):
                    publication.Request('import', FEATURE, pin)
                with self.assertRaisesRegex(ValueError, 'outgoing commit'):
                    publication.Request('preserve-showcase', FEATURE, A, pin, 'review-01')
        for slug in ('', '../edition', 'UPPER', '-option', 'two/levels', 'x' * 81, 'edition\n'):
            with self.subTest(slug=slug), self.assertRaisesRegex(ValueError, 'checkpoint'):
                publication.Request('preserve-showcase', FEATURE, A, B, slug)
        with self.assertRaisesRegex(ValueError, 'preserve-showcase'):
            publication.Request('build', FEATURE, A, B, 'review-01')

    def test_push_requires_committed_request_exact_subject_and_feature_branch(self):
        row = {'operation': 'import', 'lab_commit': A}
        subject = 'Mechanical publication request: import ' + A
        for record, message in ((None, subject), (row, 'Ordinary maintenance'),
                                (row, subject + ' extra'), (row | {'lab_commit': B}, subject)):
            self.assertIsNone(publication.push_request(FEATURE, record, message))
        with self.assertRaisesRegex(ValueError, 'feature branch'):
            publication.push_request('refs/heads/main', row, subject)
        with self.assertRaisesRegex(ValueError, 'request fields'):
            publication.push_request(FEATURE, row | {'command': 'arbitrary'}, subject)
        self.assertEqual(publication.push_request(FEATURE, row, subject),
                         publication.Request('import', FEATURE, A))
        record = {'operation': 'preserve-showcase', 'lab_commit': A,
                  'outgoing_commit': B, 'checkpoint_id': 'review-01'}
        self.assertIsNone(publication.push_request(FEATURE, record, subject))
        self.assertEqual(publication.push_request(
            FEATURE, record, f'Mechanical publication request: preserve-showcase {A} {B} review-01'),
            publication.Request('preserve-showcase', FEATURE, A, B, 'review-01'))

    def test_build_pin_must_match_selected_lab_repository_and_commit(self):
        with tempfile.TemporaryDirectory() as directory:
            docs = Path(directory)
            (docs / 'research').mkdir()
            selected = docs / 'research/lab-import.json'
            request = publication.Request('build', FEATURE, A)
            for record in ({'repository': LAB_URL, 'commit': B},
                           {'repository': LAB_URL + '-other', 'commit': A}):
                selected.write_text(json.dumps(record))
                with self.assertRaisesRegex(ValueError, 'Docs-selected Lab pin'):
                    publication.check_selected_pin(docs, request)
            selected.write_text(json.dumps({'repository': LAB_URL, 'commit': A}))
            publication.check_selected_pin(docs, request)

    def test_ancestor_check_requires_a_published_commit_object(self):
        with tempfile.TemporaryDirectory() as directory:
            lab = Path(directory)
            def git(*args):
                return subprocess.check_output([publication.GIT, '-C', str(lab), *args],
                                               text=True, stderr=subprocess.STDOUT).strip()
            git('init', '-q')
            git('config', 'user.name', 'Fixture')
            git('config', 'user.email', 'fixture@example.invalid')
            (lab / 'fixture').write_text('public')
            git('add', 'fixture')
            git('commit', '-qm', 'Public')
            published = git('rev-parse', 'HEAD')
            git('update-ref', 'refs/remotes/origin/main', published)
            git('commit', '--allow-empty', '-qm', 'Unpublished')
            publication.require_published(lab, published, 'Lab')
            for bad in (git('rev-parse', 'HEAD'), git('rev-parse', 'HEAD^{tree}'), A):
                with self.subTest(commit=bad), self.assertRaisesRegex(ValueError, 'published origin/main'):
                    publication.require_published(lab, bad, 'Lab')

    def test_allowlists_reject_source_and_unexpected_outputs(self):
        page = 'engineering/mechanical-r2/index.html'
        slug = 'review-01'
        archive = f'showcase/archive/{slug}/archive-manifest.json'
        for operation, allowed, blocked in (
            ('import', {'research/registry.json', 'research/notebooks/mechanics.md'},
             {'research/hierarchy.json', page}),
            ('build', {page, 'history/stages/mechanics.html', 'experiments/assets/mission-plot.png'},
             {'research/registry.json', 'engineering/mechanical-r2/large.step', archive,
              'research/notebooks/mechanics.md', 'history/stages/tool.py'}),
            ('preserve-showcase', {archive, f'showcase/archive/{slug}/history/sources/scripts/render.py'},
             {'showcase/archive/previous/index.html', page}),
        ):
            outgoing = (B, slug) if operation == 'preserve-showcase' else ()
            request = publication.Request(operation, FEATURE, A, *outgoing)
            allowed_paths = {page} if operation == 'build' else allowed
            publication.check_changes(request, allowed, allowed_paths)
            for path in blocked | {'scripts/build_research.py', '_site/index.html',
                                   '_sources/lab/data', 'node_modules/pkg/index.js'}:
                with self.subTest(operation=operation, path=path), self.assertRaisesRegex(ValueError, 'Unexpected'):
                    publication.check_changes(request, {path}, allowed_paths)

    def test_only_committed_push_request_is_used(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run([publication.GIT, 'init', '-q'], cwd=root, check=True)
            git = lambda *args: publication.git(root, *args)
            git('config', 'user.name', 'Fixture')
            git('config', 'user.email', 'fixture@example.invalid')
            git('commit', '--allow-empty', '-qm', 'Base')
            request = root / publication.REQUEST_PATH
            request.parent.mkdir()
            request.write_text(json.dumps({'operation': 'import', 'lab_commit': A}))
            subject = 'Mechanical publication request: import ' + A
            event = root / 'event.json'

            def env():
                head = git('rev-parse', 'HEAD').decode().strip()
                event.write_text(json.dumps({'ref': FEATURE,
                                            'head_commit': {'id': head, 'message': subject}}))
                return {'GITHUB_REF': FEATURE, 'GITHUB_SHA': head, 'GITHUB_EVENT_NAME': 'push',
                        'GITHUB_EVENT_PATH': str(event)}

            self.assertIsNone(publication.request_from_environment(root, env()))
            git('add', publication.REQUEST_PATH)
            git('commit', '-qm', subject)
            request.write_text(json.dumps({'operation': 'build', 'lab_commit': B}))
            self.assertEqual(publication.request_from_environment(root, env()),
                             publication.Request('import', FEATURE, A))

            git('commit', '--allow-empty', '-qm', 'A different subject')
            self.assertIsNone(publication.request_from_environment(root, env()))

    def test_archive_inventory_checks_original_and_replay_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            request = publication.Request('preserve-showcase', FEATURE, A, B, 'review-01')
            prefix = 'showcase/archive/review-01/'
            source = b'<main>outgoing</main>'
            replay = b'<main>frozen replay</main>'

            def asset(path, content):
                path = prefix + path
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
                return {'path': path, 'sha256': hashlib.sha256(content).hexdigest()}

            archive = asset('index.html', replay)
            original = asset('source-bytes/index.html.txt', source)
            local_home = asset('original-homepage.html.txt', source)
            row = {'source_path': 'index.html', 'archive': archive,
                   'original': original, 'source_sha256': original['sha256']}
            manifest = root / (prefix + 'archive-manifest.json')
            manifest.write_text(json.dumps({'repository': 'https://github.com/pwdel/autonomous-crawler-docs',
                                            'commit': B, 'files': [row]}))
            self.assertEqual(publication.archive_inventory(root, request),
                             {archive['path'], original['path'], local_home['path'],
                              prefix + 'archive-manifest.json'})
            (root / archive['path']).write_bytes(b'drift')
            with self.assertRaisesRegex(ValueError, 'Archived asset hash mismatch'):
                publication.archive_inventory(root, request)
            asset('index.html', replay)
            (root / local_home['path']).write_bytes(b'drift')
            with self.assertRaisesRegex(ValueError, 'original homepage'):
                publication.archive_inventory(root, request)

    def test_stage_is_idempotent_for_generated_deletions_and_rejects_source_writes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run([publication.GIT, 'init', '-q'], cwd=root, check=True)
            git = lambda *args: publication.git(root, *args)
            git('config', 'user.name', 'Fixture')
            git('config', 'user.email', 'fixture@example.invalid')
            generated = root / 'history/stages/mechanics.html'
            generated.parent.mkdir(parents=True)
            generated.write_text('generated')
            git('add', '.')
            git('commit', '-qm', 'Base')
            generated.unlink()
            request = publication.Request('build', FEATURE, A)
            expected = {'history/stages/mechanics.html'}
            self.assertEqual(publication.stage_changes(root, request, set()), expected)
            self.assertEqual(publication.stage_changes(root, request, set()), expected)
            (root / 'scripts').mkdir()
            (root / 'scripts/new.py').write_text('unexpected')
            with self.assertRaisesRegex(ValueError, 'Unexpected publication changes'):
                publication.stage_changes(root, request, set())
            self.assertEqual(git('diff', '--cached', '--name-only').decode().splitlines(),
                             sorted(expected))

    def test_history_mirror_uses_existing_source_tree_layout(self):
        request = publication.Request('build', FEATURE, A)
        publication.check_changes(request, {'history/sources/docs/research/source.md'}, set())
        for path in ('history/sources/scripts/sync_research.py', 'history/sources/results/new-native.step'):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, 'Unexpected'):
                publication.check_changes(request, {path}, set())

    def test_push_skips_noop_and_refuses_head_already_moved(self):
        root = Path('/docs')
        with patch.object(publication, 'git', return_value=f'{B}\t{FEATURE}\n'.encode()), \
             patch.object(publication, 'command') as run:
            with self.assertRaisesRegex(ValueError, 'feature branch moved'):
                publication.push_changes(root, A, 'c' * 40)
            run.assert_not_called()
        with patch.object(publication, 'git', return_value=f'{A}\t{FEATURE}\n'.encode()), \
             patch.object(publication, 'command') as run:
            self.assertEqual(publication.push_changes(root, A, A), 'unchanged')
            run.assert_not_called()

    def test_push_compare_and_swap_requires_current_tip_and_descendant(self):
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            docs, remote = temporary / 'docs', temporary / 'remote.git'
            publication.git(temporary, 'init', '-q', str(docs))
            publication.git(temporary, 'init', '-q', '--bare', str(remote))

            def docs_git(*args):
                return publication.git(docs, *args).decode().strip()

            def remote_git(*args):
                return publication.git(remote, *args).decode().strip()

            docs_git('config', 'user.name', 'Fixture')
            docs_git('config', 'user.email', 'fixture@example.invalid')
            docs_git('remote', 'add', 'origin', str(remote))
            docs_git('commit', '--allow-empty', '-qm', 'Ancestor')
            ancestor = docs_git('rev-parse', 'HEAD')
            docs_git('commit', '--allow-empty', '-qm', 'Expected feature tip')
            expected = docs_git('rev-parse', 'HEAD')
            docs_git('commit', '--allow-empty', '-qm', 'Generated candidate')
            candidate = docs_git('rev-parse', 'HEAD')
            advanced = docs_git('commit-tree', 'HEAD^{tree}', '-p', expected, '-m', 'Concurrent advance')
            docs_git('push', 'origin', f'{expected}:{FEATURE}', f'{candidate}:refs/heads/fixture-candidate',
                     f'{advanced}:refs/heads/fixture-advance')

            read_remote_head = publication.read_remote_head
            for label, moved, verification in (('rewind', ancestor, None), ('delete', None, None),
                                                ('advance', advanced, None),
                                                ('advance to candidate', candidate, None),
                                                ('candidate then unrelated', candidate, advanced)):
                with self.subTest(race=label):
                    remote_git('update-ref', FEATURE, expected)

                    probes = 0

                    def move_after_probe(root):
                        nonlocal probes
                        probes += 1
                        if probes == 2 and verification:
                            remote_git('update-ref', FEATURE, verification)
                        observed = read_remote_head(root)
                        if observed == expected:
                            if moved is None:
                                remote_git('update-ref', '-d', FEATURE)
                            else:
                                remote_git('update-ref', FEATURE, moved)
                        return observed

                    with patch.object(publication, 'read_remote_head', side_effect=move_after_probe):
                        if moved == candidate and verification is None:
                            self.assertEqual(publication.push_changes(docs, expected, candidate),
                                             'already-present')
                        else:
                            with self.assertRaises((ValueError, subprocess.CalledProcessError)):
                                publication.push_changes(docs, expected, candidate)

                    if moved is None:
                        self.assertEqual(docs_git('ls-remote', 'origin', FEATURE), '')
                    else:
                        self.assertEqual(remote_git('rev-parse', FEATURE), verification or moved)

            remote_git('update-ref', FEATURE, expected)
            with self.assertRaisesRegex(ValueError, 'descend'):
                publication.push_changes(docs, expected, ancestor)
            self.assertEqual(remote_git('rev-parse', FEATURE), expected)
            self.assertEqual(publication.push_changes(docs, expected, candidate), 'pushed')
            self.assertEqual(remote_git('rev-parse', FEATURE), candidate)
            self.assertEqual(publication.push_changes(docs, expected, candidate), 'already-present')

    def test_build_order_stages_pages_before_registration_checks_and_packages_a_commit(self):
        docs = Path('/docs')
        lab = Path('/lab')
        status = Path('/status')
        request = publication.Request('build', FEATURE, A)
        steps = []
        with patch.object(publication, 'command', side_effect=lambda root, *args, **kw: steps.append(args)), \
             patch.object(publication, 'stage_changes', side_effect=lambda *args: steps.append(('stage',))), \
             patch.object(publication, 'check_plan', side_effect=lambda *args: steps.append(('plan',))), \
             patch.object(publication, 'commit_changes', side_effect=lambda *args: steps.append(('commit',)) or B), \
             patch.object(publication, 'status_record', side_effect=lambda *args: steps.append(('record',)) or {}), \
             patch.object(publication, 'push_changes', side_effect=lambda *args: steps.append(('push',)) or 'pushed'), \
             patch.object(publication, 'write_status', side_effect=lambda path, record: steps.append(
                 ('status', record['push_outcome']))):
            publication.prepare(docs, lab, request, A, status, {'engineering/mechanical-r2/index.html'})
        python = sys.executable
        self.assertEqual(steps, [
            (python, 'scripts/build_mechanical_r2.py', '--lab', '/lab', '--source', A),
            ('stage',),
            ('plan',),
            (python, 'scripts/build_reports.py', '--lab', '/lab'),
            ('stage',),
            (python, 'scripts/sync_research.py', '--lab', '/lab', '--check'),
            (python, 'scripts/build_research.py', '--check'),
            (python, 'scripts/check_research.py', '--source-repo', LAB_URL + '=/lab'),
            (python, '-m', 'unittest', 'discover', '-s', 'tests', '-v'),
            (python, '-m', 'unittest', 'discover', '-s', 'engineering/tests', '-v'),
            ('npm', 'ci', '--ignore-scripts'),
            ('npm', 'test'),
            ('commit',),
            (python, 'scripts/package_pages.py', '--output', '_site', '--source', B),
            ('record',),
            ('status', 'unconfirmed'),
            ('push',),
            ('status', 'pushed'),
        ])

    def test_import_only_syncs_and_archive_uses_exact_interactive_args(self):
        docs = Path('/docs')
        lab = Path('/lab')
        status = Path('/status')
        for operation, extras, expected in (
            ('import', (), ('scripts/sync_research.py', '--lab', '/lab')),
            ('preserve-showcase', (B, 'review-01'),
             ('scripts/archive_showcase_v2.py', '--root', '.', '--commit', B, '--id', 'review-01', '--interactive')),
        ):
            request = publication.Request(operation, FEATURE, A, *extras)
            with self.subTest(operation=operation), patch.object(publication, 'command') as run, \
                 patch.object(publication, 'check_plan') as plan, \
                 patch.object(publication, 'archive_inventory', return_value=set()), \
                 patch.object(publication, 'commit_changes', return_value=B), \
                 patch.object(publication, 'status_record', return_value={}), \
                 patch.object(publication, 'push_changes', return_value='pushed'), \
                 patch.object(publication, 'write_status'):
                publication.prepare(docs, lab, request, A, status, set())
                self.assertEqual(run.call_count, 1)
                self.assertEqual(run.call_args.args, (docs, sys.executable, *expected))
                self.assertEqual(plan.call_count, int(operation == 'preserve-showcase'))


if __name__ == '__main__':
    unittest.main()
