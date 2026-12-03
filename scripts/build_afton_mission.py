"""Publish byte-exact Afton viewers and page assets from a clean, pinned lab.

Usage: python3 scripts/build_afton_mission.py --lab ../autonomous-crawler-lab
       python3 scripts/build_afton_mission.py --lab PATH --source FULL_COMMIT

Owns engineering/afton/ and results/afton/ only, plus the single native mesh
required by the recorded mission. It does not register routes or edit research,
showcase, navigation, or existing engineering reports. HTML is never rewritten.
All source payloads come from Git blobs, including when --source selects HEAD.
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
import subprocess
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
LAB_URL = 'https://github.com/pwdel/autonomous-crawler-lab'
OWNED_ROOTS = ('engineering/afton/', 'results/afton/')
MESH = 'results/solar-routed-clearance/revision-P126-camera100-upright/assembly-meshes.json.gz'
MANIFEST = 'engineering/afton/publication-manifest.json'
PAGES = ('route.html', 'terrain.html', 'reconstruction.html', 'camera.html', 'mission.html')
PHOTO_VARIANTS = {'replay', 'rgb640', 'gray320'}
FORBIDDEN_PARTS = {'original', 'originals', 'original_images', 'original-images',
                   'fullres', 'full-res', 'archive', 'archives'}
ARCHIVES = ('.zip', '.tar', '.tgz', '.tar.gz', '.tar.bz2', '.tar.xz', '.7z', '.rar')


def sha256(value):
    return hashlib.sha256(value).hexdigest()


class SourceSnapshot:
    """A clean checkout supplies immutable tree and blob objects, not file bytes."""
    def __init__(self, lab, source='HEAD'):
        self.lab = Path(lab).resolve()
        self.require_clean()
        self.head = self.git('rev-parse', '--verify', 'HEAD^{commit}').decode().strip()
        if source != 'HEAD' and not re.fullmatch(r'[0-9a-fA-F]{40}', source):
            raise ValueError('--source must be a full 40-character commit or HEAD')
        self.commit = self.git('rev-parse', '--verify', source + '^{commit}').decode().strip()
        self.entries = {}
        for row in self.git('ls-tree', '-r', '-z', self.commit).split(b'\0'):
            if not row:
                continue
            header, name = row.split(b'\t', 1)
            mode, kind, oid = header.decode().split()
            self.entries[name.decode()] = (mode, kind, oid)

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.lab), *args],
                                       stderr=subprocess.PIPE)

    def require_clean(self):
        if self.git('status', '--porcelain', '--untracked-files=all').strip():
            raise ValueError('Commit or remove lab working-tree changes before publishing Afton.')

    def verify_unchanged(self):
        self.require_clean()
        if self.git('rev-parse', 'HEAD').decode().strip() != self.head:
            raise ValueError('Lab HEAD changed while preparing publication; retry with a clean checkout.')

    def read(self, name):
        if name not in self.entries:
            raise ValueError(f'Required committed source missing: {name}')
        mode, kind, oid = self.entries[name]
        if mode not in {'100644', '100755'} or kind != 'blob':
            raise ValueError(f'Publication requires an ordinary Git file: {name}')
        return self.git('cat-file', 'blob', oid)


def public_path(name):
    if name.startswith('web/afton/'):
        return 'engineering/afton/' + name.removeprefix('web/afton/')
    if name.startswith('results/afton/') or name == MESH:
        return name
    raise ValueError(f'Outside Afton publication scope: {name}')


def validate_source_path(name):
    path = PurePosixPath(name)
    if path.is_absolute() or '..' in path.parts or '\\' in name:
        raise ValueError(f'Unsafe source path: {name}')
    if any(part.lower() in FORBIDDEN_PARTS for part in path.parts):
        raise ValueError(f'Original photographs / archives must remain local: {name}')
    if name.lower().endswith(ARCHIVES):
        raise ValueError(f'Archive publication is outside page-assets scope: {name}')
    if name.startswith('results/afton/images/'):
        relative = path.relative_to('results/afton/images')
        if (len(relative.parts) != 2 or relative.parts[0] not in PHOTO_VARIANTS
                or path.suffix.lower() not in {'.jpg', '.jpeg', '.png', '.webp'}):
            raise ValueError(f'Only replay/rgb640/gray320 photo renditions may be published: {name}')


def safe_target(root, name):
    target = root / name
    if not target.is_relative_to(root):
        raise ValueError(f'Output escapes site root: {name}')
    for parent in [target, *target.parents]:
        if parent == root:
            break
        if parent.is_symlink():
            raise ValueError(f'Refusing publication through an output symlink: {parent}')
    return target


class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        self.urls.extend(attrs[key] for key in ('src', 'href') if attrs.get(key))


def check_local_assets(payloads):
    """Check static owned links; copied JS/JSON and vendor subtrees stay intact."""
    for name, value in payloads.items():
        if not name.endswith('.html'):
            continue
        parser = References()
        parser.feed(value.decode())
        for url in parser.urls:
            parsed = urlsplit(url)
            if parsed.scheme or parsed.netloc or not parsed.path or parsed.path.startswith('/'):
                continue
            resolved = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(parsed.path)))
            if (resolved.startswith(OWNED_ROOTS) or resolved == MESH) and resolved not in payloads:
                raise ValueError(f'Missing committed relative page asset: {name} -> {url}')


def build(root, lab, source='HEAD'):
    root = Path(root).resolve()
    snapshot = SourceSnapshot(lab, source)
    names = sorted(name for name in snapshot.entries
                   if name.startswith(('web/afton/', 'results/afton/')))
    for page in PAGES:
        if 'web/afton/' + page not in names:
            raise ValueError(f'Missing Afton viewer: {page}')
    if any(public_path(name) == MANIFEST for name in names):
        raise ValueError('Lab sources may not overwrite the docs publication manifest')
    payloads, copied = {}, []
    for name in [*names, MESH]:
        validate_source_path(name)
        value = snapshot.read(name)
        target = public_path(name)
        payloads[target] = value
        copied.append(dict(source_path=name, public_path=target,
                           sha256=sha256(value), bytes=len(value)))
    mission = json.loads(payloads['results/afton/mission.json'])
    expected = mission['rover']['mesh_sha256']
    mesh_path = posixpath.normpath(posixpath.join('engineering/afton', mission['rover']['mesh_path']))
    if mesh_path != MESH or sha256(payloads[MESH]) != expected:
        raise ValueError('Native rover mesh path/hash differs from the committed mission manifest')
    originals = json.loads(payloads.get('results/afton/original-image-manifest.json', b'{}'))
    original_hashes = {row['sha256'] for row in originals.get('files', []) if row.get('sha256')}
    for row in copied:
        if row['sha256'] in original_hashes:
            raise ValueError(f"Original photo bytes found in publication payload: {row['source_path']}")
    # Metadata mentioning originals is retained. Only the three derived image roots
    # above are copied; no original image tree or source archive is accepted.
    check_local_assets(payloads)
    for name in [*payloads, MANIFEST]:
        safe_target(root, name)
    for folder in OWNED_ROOTS:
        target = safe_target(root, folder.rstrip('/'))
        if target.exists():
            for existing in target.rglob('*'):
                if existing.is_symlink():
                    raise ValueError(f'Owned Afton output contains a symlink: {existing}')
    mirror = root / 'engineering/assets/lab' / MESH
    manifest = dict(schema_version=1, source_repository=LAB_URL,
                    source_commit=snapshot.commit, copied_files=copied,
                    routes=['engineering/afton/' + page for page in PAGES],
                    source_policy='Clean checkout required; all payloads read from pinned Git blobs. HTML bytes unchanged.',
                    photo_policy='Only results/afton/images/{replay,rgb640,gray320}/ renditions; originals and source archives stay local.',
                    native_mesh=dict(source_path=MESH, public_path=MESH, sha256=expected,
                                     existing_engineering_mirror_matches=(sha256(mirror.read_bytes()) == expected)
                                     if mirror.is_file() else None),
                    renderer=dict(python=platform.python_version(),
                                  script_sha256=sha256(Path(__file__).read_bytes())),
                    integration_scope='Standalone builder. Shared route registry, research facts, hierarchy and showcase are owned by the integration step.')
    snapshot.verify_unchanged()
    # Reconcile generated files only inside the two dedicated Afton roots. Existing
    # non-Afton routes, output, and the older engineering mesh mirror remain intact.
    expected_outputs = {*payloads, MANIFEST}
    for folder in OWNED_ROOTS:
        target = root / folder
        if target.exists():
            for existing in target.rglob('*'):
                if existing.is_file() and existing.relative_to(root).as_posix() not in expected_outputs:
                    existing.unlink()
    for name, value in payloads.items():
        target = safe_target(root, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name('.' + target.name + '.afton-tmp')
        temporary.write_bytes(value)
        temporary.replace(target)
        if sha256(target.read_bytes()) != sha256(value):
            raise RuntimeError(f'Publication readback mismatch: {name}')
    target = root / MANIFEST
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(manifest, indent=2) + '\n')
    return manifest



SITE_TRANSFORMATION = ('Research stage facts, system context and navigation added by '
                       'scripts/build_research.py')
SITE_SOURCE_POLICY = ('Clean checkout required; all initial payloads read from pinned Git blobs. '
                      'copied_files hashes identify those original source bytes. The five HTML '
                      'routes are subsequently declared site derivatives in site_postprocessing; '
                      'their public hashes identify the decorated docs-site bytes.')


def record_site_derivatives(root, check=False):
    """Declare the five decorated site pages without changing their source hashes.

    Run after build_research.py. Check mode compares current output and input
    hashes with the complete deterministic declaration and never writes files.
    This records a transformation; it does not reexecute or prove its semantics.
    """
    root = Path(root).resolve()
    target = safe_target(root, MANIFEST)
    manifest = json.loads(target.read_bytes())
    expected_routes = ['engineering/afton/' + page for page in PAGES]
    routes = manifest.get('routes', [])
    if len(routes) != len(expected_routes) or set(routes) != set(expected_routes):
        raise ValueError('Unknown or missing route outside the original five Afton routes')
    copied = {}
    for row in manifest['copied_files']:
        name = row['public_path']
        if name in copied:
            raise ValueError(f'Duplicate original copied path: {name}')
        copied[name] = row
    previous = manifest.get('site_postprocessing', [])
    if not isinstance(previous, list):
        raise ValueError('Invalid site_postprocessing records')
    if any(row.get('public_path') not in expected_routes for row in previous):
        raise ValueError('Unknown derivative outside the original five Afton routes')
    input_paths = ['scripts/build_research.py', 'research/registry.json', 'research/pages.json']
    if (root / 'research/hierarchy.json').exists():
        input_paths.append('research/hierarchy.json')
    if (root / 'assets/afton-integration.css').exists():
        input_paths.append('assets/afton-integration.css')
    inputs = []
    for name in input_paths:
        path = safe_target(root, name)
        if not path.is_file():
            raise ValueError(f'Missing site transformation input: {name}')
        inputs.append(dict(path=name, sha256=sha256(path.read_bytes())))
    records = []
    for route in expected_routes:
        source = copied.get(route)
        expected_source = 'web/afton/' + PurePosixPath(route).name
        if (source is None or source.get('source_path') != expected_source
                or not re.fullmatch(r'[0-9a-f]{64}', source.get('sha256', ''))):
            raise ValueError(f'Missing or invalid original route provenance: {route}')
        path = safe_target(root, route)
        if not path.is_file():
            raise ValueError(f'Missing decorated Afton HTML: {route}')
        records.append(dict(source_path=source['source_path'], public_path=route,
                            source_sha256=source['sha256'], public_sha256=sha256(path.read_bytes()),
                            transformation=SITE_TRANSFORMATION, inputs=inputs))
    if check:
        if manifest.get('site_postprocessing') != records or manifest.get('source_policy') != SITE_SOURCE_POLICY:
            raise ValueError('Afton site derivatives or transformation inputs differ from their declaration')
        return manifest
    manifest['site_postprocessing'] = records
    manifest['source_policy'] = SITE_SOURCE_POLICY
    target.write_text(json.dumps(manifest, indent=2) + '\n')
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lab', type=Path, required=True)
    parser.add_argument('--source', default='HEAD', help='Full source commit; default is verified clean HEAD')
    parser.add_argument('--root', type=Path, default=ROOT, help='Site output root (default: this docs checkout)')
    args = parser.parse_args()
    result = build(args.root, args.lab, args.source)
    print(json.dumps(dict(source_commit=result['source_commit'],
                          copied_files=len(result['copied_files']),
                          copied_bytes=sum(row['bytes'] for row in result['copied_files']),
                          manifest=MANIFEST), indent=2))


if __name__ == '__main__':
    main()
