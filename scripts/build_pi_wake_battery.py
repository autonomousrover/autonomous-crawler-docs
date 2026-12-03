#!/usr/bin/env python3
"""Publish the committed Pi-wake/battery study without touching other site editions.

python3 scripts/build_pi_wake_battery.py --lab PATH [--source FULL_COMMIT]

Reads immutable Git blobs from a clean lab. Original manufacturer HTML/PDF copies
remain at pinned GitHub URLs; compact audit metadata, original scalar summaries
and the display derivative are published. Exact raw traces/logs remain pinned in Git. The integration owner registers routes and decorates the HTML later.
"""
from __future__ import annotations

import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
import platform
import posixpath
import re
from urllib.parse import quote, unquote, urlsplit

from build_afton_mission import SourceSnapshot, safe_target

ROOT = Path(__file__).resolve().parents[1]
LAB_URL = 'https://github.com/pwdel/autonomous-crawler-lab'
VIEWER = 'engineering/pi-wake-battery/'
MANIFEST = VIEWER + 'publication-manifest.json'
OWNED_ROOTS = (VIEWER, 'results/pi-wake-battery/', 'results/pi-wake-control/',
               'results/battery-mass-screen/', 'results/pi-service-priority/',
               'results/piwake-captures/', 'results/piwake-view/', 'configs/pi-wake-battery/',
               'research/sources/pi-wake-battery/')
NOTE = 'notes/pi_wake_control.md'
AUDITS = ('research/evidence/piwake-final-audit.md','research/evidence/piwake-cycle-analysis.json','research/evidence/piwake-continuity-findings.json')
STAGES = ('pi-wake-control-039', 'battery-mass-screen-040', 'pi-battery-mission-041', 'pi-service-priority-042')
ALLOWED_SUFFIXES = ('.html', '.css', '.js', '.json', '.csv', '.csv.gz', '.svg',
                    '.png', '.jpg', '.jpeg', '.webp', '.md', '.txt')
REQUIRED = (VIEWER + 'index.html', VIEWER + 'style.css', VIEWER + 'app.js',
            'results/pi-wake-battery/viewer-data.json',
            'results/pi-wake-battery/summary.json',
            'results/pi-wake-battery/comparison.csv',
            'results/pi-wake-battery/manifest.json',
            'results/pi-wake-control/faults.json',
            'results/pi-wake-control/manifest.json',
            'results/battery-mass-screen/screen.json',
            'results/battery-mass-screen/manifest.json',
            'configs/pi-wake-battery/protocol.json',
            'configs/pi-wake-battery/packs.json',
            'configs/pi-wake-battery/service-priority.json',
            'results/pi-service-priority/viewer-data.json',
            'results/pi-service-priority/summary.json',
            'results/pi-service-priority/comparison.csv',
            'results/pi-service-priority/manifest.json',
            'results/piwake-view/viewer-data.json', NOTE)
TRANSFORMATION = ('scripts/build_research.py adds registered stage context and site '
                  'navigation to the study HTML; the standalone builder rewrites '
                  'lab notebook URLs to published stage pages and manufacturer-copy '
                  'links to immutable GitHub source artifacts.')


def digest(value):
    return hashlib.sha256(value).hexdigest()


def pinned_url(commit, name):
    return LAB_URL + '/blob/' + commit + '/' + quote(name, safe='/')


def validate_path(name):
    path = PurePosixPath(name)
    if path.is_absolute() or '..' in path.parts or '\\' in name:
        raise ValueError('Unsafe publication source: ' + name)
    if name == MANIFEST or not (name.startswith(OWNED_ROOTS) or name == NOTE or name in AUDITS):
        raise ValueError('Outside Pi-wake publication ownership: ' + name)
    if not name.lower().endswith(ALLOWED_SUFFIXES):
        raise ValueError('Unsupported study artifact: ' + name)


def include(name):
    if name == MANIFEST:
        return False
    if name.startswith(('results/pi-wake-battery/', 'results/pi-service-priority/')) and (name.endswith(('-steps.csv.gz', '-events.json')) or name.endswith('/viewer-data.json')):
        return False
    if name.startswith('research/sources/pi-wake-battery/'):
        return name.endswith(('.json', '.md', '.txt'))
    return name == NOTE or name in AUDITS or name.startswith(OWNED_ROOTS[:-1])


def transform(name, value, snapshot):
    """Declare only deterministic navigation changes; preserve numerical bytes."""
    changes = []
    if name.endswith(('.html', '.js', '.md')):
        text = value.decode('utf-8')
        for stage in STAGES:
            original = '../../research/notebooks/' + stage + '.md'
            replacement = '../../history/stages/' + stage + '.html'
            if original in text:
                text = text.replace(original, replacement)
                changes.append(dict(kind='published_notebook_link', old=original, new=replacement))
        if name == VIEWER + 'index.html' and '../../web/afton72/index.html' in text:
            text = text.replace('../../web/afton72/index.html', '../afton72/index.html')
            changes.append(dict(kind='published_previous_replay_link',
                                old='../../web/afton72/index.html', new='../afton72/index.html'))
        # Markdown audit/notes may link to retained manufacturer source copies.
        # These source bytes remain in the lab Git tree, outside the Pages package.
        if name.endswith('.md'):
            def rewrite_link(match):
                url = match.group(1)
                parsed = urlsplit(url)
                if parsed.scheme or parsed.netloc or not parsed.path:
                    return match.group(0)
                resolved = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(parsed.path)))
                if (resolved.startswith('research/sources/pi-wake-battery/')
                        and not include(resolved) and resolved in snapshot.entries):
                    replacement = pinned_url(snapshot.commit, resolved)
                    changes.append(dict(kind='immutable_manufacturer_source_link', old=url, new=replacement))
                    return '(' + replacement + ')'
                return match.group(0)
            text = re.sub(r'\(([^\s()]+)\)', rewrite_link, text)
        value = text.encode('utf-8')
    return value, changes


class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        self.urls.extend(attrs[key] for key in ('href', 'src') if attrs.get(key))


def validate_closure(payloads, snapshot):
    """Check the static viewer assets and every generated selected-case raw URL."""
    for name, raw in payloads.items():
        if not name.startswith(VIEWER) or not name.endswith('.html'):
            continue
        parser = References()
        parser.feed(raw.decode('utf-8'))
        for url in parser.urls:
            parsed = urlsplit(url)
            if parsed.scheme or parsed.netloc or not parsed.path or parsed.path.startswith('/'):
                continue
            target = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(parsed.path)))
            if target.startswith(OWNED_ROOTS) and target not in payloads:
                raise ValueError(f'Missing viewer dependency: {name} -> {url}')
    compact = json.loads(payloads['results/piwake-view/viewer-data.json'])
    cases = compact.get('cases')
    if not isinstance(cases, list) or not cases:
        raise ValueError('Compact replay evidence has no cases')
    raw_commit = compact.get('raw_source_commit', '')
    if not re.fullmatch(r'[0-9a-f]{40}', raw_commit):
        raise ValueError('Compact replay must pin a full raw evidence source commit')
    ids = set()
    for case in cases:
        ident = case.get('id')
        if not isinstance(ident, str) or not re.fullmatch(r'[A-Za-z0-9_.-]+', ident) or ident in ids:
            raise ValueError('Case IDs must be unique safe filename components across both studies')
        ids.add(ident)
        raw_base = case.get('raw_base', '')
        match = re.fullmatch(r'https://raw\.githubusercontent\.com/pwdel/autonomous-crawler-lab/([0-9a-f]{40})/(results/(?:pi-wake-battery|pi-service-priority)/)', raw_base)
        if not match or match.group(1) != raw_commit:
            raise ValueError('Selected-case raw base is not pinned to the declared immutable source: ' + raw_base)
        for suffix in ('-steps.csv.gz', '-events.json'):
            name = match.group(2) + ident + suffix
            if name not in snapshot.entries:
                raise ValueError('Missing committed selected-case evidence: ' + name)
            prior_oid = snapshot.git('rev-parse', raw_commit + ':' + name).decode().strip()
            if prior_oid != snapshot.entries[name][2]:
                raise ValueError('Raw evidence differs between pinned source and export source: ' + name)
    present = {case.get('source_study') for case in cases}
    if not {'pi-battery-mission-041', 'pi-service-priority-042'} <= present:
        raise ValueError('Both completed studies are required in the compact replay')


def build(root, lab, source='HEAD'):
    root = Path(root).resolve()
    snapshot = SourceSnapshot(lab, source)
    for name in REQUIRED:
        if name not in snapshot.entries:
            raise ValueError('Required committed study source missing: ' + name)
    names = sorted(name for name in snapshot.entries if include(name))
    payloads, rows, excluded = {}, [], []
    for name in names:
        validate_path(name)
        original = snapshot.read(name)
        public, changes = transform(name, original, snapshot)
        payloads[name] = public
        rows.append(dict(source_path=name, public_path=name,
                         source_sha256=digest(original), source_bytes=len(original),
                         initial_public_sha256=digest(public), public_sha256=digest(public),
                         public_bytes=len(public), initial_transformations=changes))
    for name in sorted(snapshot.entries):
        if name.startswith(('research/sources/pi-wake-battery/', 'results/pi-wake-battery/', 'results/pi-service-priority/')) and not include(name):
            raw = snapshot.read(name)
            excluded.append(dict(source_path=name, source_sha256=digest(raw), bytes=len(raw),
                                 immutable_url=pinned_url(snapshot.commit, name),
                                 reason='Exact raw evidence or manufacturer source retained in immutable lab; excluded from compact Pages dependency closure.'))
    validate_closure(payloads, snapshot)
    for name in [*payloads, MANIFEST]:
        safe_target(root, name)
    for folder in OWNED_ROOTS:
        target = safe_target(root, folder.rstrip('/'))
        if target.exists() and any(path.is_symlink() for path in target.rglob('*')):
            raise ValueError('Owned study output contains a symlink: ' + folder)
    manifest = dict(schema_version=1, source_repository=LAB_URL,
                    source_commit=snapshot.commit, lab_head_at_export=snapshot.head,
                    routes=[VIEWER + 'index.html'], copied_files=rows,
                    excluded_source_artifacts=excluded,
                    source_policy='Clean lab checkout; pinned Git blobs only. Source hashes preserve original lab bytes. Initial navigation rewrites are declared per file; numerical evidence is byte-exact.',
                    package_bytes=sum(len(raw) for raw in payloads.values()),
                    raw_download_policy='Large original viewer datasets, exact step gzip and case event files remain at pinned immutable lab URLs; runtime loads only the local compact display derivative.',
                    renderer=dict(python=platform.python_version(), script_sha256=digest(Path(__file__).read_bytes())),
                    integration_scope='Dedicated study namespaces only. Registry, hierarchy, page registration, showcase and shared builders are owned by the integration step.')
    snapshot.verify_unchanged()
    expected = {*payloads, MANIFEST}
    for folder in OWNED_ROOTS:
        target = root / folder
        if target.exists():
            for path in target.rglob('*'):
                if path.is_file() and path.relative_to(root).as_posix() not in expected:
                    path.unlink()
    for name, value in payloads.items():
        target = safe_target(root, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name('.' + target.name + '.pi-wake-tmp')
        temporary.write_bytes(value)
        temporary.replace(target)
        if digest(target.read_bytes()) != digest(value):
            raise RuntimeError('Study publication readback mismatch: ' + name)
    target = safe_target(root, MANIFEST)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(manifest, indent=2) + '\n')
    return manifest


def record_site_derivatives(root=ROOT, check=False):
    """Record HTML decoration without changing the pinned original source hashes."""
    root = Path(root).resolve()
    target = safe_target(root, MANIFEST)
    manifest = json.loads(target.read_bytes())
    if manifest.get('routes') != [VIEWER + 'index.html']:
        raise ValueError('Unexpected Pi-wake site route declaration')
    inputs = []
    for name in ('scripts/build_research.py', 'research/registry.json', 'research/pages.json',
                 'research/hierarchy.json', 'assets/afton-integration.css'):
        path = safe_target(root, name)
        if path.is_file():
            inputs.append(dict(path=name, sha256=digest(path.read_bytes())))
        elif name in ('scripts/build_research.py', 'research/registry.json', 'research/pages.json'):
            raise ValueError('Missing site transformation input: ' + name)
    rows, records, seen = [], [], set()
    for original in manifest['copied_files']:
        row = dict(original)
        name = row['public_path']
        validate_path(name)
        if name in seen or not (name.startswith(OWNED_ROOTS) or name == NOTE or name in AUDITS):
            raise ValueError('Duplicate or unowned study artifact: ' + name)
        seen.add(name)
        path = safe_target(root, name)
        current = path.read_bytes()
        current_hash = digest(current)
        if name == VIEWER + 'index.html':
            records.append(dict(source_path=row['source_path'], public_path=name,
                                source_sha256=row['source_sha256'],
                                initial_public_sha256=row['initial_public_sha256'],
                                public_sha256=current_hash, transformation=TRANSFORMATION, inputs=inputs))
        elif current_hash != row['initial_public_sha256']:
            raise ValueError('Unexpected modification to study dependency: ' + name)
        row['public_sha256'] = current_hash
        row['public_bytes'] = len(current)
        rows.append(row)
    if VIEWER + 'index.html' not in seen:
        raise ValueError('Study viewer is missing from original copied provenance')
    if check:
        if manifest.get('copied_files') != rows or manifest.get('site_postprocessing') != records:
            raise ValueError('Pi-wake site derivatives or transformation inputs differ from their declaration')
        return manifest
    manifest['copied_files'] = rows
    manifest['site_postprocessing'] = records
    manifest['package_bytes_after_site_decoration'] = sum(row['public_bytes'] for row in rows)
    target.write_text(json.dumps(manifest, indent=2) + '\n')
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lab', type=Path, required=True)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--source', default='HEAD', help='HEAD or a full pinned 40-character commit')
    args = parser.parse_args()
    result = build(args.root, args.lab, args.source)
    print(json.dumps(dict(source_commit=result['source_commit'], copied_files=len(result['copied_files']),
                          copied_bytes=result['package_bytes'], excluded_originals=len(result['excluded_source_artifacts']),
                          manifest=MANIFEST), indent=2))


if __name__ == '__main__':
    main()
