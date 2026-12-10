#!/usr/bin/env python3
"""Build the installed-compatible research snapshot on an admitted hosted runner."""
import argparse
import contextlib
import copy
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SERVER_COMMIT = '02b5615dd5a9b5e181ea76ae46ea96776fe7f484'
SERVER_REPO = 'https://github.com/autonomousrover/research-mcp'
LEGACY_DOCS = 'https://github.com/pwdel/autonomous-crawler-docs'
LEGACY_LAB = 'https://github.com/pwdel/autonomous-crawler-lab'
TRANSPORT = {
    'docs': 'https://github.com/autonomousrover/autonomous-crawler-docs',
    'lab': 'https://github.com/autonomousrover/autonomous-crawler-lab',
    'workflow': 'https://github.com/autonomousrover/vehicle-research-plugins',
}
LAUNCHER = Path('tools/pages-dispatch-v0.8.0/scripts/job_dispatch.py')
LAUNCHER_SHA256 = '517c65631de83c6cda2888d627b73a36398658af0cdf1cd1ef61271d9ef1f604'
POLICY = Path('configs/pages-dispatch-policy.json')
MAX_JSON_BYTES = 256 * 1024 * 1024
MAX_GZIP_BYTES = 16 * 1024 * 1024


def require_sha(value):
    if not isinstance(value, str) or not re.fullmatch('[a-f0-9]{40}', value):
        raise ValueError('Expected a full Git commit SHA')
    return value


def migration_project(base, imported):
    if imported.get('repository') != LEGACY_LAB:
        raise ValueError('Lab import identity differs from the preserved historical identity')
    require_sha(imported['commit'])
    value = copy.deepcopy(base)
    if value['sources']['docs']['repository'] != LEGACY_DOCS:
        raise ValueError('Docs evidence identity differs from the preserved historical identity')
    if value['sources']['lab']['repository'] != LEGACY_LAB:
        raise ValueError('Lab evidence identity differs from the preserved historical identity')
    value['sources']['workflow']['repository'] = TRANSPORT['workflow']
    value['sources']['docs']['ref'] = 'origin/main'
    value['sources']['lab']['ref'] = 'published'
    value['sources']['workflow']['ref'] = 'origin/main'
    value['transport_repositories'] = copy.deepcopy(TRANSPORT)
    value['identity_policy'] = ('Historical docs/lab evidence identities and imported bytes remain unchanged; '
        'source transport uses the transferred autonomousrover repositories. GitHub repository redirects resolve legacy citations.')
    return value


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def run(cwd, *args, env=None):
    print('+', *map(str, args), flush=True)
    subprocess.run(list(map(str, args)), cwd=cwd, env=env, check=True)


def git(cwd, *args):
    return subprocess.check_output(['git', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', *args], cwd=cwd, text=True).strip()


def clone(parent, name, url, ref, identity=None):
    target = parent / name
    run(parent, 'git', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', 'clone', '--quiet', '--no-checkout', url, target)
    run(target, 'git', 'checkout', '--quiet', '--detach', ref)
    if identity:
        run(target, 'git', 'remote', 'set-url', 'origin', identity)
    return target


def source_checks(paths):
    docs, lab = paths['docs'], paths['lab']
    maps = [f'{LEGACY_DOCS}={docs}', f'{TRANSPORT["docs"]}={docs}',
            f'{LEGACY_LAB}={lab}', f'{TRANSPORT["lab"]}={lab}']
    for alias in ('docs', 'lab'):
        repo = paths[alias]
        args = [sys.executable, 'scripts/check_research.py']
        for item in maps:
            args.extend(['--source-repo', item])
        run(repo, *args)
        cli = repo / 'tools/research-workflow/scripts/research.py'
        run(repo, sys.executable, cli, '--root', repo, 'validate')
        run(repo, sys.executable, cli, '--root', repo, 'visual-audit')
    run(docs, sys.executable, 'scripts/sync_research.py', '--lab', lab, '--check')
    run(docs, sys.executable, 'tools/engineering-story/scripts/milestones.py', '--root', docs, 'validate')
    run(paths['workflow'], sys.executable, 'scripts/check_marketplace.py')


def regression(candidate, server, paths, docs_sha, imported, report):
    sys.path.insert(0, str(server / 'src'))
    from research_mcp.catalog import load_catalog, check_sources
    from research_mcp.search import search, fetch
    value = load_catalog(candidate)
    fresh = check_sources(value, paths)
    if not fresh['fresh']:
        raise ValueError('Catalog freshness failed: ' + str(fresh['issues']))
    if value['sources']['docs']['commit'] != docs_sha or value['lab_import'] != imported:
        raise ValueError('Catalog differs from the exact published docs/import snapshot')
    registry = json.loads(value['registry_text'])
    if {n['id'] for n in registry['nodes']} != {r['stage_id'] for r in value['records']}:
        raise ValueError('Combined-registry stage coverage differs')
    positive = search(value, 'Pi battery', 'simulation', 'completed', 10)
    if not positive['total_matches']:
        raise ValueError('Known Pi/battery regression has no simulation result')
    positive_fetch = fetch(value, 'crawler:stage:pi-battery-mission-041')
    if positive_fetch['source']['commit'] != docs_sha or positive_fetch['metadata']['evidence_kind'] != 'simulation':
        raise ValueError('Positive record lost its source/evidence boundary')
    negative = search(value, 'zxqvnonexistentmigration987654321', limit=10)
    if negative['total_matches']:
        raise ValueError('Distinctive negative regression unexpectedly matched')
    superseded = fetch(value, 'crawler:stage:junction-carrier-046-run-04')
    if superseded['metadata']['status'] != 'superseded':
        raise ValueError('Superseded run status lost')
    filtered = search(value, 'junction carrier run 04', status='completed', limit=50)
    if any(row['id'] == superseded['id'] for row in filtered['results']):
        raise ValueError('Completed filter includes the superseded run')
    field = search(value, 'Pi battery', evidence_kind='field', limit=10)
    if any(row['evidence_kind'] != 'field' for row in field['results']):
        raise ValueError('Field filter upgraded non-field evidence')
    try:
        fetch(value, 'crawler:stage:nonexistent-migration-record')
    except ValueError:
        pass
    else:
        raise ValueError('Unknown ID did not fail')
    new_record = fetch(value, 'crawler:stage:mechanical-r2-publication-v1')
    if new_record['source']['commit'] != docs_sha:
        raise ValueError('New publication record does not cite the selected Docs source')
    report.update(new_record=new_record['id'], payload_sha256=value['payload_sha256'], sources=value['sources'],
        exporter_version=value['exporter_version'], records=len(value['records']),
        documents=len(value['documents']), external=len(value['external']), edges=len(value['edges']),
        source_freshness=fresh, exact_import_preserved=True, record_ids_deduplicated=True,
        positive_record=positive_fetch['id'], negative_matches=0, superseded_preserved=superseded['id'],
        status_and_evidence_filters=True, unknown_id_error=True,
        refreshed_record_source=positive_fetch['source'])


def checkout_measurements(path):
    allocated = int(subprocess.check_output(['du', '-sk', str(path)], text=True).split()[0]) * 1024
    return {'path': str(path), 'allocated_bytes': allocated, 'filesystem_free_bytes': shutil.disk_usage(path).free}


def hydrate(evidence, docs_sha):
    # These explicitly recorded committed input stores live in the checkout's
    # ignored _sources subtree, matching the existing Pages hydration workflow.
    sources = ROOT / '_sources/mcp-catalog'
    sources.mkdir(parents=True, exist_ok=False)
    report = {'status': 'hydrating', 'server_commit': SERVER_COMMIT,
        'github_run_id': os.environ['GITHUB_RUN_ID'], 'github_run_attempt': os.environ['GITHUB_RUN_ATTEMPT'],
        'transport_repositories': TRANSPORT, 'python_version': sys.version,
        'durable_inputs': {'root': str(sources), 'filesystem_free_before': shutil.disk_usage(sources).free,
                           'checkouts': {}}, 'selected_docs_commit': docs_sha}
    report_path = evidence / 'refresh-report.json'
    write_json(report_path, report)
    def remember(alias, path, transport):
        report['durable_inputs']['checkouts'][alias] = checkout_measurements(path) | {
            'commit': git(path, 'rev-parse', 'HEAD'), 'transport_repository': transport,
            'evidence_identity': git(path, 'remote', 'get-url', 'origin')}
        write_json(report_path, report)
    try:
        docs = clone(sources, 'docs', TRANSPORT['docs'], docs_sha, LEGACY_DOCS)
        remember('docs', docs, TRANSPORT['docs'])
        if git(docs, 'rev-parse', 'origin/main') != docs_sha:
            raise ValueError('Published docs main changed before catalog export')
        import_bytes = (docs / 'research/lab-import.json').read_bytes()
        imported = json.loads(import_bytes)
        project = migration_project(json.loads((HERE / 'project.json').read_text()), imported)
        write_json(evidence / 'refresh-project.json', project)
        lab = clone(sources, 'lab', TRANSPORT['lab'], imported['commit'], LEGACY_LAB)
        remember('lab', lab, TRANSPORT['lab'])
        workflow = clone(sources, 'workflow', TRANSPORT['workflow'], 'origin/main')
        remember('workflow', workflow, TRANSPORT['workflow'])
        server = clone(sources, 'server', SERVER_REPO, SERVER_COMMIT)
        remember('server', server, SERVER_REPO)
        if git(server, 'rev-parse', 'origin/main') != SERVER_COMMIT:
            raise ValueError('Published server main differs from the selected runtime pin; review before upgrade')
        report.update(lab_import_sha256=hashlib.sha256(import_bytes).hexdigest(), lab_import_commit=imported['commit'],
            workflow_commit=git(workflow, 'rev-parse', 'HEAD'), status='hydrated-inputs')
        report['durable_inputs']['total_allocated_bytes'] = checkout_measurements(sources)['allocated_bytes']
        report['durable_inputs']['filesystem_free_after'] = shutil.disk_usage(sources).free
    except Exception as error:
        report.update(status='failed', error=str(error))
        raise
    finally:
        write_json(report_path, report)


def work(evidence, docs_sha):
    report_path = evidence / 'refresh-report.json'
    report = json.loads(report_path.read_text())
    if report['status'] != 'hydrated-inputs' or report['selected_docs_commit'] != docs_sha:
        raise ValueError('Catalog requires the exact completed source hydration checkpoint')
    checkout_records = report['durable_inputs']['checkouts']
    all_paths = {alias: Path(row['path']) for alias, row in checkout_records.items()}
    for alias, path in all_paths.items():
        if git(path, 'rev-parse', 'HEAD') != checkout_records[alias]['commit']:
            raise ValueError('Hydrated source changed before export: ' + alias)
    paths = {alias: all_paths[alias] for alias in ('docs', 'lab', 'workflow')}
    server, docs = all_paths['server'], paths['docs']
    imported = json.loads((docs / 'research/lab-import.json').read_text())
    if sha256(docs / 'research/lab-import.json') != report['lab_import_sha256']:
        raise ValueError('Published Lab import changed after hydration')
    report.update(status='validating', source_checks='running')
    write_json(report_path, report)
    try:
        source_checks(paths)
        report['source_checks'] = 'passed: docs/lab Git-object audits, graph, visual policy, exact lab import, hierarchy, marketplace'
        write_json(report_path, report)
        environment = dict(os.environ, PYTHONPATH=str(server / 'src'), PYTHONDONTWRITEBYTECODE='1')
        common = [sys.executable, '-B', '-m', 'research_mcp', 'build', '--project', evidence / 'refresh-project.json']
        for alias, path in paths.items():
            common.extend(['--repo', f'{alias}={path}'])
        # Full candidate and repeated exports stay inside the dispatcher's owned,
        # measured scratch; only the bounded gzip and receipts survive outside it.
        scratch = Path(os.environ['TMPDIR']).resolve(strict=True)
        candidate, repeated = scratch / 'research.json', scratch / 'research.repeat.json'
        run(server, *common, '--output', candidate, env=environment)
        run(server, *common, '--output', repeated, env=environment)
        first_hash = sha256(candidate)
        if first_hash != sha256(repeated):
            raise ValueError('Repeated catalog export is not byte deterministic')
        repeated.unlink()
        regression(candidate, server, paths, docs_sha, imported, report)
        if candidate.stat().st_size > MAX_JSON_BYTES:
            raise ValueError('Catalog exceeds bounded installation size; preserve prior installation')
        compressed = evidence / 'research.json.gz'
        with candidate.open('rb') as src, compressed.open('wb') as dst:
            with gzip.GzipFile(filename='', fileobj=dst, mode='wb', mtime=0) as zipped:
                shutil.copyfileobj(src, zipped, length=1024 * 1024)
        if compressed.stat().st_size > MAX_GZIP_BYTES:
            raise ValueError('Compressed catalog exceeds bounded small-transfer size; preserve prior installation')
        report.update(file_sha256=first_hash, bytes=candidate.stat().st_size,
            gzip_sha256=sha256(compressed), gzip_bytes=compressed.stat().st_size,
            deterministic_repeated_export_bytes=True, status='validated-export')
    except Exception as error:
        report.update(status='failed', error=str(error))
        raise
    finally:
        report['durable_inputs']['filesystem_free_after_export'] = shutil.disk_usage(docs).free
        write_json(report_path, report)


def orchestrate(docs_sha):
    if os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('RUNNER_OS') != 'Linux':
        raise ValueError('This export is restricted to the declared Linux GitHub-hosted workflow')
    if require_sha(os.environ['GITHUB_SHA']) != docs_sha or os.environ.get('GITHUB_REF') != 'refs/heads/main':
        raise ValueError('Manual export must target the exact current published main revision')
    if sha256(ROOT / LAUNCHER) != LAUNCHER_SHA256:
        raise ValueError('Vendored job-dispatch hash mismatch')
    evidence = Path(os.environ['RUNNER_TEMP']).resolve() / 'mcp-catalog-evidence'
    evidence.mkdir(exist_ok=False)
    sys.path.insert(0, str((ROOT / LAUNCHER).parent))
    from job_dispatch import main as dispatch
    options = ['--workspace', str(ROOT), '--policy', str(ROOT / POLICY)]
    for phase in ('hydrate', 'export'):
        for stage, args in [('admission', ['check', *options]), ('terminal', ['run', *options,
            '--job-id', f'mcp-catalog-{os.environ["GITHUB_RUN_ID"]}-{os.environ["GITHUB_RUN_ATTEMPT"]}-{phase}',
            '--', sys.executable, '-B', str(HERE / 'export.py'), '_phase', phase, str(evidence), docs_sha])]:
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = dispatch(args)
            result = json.loads(output.getvalue())
            result['launcher_exit'] = code
            write_json(evidence / f'{phase}-{stage}.json', result)
            if result.get('checkpoint'):
                checkpoint = Path(result['checkpoint'])
                for source, name in [(checkpoint, f'{phase}-checkpoint.json'),
                                     (checkpoint.with_name('output.log'), f'{phase}-output.log')]:
                    if source.is_file():
                        shutil.copyfile(source, evidence / name)
            if code or result['status'] not in {'ready', 'succeeded'}:
                log = evidence / f'{phase}-output.log'
                if log.exists():
                    print(log.read_text(errors='replace')[-16000:])
                raise RuntimeError(f'Catalog {phase} {stage} failed; inspect retained receipts: {result}')
    print(json.dumps(json.loads((evidence / 'refresh-report.json').read_text()), sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['run', '_phase'])
    parser.add_argument('args', nargs='+')
    args = parser.parse_args()
    if args.mode == 'run':
        orchestrate(require_sha(args.args[0]))
    else:
        phase, evidence, docs_sha = args.args
        {'hydrate': hydrate, 'export': work}[phase](Path(evidence), require_sha(docs_sha))

if __name__ == '__main__':
    main()
