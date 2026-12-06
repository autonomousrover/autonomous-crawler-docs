#!/usr/bin/env python3
"""Prepare Mechanical R2 commits on the fixed hosted Docs feature branch."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BRANCH = 'refs/heads/design/mechanical-r2'
PUBLISHED = 'refs/remotes/origin/main'
DOCS_REPOSITORY = 'pwdel/autonomous-crawler-docs'
LAB_REPOSITORY = 'pwdel/autonomous-crawler-lab'
LAB_URL = f'https://github.com/{LAB_REPOSITORY}'
LAB_DIRECTORY = Path('_sources/autonomous-crawler-lab')
REQUEST_PATH = '.github/mechanical-publication-request.json'
MARKER = 'Mechanical publication request: '
OPERATIONS = {'import', 'build', 'preserve-showcase'}
PIN = re.compile(r'[a-f0-9]{40}')
SLUG = re.compile(r'[a-z][a-z0-9-]{0,79}')
GIT = '/Library/Developer/CommandLineTools/usr/bin/git'
if not Path(GIT).is_file():
    GIT = 'git'


def require_branch(ref):
    if ref != BRANCH:
        raise ValueError('Use the Mechanical R2 feature branch')


@dataclass(frozen=True)
class Request:
    operation: str
    ref: str
    lab_commit: str
    outgoing_commit: str = ''
    checkpoint_id: str = ''

    def __post_init__(self):
        require_branch(self.ref)
        if self.operation not in OPERATIONS:
            raise ValueError('Unknown publication operation')
        if not PIN.fullmatch(self.lab_commit):
            raise ValueError('Lab commit requires a lowercase, full 40-character SHA')
        if self.operation == 'preserve-showcase':
            if not PIN.fullmatch(self.outgoing_commit):
                raise ValueError('The outgoing commit requires a lowercase, full 40-character SHA')
            if not SLUG.fullmatch(self.checkpoint_id):
                raise ValueError('Invalid showcase checkpoint ID')
        elif self.outgoing_commit or self.checkpoint_id:
            raise ValueError('Outgoing commit and checkpoint ID only apply to preserve-showcase')

    @property
    def subject(self):
        fields = (self.operation, self.lab_commit, self.outgoing_commit, self.checkpoint_id)
        return MARKER + ' '.join(field for field in fields if field)


def push_request(ref, record, subject):
    require_branch(ref)
    if record is None:
        return None
    keys = {'operation', 'lab_commit', 'outgoing_commit', 'checkpoint_id'}
    if (not isinstance(record, dict) or set(record) - keys
            or not {'operation', 'lab_commit'} <= set(record)
            or not all(isinstance(value, str) for value in record.values())):
        raise ValueError('Invalid publication request fields')
    request = Request(ref=ref, **record)
    return request if subject == request.subject else None


def command(root, *args, capture=False, input_bytes=None, env=None):
    print(f'Running {args[0]} {args[1] if len(args) > 1 else ""}', flush=True)
    return subprocess.run(args, cwd=root, check=True, capture_output=capture, input=input_bytes, env=env)


def git(root, *args, input_bytes=None):
    return subprocess.run([GIT, '--no-optional-locks', '--literal-pathspecs', *args],
                          cwd=root, input=input_bytes, capture_output=True, check=True).stdout


def read_json(root, relative):
    return json.loads((root / relative).read_bytes())


def sha_output(root, *args):
    return git(root, *args).decode().strip()


def request_from_environment(root, env):
    ref = env['GITHUB_REF']
    require_branch(ref)
    expected = env['GITHUB_SHA']
    if not PIN.fullmatch(expected) or sha_output(root, 'rev-parse', 'HEAD') != expected:
        raise ValueError('Docs checkout does not match the triggering commit')
    event_name = env['GITHUB_EVENT_NAME']
    if event_name == 'workflow_dispatch':
        return Request(env['PUBLICATION_OPERATION'], ref, env['PUBLICATION_LAB_COMMIT'],
                       env.get('PUBLICATION_OUTGOING_COMMIT', ''), env.get('PUBLICATION_CHECKPOINT_ID', ''))
    if event_name == 'push':
        tree_entry = git(root, 'ls-tree', '-z', 'HEAD', '--', REQUEST_PATH)
        if not tree_entry:
            return None
        if not tree_entry.startswith(b'100644 blob '):
            raise ValueError('The publication request must be a regular committed JSON file')
        raw = git(root, 'show', f'HEAD:{REQUEST_PATH}')
        if len(raw) > 1024:
            raise ValueError('Publication request JSON exceeds 1 KiB')
        record = json.loads(raw)
        if record is None:
            raise ValueError('Invalid publication request fields')
        event = json.loads(Path(env['GITHUB_EVENT_PATH']).read_bytes())
        head = event['head_commit']
        if event['ref'] != ref or head['id'] != expected:
            raise ValueError('Push payload does not match the triggering checkout')
        subject = git(root, 'show', '-s', '--format=%s', 'HEAD').decode().removesuffix('\n')
        if subject != head['message'].split('\n', 1)[0]:
            return None
        return push_request(ref, record, subject)
    raise ValueError('Use workflow dispatch or a committed Mechanical R2 push request')


def require_published(root, commit, name):
    try:
        kind = sha_output(root, 'cat-file', '-t', commit)
        status = subprocess.run([GIT, 'merge-base', '--is-ancestor', commit, PUBLISHED], cwd=root,
                                capture_output=True).returncode if kind == 'commit' else 1
    except subprocess.CalledProcessError:
        status = 1
    if status:
        raise ValueError(f'{name} commit must be an ancestor of its published origin/main')


def check_selected_pin(root, request):
    selected = read_json(root, 'research/lab-import.json')
    if (selected.get('repository') != LAB_URL or not PIN.fullmatch(selected.get('commit', ''))
            or (request.operation == 'build' and selected['commit'] != request.lab_commit)):
        raise ValueError('Docs-selected Lab pin must name the canonical repository and match the build input')


def require_checkout(root, repository):
    if Path(sha_output(root, 'rev-parse', '--show-toplevel')).resolve() != root:
        raise ValueError('Unexpected Git checkout root: ' + repository)
    url = sha_output(root, 'remote', 'get-url', 'origin').removesuffix('.git')
    if url != f'https://github.com/{repository}':
        raise ValueError('Unexpected Git origin: ' + repository)
    if sha_output(root, 'rev-parse', '--is-shallow-repository') != 'false':
        raise ValueError('Full Git history required: ' + repository)
    if git(root, 'status', '--porcelain=v1', '-z', '--untracked-files=all'):
        raise ValueError('Publication requires a clean checkout: ' + repository)


def read_remote_head(root):
    commit, _, ref = sha_output(root, 'ls-remote', '--exit-code', 'origin', BRANCH).partition('\t')
    if ref != BRANCH or not PIN.fullmatch(commit):
        raise ValueError('Expected a full remote feature branch commit')
    return commit


def require_remote_head(root, expected):
    if read_remote_head(root) != expected:
        raise ValueError('Docs feature branch moved; dispatch from its current head')


def check_plan(root, request):
    from publication_workflow import enforce, interactive_candidates, validate_declarations
    registry = read_json(root, 'research/registry.json')
    if request.operation == 'build':
        # The report builder calls the mutable publication gate. Ensure it has
        # no preservation to do before it touches the generated site.
        enforce(root, registry, check=True)
        return

    from prepare_experiment_publication import prepare
    config = read_json(root, 'research/publication-plan.json')
    deployed = config['confirmed_deployment']
    if (deployed['commit'], deployed['checkpoint_id']) != (request.outgoing_commit, request.checkpoint_id):
        raise ValueError('Outgoing commit and checkpoint must match the publication plan')
    baseline_pin = config['baseline_commit']
    if not PIN.fullmatch(baseline_pin):
        raise ValueError('Publication baseline requires a full commit')
    baseline = json.loads(git(root, 'show', f'{baseline_pin}:research/registry.json'))
    validate_declarations(interactive_candidates(registry['nodes'], baseline['nodes']),
                          config['publication_experiments'])
    proposal = {key: config[key] for key in ('publication_experiments', 'reviews', 'software_reconciled')}
    proposal['cards'] = read_json(root, 'research/showcase-selection.json')['cards']
    plan = prepare(root, proposal, root / 'tools/engineering-story/scripts/showcase.py',
                   deployed['commit'], deployed['evidence'], deployed['at'], deployed['checkpoint_id'])
    if (not plan['preservation_required'] or plan['checkpoint_id'] is not None
            or plan['blockers'] != ['preserve-current-confirmed']):
        raise ValueError('Publication plan does not authorize a new outgoing checkpoint')


def archive_inventory(root, request):
    root = root.resolve()
    prefix = f'showcase/archive/{request.checkpoint_id}/'
    manifest_path = prefix + 'archive-manifest.json'
    manifest = read_json(root, manifest_path)
    if (manifest['repository'] != f'https://github.com/{DOCS_REPOSITORY}'
            or manifest['commit'] != request.outgoing_commit):
        raise ValueError('Archived showcase source does not match the confirmed outgoing commit')
    original_home = prefix + 'original-homepage.html.txt'
    paths = {manifest_path, original_home}
    for row in manifest['files']:
        source = row['source_path']
        records = [(row['archive'], prefix + source)]
        if source.endswith('.html'):
            records.append((row['original'], prefix + 'source-bytes/' + source + '.txt'))
        for item, expected_path in records:
            if item['path'] != expected_path or expected_path in paths:
                raise ValueError('Invalid archive inventory path: ' + expected_path)
            target = root / expected_path
            if (not target.resolve().is_relative_to(root / prefix)
                    or target.is_symlink() or not target.is_file()):
                raise ValueError('Invalid archived asset: ' + expected_path)
            with target.open('rb') as stream:
                digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            if digest != item['sha256']:
                raise ValueError('Archived asset hash mismatch: ' + expected_path)
            paths.add(expected_path)
        if source.endswith('.html') and row['original']['sha256'] != row['source_sha256']:
            raise ValueError('Archived original does not match its source: ' + source)
        if not source.endswith('.html') and row['archive']['sha256'] != row['source_sha256']:
            raise ValueError('Archived asset does not match its source: ' + source)
    with (root / original_home).open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    if not any(row['source_path'] == 'index.html' and row['source_sha256'] == digest
               for row in manifest['files']):
        raise ValueError('Archived original homepage does not match its source')
    return paths


REPORTS = ('mechanics', 'drive-navigation', 'mission', 'energy-compute', 'electrical-pcb',
           'hardware-sources', 'power-architecture')
IMPORT_FILES = {'research/registry.json', 'research/lab-import.json', 'research/events.jsonl'}
SITE_FILES = {'history/.nojekyll', 'history/.research-generated', 'history/graph.json',
              'history/graph.mmd', 'history/index.html', 'history/graph.html',
              'systems/.engineering-story-generated', 'systems/generated-files.json', 'systems/graph.json',
              'showcase/demos/cad.js', 'showcase/graph.json', 'showcase/graph.mmd',
              'experiments/manifest.json'}
SITE_MANIFESTS = {f'engineering/{name}/publication-manifest.json'
                  for name in ('afton', 'afton72', 'pi-wake-battery', 'interconnect', 'mechanical-r2')}
RESERVED = {'.git', '.github', '_sources', '_site', 'node_modules', '', '.', '..'}
SOURCE_DIRECTORIES = {'scripts', 'tools', 'tests'}
HISTORY_MIRRORS = 'history/sources/'
MIRROR_SUFFIXES = {'.csv', '.jpg', '.json', '.md', '.png', '.svg'}
SITE_OUTPUT = re.compile(
    r'(?:history/stages/[a-z][a-z0-9-]*\.html'
    r'|engineering/mechanical-r2/(?:[a-z0-9-]+\.(?:js|css)|trials/[a-z0-9-]+\.(?:js|css)))')


def allowed_change(request, path, inventory):
    parts = path.split('/')
    if RESERVED.intersection(parts):
        return False
    if request.operation == 'preserve-showcase':
        return path.startswith(f'showcase/archive/{request.checkpoint_id}/') and path in inventory
    if SOURCE_DIRECTORIES.intersection(parts):
        return False
    if request.operation == 'import':
        return path in IMPORT_FILES or re.fullmatch(r'research/notebooks/[a-z][a-z0-9-]*\.md', path)
    if path.startswith('showcase/archive/'):
        return False
    if path.startswith(HISTORY_MIRRORS) and Path(path).suffix in MIRROR_SUFFIXES:
        return True
    if path in SITE_FILES or path in SITE_MANIFESTS or SITE_OUTPUT.fullmatch(path):
        return True
    if path in inventory and path.endswith('.html'):
        return True
    return (path in {f'docs/experiments/{slug}.md' for slug in REPORTS[:5]}
            or (path.startswith('experiments/assets/') and len(parts) == 3
                and path.endswith(('.png', '.svg'))
                and any(parts[-1].startswith(slug + '-') for slug in REPORTS[:5])))


def check_changes(request, paths, inventory):
    unexpected = sorted(path for path in paths if not allowed_change(request, path, inventory))
    if unexpected:
        raise ValueError('Unexpected publication changes: ' + ', '.join(unexpected))


def git_paths(root, *args):
    return {os.fsdecode(path) for path in git(root, *args).split(b'\0') if path}


def stage_changes(root, request, inventory):
    root = root.resolve()
    diff = ('diff', '--name-only', '--no-renames', '-z')
    worktree = git_paths(root, *diff) | git_paths(root, 'ls-files', '--others', '--exclude-standard', '-z')
    paths = worktree | git_paths(root, *diff, '--cached')
    check_changes(request, paths, inventory)
    for path in paths:
        target = root / path
        if target.is_symlink() or (target.exists() and (not target.is_file()
                                                        or not target.resolve().is_relative_to(root))):
            raise ValueError('Unexpected nonregular publication output: ' + path)
        if path.startswith(HISTORY_MIRRORS) and target.exists():
            source = root / path.removeprefix(HISTORY_MIRRORS)
            if (not source.is_file() or not source.resolve().is_relative_to(root)
                    or source.read_bytes() != target.read_bytes()):
                raise ValueError('Generated history mirror differs from its source: ' + path)
    if worktree:
        pathspec = b'\0'.join(os.fsencode(path) for path in sorted(worktree)) + b'\0'
        git(root, 'add', '-A', '--pathspec-from-file=-', '--pathspec-file-nul', input_bytes=pathspec)
    return paths


def commit_changes(root, request, inventory, expected):
    if sha_output(root, 'rev-parse', 'HEAD') != expected:
        raise ValueError('Docs checkout changed during preparation')
    paths = stage_changes(root, request, inventory)
    if request.operation == 'preserve-showcase' and paths != inventory:
        raise ValueError('Archive inventory does not match the files to commit')
    if not git(root, 'diff', '--cached', '--name-only', '-z'):
        return expected
    command(root, GIT, '-c', 'user.name=github-actions[bot]',
            '-c', 'user.email=41898282+github-actions[bot]@users.noreply.github.com',
            'commit', '-m', f'Prepare Mechanical R2 {request.operation}')
    return sha_output(root, 'rev-parse', 'HEAD')


def push_changes(root, expected, result):
    if not PIN.fullmatch(expected) or not PIN.fullmatch(result):
        raise ValueError('Branch update requires full Docs commit pins')
    if result == expected:
        require_remote_head(root, expected)
        return 'unchanged'

    # Prove append-only history independently. The exact-old lease then guards
    # the interval between our remote head check and the remote ref update.
    try:
        git(root, 'merge-base', '--is-ancestor', expected, result)
    except subprocess.CalledProcessError as error:
        raise ValueError('Candidate must descend from the checked Docs feature head') from error
    current = read_remote_head(root)
    if current == result:
        return 'already-present'
    if current != expected:
        raise ValueError('Docs feature branch moved; dispatch from its current head')
    update = command(root, GIT, 'push', '--porcelain',
                     f'--force-with-lease={BRANCH}:{expected}', '--no-follow-tags',
                     '--recurse-submodules=no', 'origin', f'{result}:{BRANCH}', capture=True)
    destination = f':{BRANCH}'.encode()
    flags = {fields[0] for line in update.stdout.splitlines() if len(fields := line.split(b'\t', 2)) == 3
             and fields[1].endswith(destination)}
    if flags == {b' '}:
        return 'pushed'
    # Git checks "up to date" before the lease. Verify the exact remote commit
    # again and report this outcome separately from a push by this run.
    if flags == {b'='}:
        require_remote_head(root, result)
        return 'already-present'
    raise ValueError('Unexpected Docs feature branch update status')


def status_record(root, request, base, result):
    data = {'operation': request.operation, 'lab_commit': request.lab_commit,
            'base_docs_commit': base, 'result_docs_commit': result, 'branch': BRANCH,
            'changed': base != result,
            'diff': sha_output(root, 'diff', '--shortstat', base, result)}
    if request.operation == 'preserve-showcase':
        data.update(outgoing_commit=request.outgoing_commit, checkpoint_id=request.checkpoint_id)
    if request.operation == 'build':
        manifest = read_json(root, '_site/assets/pages-transport-manifest.json')
        if manifest['source_commit'] != result:
            raise ValueError('Pages package manifest does not cite the candidate commit')
        data['package_counts'] = manifest['counts']
    return data


def write_status(status, data):
    temporary = status.with_suffix('.tmp')
    temporary.write_text(json.dumps(data, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    temporary.replace(status)


def prepare(root, lab, request, expected, status, inventory):
    python = sys.executable
    if request.operation == 'import':
        command(root, python, 'scripts/sync_research.py', '--lab', str(lab))
    elif request.operation == 'preserve-showcase':
        check_plan(root, request)
        command(root, python, 'scripts/archive_showcase_v2.py', '--root', '.',
                '--commit', request.outgoing_commit, '--id', request.checkpoint_id,
                '--interactive', capture=True)
        inventory = archive_inventory(root, request)
    else:
        command(root, python, 'scripts/build_mechanical_r2.py', '--lab', str(lab),
                '--source', request.lab_commit)
        stage_changes(root, request, inventory)
        check_plan(root, request)
        # build_reports invokes sync_research and build_research in order.
        command(root, python, 'scripts/build_reports.py', '--lab', str(lab))
        stage_changes(root, request, inventory)
        command(root, python, 'scripts/sync_research.py', '--lab', str(lab), '--check')
        command(root, python, 'scripts/build_research.py', '--check')
        command(root, python, 'scripts/check_research.py', '--source-repo', f'{LAB_URL}={lab}')
        command(root, python, '-m', 'unittest', 'discover', '-s', 'tests', '-v',
                env=os.environ | {'CRAWLER_LAB_REPO': str(lab)})
        command(root, python, '-m', 'unittest', 'discover', '-s', 'engineering/tests', '-v')
        command(root, 'npm', 'ci', '--ignore-scripts')
        command(root, 'npm', 'test')
    result = commit_changes(root, request, inventory, expected)
    if request.operation == 'build':
        command(root, python, 'scripts/package_pages.py', '--output', '_site', '--source', result)
    report = status_record(root, request, expected, result)
    print(f'Verified Docs candidate {result}', flush=True)
    write_status(status, report | {'push_outcome': 'unconfirmed'})
    outcome = push_changes(root, expected, result)
    print(f'Docs candidate {result} push outcome: {outcome}', flush=True)
    write_status(status, report | {'push_outcome': outcome})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('request', 'prepare'))
    args = parser.parse_args()
    env = os.environ
    if env.get('GITHUB_REPOSITORY') != DOCS_REPOSITORY:
        raise ValueError('Use the canonical Docs repository')
    request = request_from_environment(ROOT, env)
    if args.phase == 'request':
        with Path(env['GITHUB_OUTPUT']).open('a') as stream:
            stream.write(f'operation={request.operation if request else ""}\n')
        return
    if request is None:
        raise ValueError('No matching publication request')
    lab = ROOT / LAB_DIRECTORY
    expected = env['GITHUB_SHA']
    require_checkout(ROOT, DOCS_REPOSITORY)
    require_checkout(lab, LAB_REPOSITORY)
    require_remote_head(ROOT, expected)
    require_published(lab, request.lab_commit, 'Lab')
    check_selected_pin(ROOT, request)
    if request.operation == 'preserve-showcase':
        require_published(ROOT, request.outgoing_commit, 'Outgoing Docs')
    command(lab, GIT, 'checkout', '--detach', request.lab_commit)
    require_checkout(lab, LAB_REPOSITORY)
    inventory = set(read_json(ROOT, 'research/pages.json')['pages']) if request.operation == 'build' else set()
    prepare(ROOT, lab, request, expected, Path(env['RUNNER_TEMP']) / 'mechanical-publication-status.json',
            inventory)


if __name__ == '__main__':
    try:
        main()
    except subprocess.CalledProcessError as error:
        if error.stderr:
            print(os.fsdecode(error.stderr), file=sys.stderr)
        print(f'Publication preparation failed with exit code {error.returncode}', file=sys.stderr)
        sys.exit(1)
    except (KeyError, OSError, TypeError, ValueError) as error:
        print(f'Publication preparation refused: {error}', file=sys.stderr)
        sys.exit(1)
