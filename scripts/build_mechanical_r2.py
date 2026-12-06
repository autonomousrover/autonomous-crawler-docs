"""Bounded Mechanical R2 Pages derivatives from one immutable Lab Git snapshot.

Bulk outputs stay at exact-pin raw Lab URLs. Run manifests remain the remote
path/hash/size indexes; their declared outputs are verified against Git blobs.
This script owns only engineering/mechanical-r2 and does not register routes.
"""
from __future__ import annotations

import argparse
import hashlib
import gzip
from html.parser import HTMLParser
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
from urllib.parse import quote, unquote, urljoin, urlsplit

from build_afton_mission import SourceSnapshot, safe_target
from build_interconnect import content_hash

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = 'https://github.com/pwdel/autonomous-crawler-lab'
RAW = 'https://raw.githubusercontent.com/pwdel/autonomous-crawler-lab/'
PREFIX = 'engineering/mechanical-r2/'
MANIFEST = PREFIX + 'publication-manifest.json'
LAB = 'web/mechanical-r2/'
RESULTS = 'results/mechanical-r2/'
UI = ('index.html', 'app.js', 'style.css', 'subassemblies.html',
      'subassemblies.js', 'subassemblies.css')
ROUTES = [PREFIX + p for p in ('index.html', 'subassemblies.html', 'sourcing.html', 'trials/052.html',
                              'trials/053.html', 'trials/054.html', 'features.html')]
VENDOR = 'engineering/assets/lab/web/solar/vendor/'
BUDGET = 1_048_576
GIT = '/Library/Developer/CommandLineTools/usr/bin/git'
if not Path(GIT).exists():
    GIT = 'git'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def validate_path(name):
    path = PurePosixPath(name)
    if (not path.parts or path.is_absolute() or path.as_posix() != name
            or any(p.startswith('.') for p in path.parts)
            or re.search(r'[\\%?#:\x00-\x1f]', name)):
        raise ValueError('Invalid publication path: ' + name)


def pin(value):
    if not isinstance(value, str) or not re.fullmatch('[0-9a-f]{40}', value):
        raise ValueError('Source must be a full lowercase 40-character commit')
    return value


class Snapshot(SourceSnapshot):
    """Reuse the clean-tree contract without Git lazy fetch or auto GC."""
    def git(self, *args):
        return subprocess.check_output([GIT, '-c', 'gc.auto=0', '-C', str(self.lab), *args],
                                       env=dict(os.environ, GIT_NO_LAZY_FETCH='1'),
                                       stderr=subprocess.PIPE)

    def describe(self, path):
        validate_path(path)
        if path not in self.entries or self.entries[path][0] not in ('100644', '100755'):
            raise ValueError('Required regular committed source missing: ' + path)
        oid = self.entries[path][2]
        digest, size = hashlib.sha256(), 0
        with subprocess.Popen([GIT, '-c', 'gc.auto=0', '-C', str(self.lab), 'cat-file', 'blob', oid],
                              env=dict(os.environ, GIT_NO_LAZY_FETCH='1'), stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE) as proc:
            while chunk := proc.stdout.read(1024 * 1024):
                digest.update(chunk)
                size += len(chunk)
            if proc.wait():
                raise ValueError('Git object unavailable: ' + path)
        return dict(source_path=path, source_commit=self.commit,
                    source_sha256=digest.hexdigest(), source_bytes=size, git_blob=oid)


def replace(raw, old, new, count=1):
    if raw.count(old) != count:
        raise ValueError('Unexpected source transformation count: ' + old[:100])
    return raw.replace(old, new)


PASSIVE = {'h1', 'h2', 'h3', 'p', 'section', 'table', 'thead', 'tbody', 'tr', 'td',
           'th', 'a', 'strong', 'em', 'small', 'span', 'br', 'code', 'pre'}


class FeatureSource(HTMLParser):
    """Reject executable/unknown HTML before emitting the bounded runtime view."""
    def __init__(self, snapshot, base, verified):
        super().__init__()
        self.snapshot, self.base, self.ids = snapshot, base, set()
        self.verified = verified

    def handle_starttag(self, tag, attrs):
        if tag not in PASSIVE | {'html', 'head', 'meta', 'title', 'body', 'style'}:
            raise ValueError('Unexpected active feature HTML tag: ' + tag)
        for key, value in attrs:
            if key not in {'id', 'href', 'lang', 'charset', 'name', 'content'}:
                raise ValueError('Unexpected feature HTML attribute: ' + key)
            if key == 'id':
                if not value or value in self.ids:
                    raise ValueError('Duplicate or empty feature fragment')
                self.ids.add(value)
            if key == 'href':
                url = urlsplit(urljoin(self.base, value))
                prefix = RAW + self.snapshot.commit + '/'
                if not url.geturl().startswith(prefix):
                    raise ValueError('Feature link outside pinned Lab source')
                path = unquote(url.path.removeprefix('/pwdel/autonomous-crawler-lab/' + self.snapshot.commit + '/'))
                validate_path(path)
                if path not in self.verified:
                    raise ValueError('Feature link is not a verified output: ' + path)


def feature_view(source_url, digest):
    """Keep large tables remote; hash and copy only passive DOM before display."""
    return ('''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Mechanical R2 · part features</title><style>body{font:15px system-ui;margin:4vw;color:#153349}table{border-collapse:collapse}td,th{padding:.36rem .7rem;text-align:left;border-bottom:1px solid #bcc9c9}section{overflow:auto;margin:3rem 0}section:target{border-top:4px solid #047773}a{color:#046667}#status{overflow-wrap:anywhere}</style><main><nav><a href="index.html">Assembly review</a> · <a id="raw">Pinned source HTML</a></nav><p id="status" role="status">Loading verified feature tables…</p><div id="features"></div></main><script type="module">
const source=SOURCE,expected=DIGEST,allowed=new Set(TAGS);
const status=document.querySelector('#status');document.querySelector('#raw').href=source;
function scroll(){if(location.hash){const id=decodeURIComponent(location.hash.slice(1));document.getElementById(id)?.scrollIntoView();}}
function copy(node){
 if(node.nodeType===Node.TEXT_NODE)return document.createTextNode(node.textContent);
 if(node.nodeType!==Node.ELEMENT_NODE||!allowed.has(node.localName))throw Error('Unexpected feature markup');
 const out=document.createElement(node.localName);
 for(const a of node.attributes){
  if(a.name==='id')out.id=a.value;
  else if(a.name==='href'&&node.localName==='a'){
   const url=new URL(a.value,source);if(!url.href.startsWith(source.slice(0,source.lastIndexOf('/')+1)))throw Error('Unexpected feature link');out.href=url.href;
  }else throw Error('Unexpected feature attribute');
 }
 for(const child of node.childNodes)out.append(copy(child));return out;
}
try{
 const response=await fetch(source);if(!response.ok)throw Error('HTTP '+response.status);
 const raw=await response.arrayBuffer();const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),x=>x.toString(16).padStart(2,'0')).join('');
 if(hash!==expected)throw Error('Feature source hash mismatch');
 const doc=new DOMParser().parseFromString(new TextDecoder().decode(raw),'text/html');
 const fragment=document.createDocumentFragment();for(const node of doc.body.childNodes)fragment.append(copy(node));
 document.querySelector('#features').append(fragment);status.textContent='Recorded source feature tables · dimensions in mm · manufacturing qualification pending';scroll();addEventListener('hashchange',scroll);
}catch(e){status.textContent='Feature tables unavailable: '+e.message;console.error(e);}
</script></html>'''.replace('SOURCE', json.dumps(source_url)).replace('DIGEST', json.dumps(digest))
            .replace('TAGS', json.dumps(sorted(PASSIVE)))).encode()


SYSTEM_CASES = ('nominal-selected', 'worst-supplier-print-tolerance', 'service-extraction',
                'old-box-negative-control', 'commercial-comparator', 'larger-pack-adverse')
COMPARISONS = ('old-box-negative-control', 'commercial-comparator', 'larger-pack-adverse')
SYSTEM_FILES = ('report.json', 'inventory.json', 'cut-schedule.json', 'unit-schedule.json',
                'mesh.json.gz', 'features.html', 'stock-schedule.json', 'assembly.step.gz',
                'assembly.glb', 'all-plan.svg.gz', 'all-elevation.svg.gz', 'wire-schedule.json',
                'wire-loads.json', 'fastener-schedule.json', 'native-properties.json')


def check_consumed(snapshot, verified, active, failed):
    """Require all fixed and data-driven viewer links in the hash-verified index."""
    def require(run, name):
        parsed = urlsplit(name)
        if parsed.scheme or parsed.netloc or parsed.query:
            raise ValueError('Unexpected result member URL: ' + name)
        validate_path(parsed.path)
        path = RESULTS + run + '/' + parsed.path
        if path not in verified:
            raise ValueError('Consumed member is not a verified output: ' + path)
        return path

    def read_json(run, name):
        return json.loads(snapshot.read(require(run, name)))

    for run in ('048-run-01', '051-run-01'):
        design = read_json(run, 'design.json')
        for station in design['stations']:
            validate_path(station)
            for member in ('mesh.json.gz', 'report.json', 'assembly.step', 'assembly.glb', 'plan.svg'):
                require(run, 'subassemblies/' + station + '/' + member)
    for run in failed:
        for member in ('runtime-coverage.json', 'execution-failure.json'):
            require(run, member)
    run = active
    for member in SYSTEM_FILES:
        require(run, member)
    summary = read_json(run, 'report.json')
    if set(summary['cases']) != set(SYSTEM_CASES):
        raise ValueError('Missing or unexpected integrated viewer cases')
    for case in summary['cases'].values():
        require(run, case['report'])
    for row in read_json(run, 'cut-schedule.json').values():
        for field in ('step', 'stl', 'plan', 'elevation', 'features'):
            if field in row:
                require(run, row[field])
    for row in read_json(run, 'unit-schedule.json').values():
        require(run, row['step'])
    for case in COMPARISONS:
        path = require(run, 'cases/' + case + '.mesh.json.gz')
        mesh = json.loads(gzip.decompress(snapshot.read(path)))
        for obj in mesh['objects']:
            if obj.get('comparison_step'):
                require(run, obj['comparison_step'])


def active_selection(snapshot):
    """Use the pinned protocol and exact viewer base; reject stale disagreement."""
    app = snapshot.read(LAB + 'app.js').decode()
    matches = re.findall(r"const base=new URL\('\.\./\.\./results/mechanical-r2/([0-9]{3}-run-[0-9]{2})/',import\.meta\.url\);", app)
    if len(matches) != 1:
        raise ValueError('Unexpected active viewer base transformation count')
    active = matches[0]
    protocol_path = 'configs/mechanical-r2/protocol.json'
    if protocol_path in snapshot.entries:
        protocol = json.loads(snapshot.read(protocol_path)).get('system_execution')
        if protocol is not None:
            if not isinstance(protocol, dict) or protocol.get('run_id') != active:
                raise ValueError('Protocol and viewer active run mismatch')
    if int(active[:3]) < 54 or int(active[-2:]) < 1:
        raise ValueError('Invalid active integrated run: ' + active)
    return active


def run_selection(snapshot, active):
    manifests = {}
    for path in snapshot.entries:
        match = re.fullmatch(re.escape(RESULTS) + r'([0-9]{3}-run-[0-9]{2})/manifest.json', path)
        if match:
            run = match[1]
            manifests[run] = json.loads(snapshot.read(path))
            if manifests[run].get('run_id') != run:
                raise ValueError('Manifest run identity mismatch: ' + run)
    if active not in manifests:
        raise ValueError('Active integrated run has no committed output manifest: ' + active)
    if manifests[active].get('status') != 'executed':
        raise ValueError('Active integrated run is not executed: ' + str(manifests[active].get('status')))
    failed = sorted(run for run, m in manifests.items()
                    if int(run[:3]) >= 52 and m.get('status') == 'execution_failed')
    trial_sources = {LAB + 'trials/' + run[:3] + '.html' for run in failed}
    actual_trials = {path for path in snapshot.entries
                     if re.fullmatch(re.escape(LAB) + r'trials/[0-9]{3}\.html', path)}
    if trial_sources != actual_trials or not {'052-run-01', '053-run-01'} <= set(failed):
        raise ValueError('Failed-run replay source closure mismatch')
    runs = ('048-run-01', '051-run-01', *failed, active)
    return manifests, failed, runs


SOURCING = 'research/evidence/mechanical-sourcing-047/'
SOURCE_DIR = 'research/sources/mechanical-r2-2026-12-05/'
SOURCE_INPUTS = {SOURCE_DIR + name for name in (
    'battery-options.json', 'battery-decision.md', 'baseline-manifest.json',
    'baseline-harness-bom.json', 'baseline-placement-register.csv', 'sourcing-observations.json',
    'battery-gea352s60x6gt-manufacturer.html', 'battery-gea352s60x6gt-eu-manufacturer.html',
    'battery-family-operating-instructions.pdf')} | {'configs/mechanical-r2/selection.json'}


def sourcing_inputs(snapshot, remote_source):
    """Prove retained source bytes before pinning sourcing fetches to the consumer."""
    record_path = SOURCING + 'source-record.json'
    record = json.loads(snapshot.read(record_path))
    if record.get('stage_id') != 'mechanical-sourcing-047' or record.get('evidence_kind') != 'documentation':
        raise ValueError('Unexpected sourcing source record')
    producer = pin(record['source_commit'])
    snapshots, input_commits = {}, {}
    for row in record['inputs']:
        path = row['path']
        validate_path(path)
        commit = pin(row['commit'])
        if row['repository'] != REPOSITORY or path in input_commits:
            raise ValueError('Invalid sourcing input identity: ' + path)
        input_commits[path] = commit
        if commit not in snapshots:
            snapshots[commit] = Snapshot(snapshot.lab, commit)
        original = snapshots[commit].describe(path)
        current = remote_source(path)
        if any(item['source_sha256'] != row['sha256'] or item['source_bytes'] != row['bytes']
               for item in (original, current)):
            raise ValueError('Historical sourcing input differs from declared or consumer bytes: ' + path)
    if not SOURCE_INPUTS <= set(input_commits):
        raise ValueError('Linked sourcing input closure mismatch')
    observations_path = SOURCE_DIR + 'sourcing-observations.json'
    observations = json.loads(snapshot.read(observations_path))
    original = snapshots[input_commits[observations_path]]
    for item in observations['items']:
        if item.get('raw_archive_status') == 'retained':
            path = SOURCE_DIR + item['raw_archive_file']
            current = remote_source(path)
            historical = original.describe(path)
            if (current['source_sha256'] != item['raw_archive_sha256']
                    or current['source_sha256'] != historical['source_sha256']
                    or current['source_bytes'] != historical['source_bytes']):
                raise ValueError('Retained sourcing archive differs from source evidence: ' + path)
    source = remote_source(record_path)
    remote_source(SOURCING + 'battery-comparison.svg')
    return dict(producer_commit=producer, verified_input_count=len(input_commits),
                record_url=source['url'], record_sha256=source['source_sha256'])


def selected_pin(root, source):
    if source is not None:
        return pin(source)
    record = json.loads((root / 'research/lab-import.json').read_bytes())
    if record['repository'] != REPOSITORY:
        raise ValueError('Unexpected selected Lab repository')
    return pin(record['commit'])


def prepare(root, snapshot):
    raw_base = RAW + snapshot.commit + '/'
    payloads, copied, remote, vendors, indexes, producers = {}, [], {}, [], [], {}
    verified = set()
    active = active_selection(snapshot)
    run_manifests, failed, runs = run_selection(snapshot, active)
    has_sourcing = any(LAB + name in snapshot.entries for name in ('sourcing.html', 'sourcing.js'))
    ui = (*UI, *(('sourcing.html', 'sourcing.js') if has_sourcing else ()),
          *('trials/' + run[:3] + '.html' for run in failed))
    routes = [PREFIX + name for name in ui if name.endswith('.html')] + [PREFIX + 'features.html']

    def remote_source(path):
        if path not in remote:
            row = snapshot.describe(path)
            row['url'] = raw_base + quote(path, safe='/')
            remote[path] = row
        return remote[path]

    def store(public_path, source_path, public, change):
        row = snapshot.describe(source_path)
        row.update(public_path=public_path, initial_public_sha256=sha(public),
                   public_sha256=sha(public), public_bytes=len(public), transformation=change)
        if public_path in routes:
            row['study_content_sha256'] = content_hash(public)
        copied.append(row)
        payloads[public_path] = public

    if 'configs/mechanical-r2/protocol.json' in snapshot.entries:
        remote_source('configs/mechanical-r2/protocol.json')

    for run in runs:
        folder = RESULTS + run + '/'
        path = folder + 'manifest.json'
        manifest = run_manifests[run]
        producers[run] = pin(manifest['source_commit'])
        outputs, seen = manifest['outputs'], set()
        if not outputs:
            raise ValueError('Missing recorded outputs: ' + run)
        for output in outputs:
            name = output['path']
            validate_path(name)
            if name in seen:
                raise ValueError('Duplicate declared output: ' + name)
            seen.add(name)
            row = snapshot.describe(folder + name)
            if row['source_sha256'] != output['sha256'] or row['source_bytes'] != output['bytes']:
                raise ValueError('Recorded output mismatch: ' + folder + name)
        actual = {name[len(folder):] for name in snapshot.entries if name.startswith(folder)}
        extra = actual - seen - {'manifest.json'}
        if run in ('048-run-01', '051-run-01') and 'independent-export-audit.json' in extra:
            audit_path = folder + 'independent-export-audit.json'
            audit = json.loads(snapshot.read(audit_path))
            if (audit.get('original_manifest_sha256') != sha(snapshot.read(path))
                    or audit.get('source_commit') != manifest['source_commit']
                    or audit.get('verified_output_files') != len(outputs)):
                raise ValueError('Historical post-run audit does not match verified output index: ' + run)
            remote_source(audit_path)
            extra.remove('independent-export-audit.json')
        if extra or (seen | {'manifest.json'}) - actual:
            raise ValueError('Result output index closure mismatch: ' + run + ' ' + str(sorted(extra)))
        verified.update(folder + name for name in seen)
        indexes.append(dict(remote_source(path), result_prefix=folder,
                            url_prefix=raw_base + folder, output_count=len(outputs),
                            producer_commit=producers[run]))

    check_consumed(snapshot, verified, active, failed)
    sourcing = sourcing_inputs(snapshot, remote_source) if has_sourcing else None

    for name in ('three.module.js', 'three.core.js', 'OrbitControls.js'):
        path = 'web/solar/vendor/' + name
        row = snapshot.describe(path)
        public_path = VENDOR + name
        local = safe_target(root, public_path)
        if not local.is_file() or sha(local.read_bytes()) != row['source_sha256']:
            raise ValueError('Existing local vendor differs from Lab blob: ' + public_path)
        vendors.append(dict(row, public_path=public_path))

    for name in ui:
        source_path = LAB + name
        text = snapshot.read(source_path).decode()
        changes = []
        if name in ('index.html', 'subassemblies.html', 'app.js', 'subassemblies.js'):
            module = 'three.module.js' if name.endswith('.html') else 'OrbitControls.js'
            text = replace(text, '../solar/vendor/' + module, '../assets/lab/web/solar/vendor/' + module)
            changes.append('reuse blob-identical local Three.js')
        if name in ('index.html', 'subassemblies.html'):
            text = replace(text, '../solar/revision-cad.html', '../solar-cad.html')
            changes.append('earlier rover canonical route')
        if name == 'app.js':
            text = replace(text, '../../results/mechanical-r2/' + active + '/', raw_base + RESULTS + active + '/')
            text = replace(text, 'const url=name=>new URL(name,base).href,',
                           "const url=name=>{const target=new URL(name,base);if(target.pathname===new URL('features.html',base).pathname){const local=new URL('features.html',import.meta.url);local.search=target.search;local.hash=target.hash;return local.href;}return target.href;},")
            changes.append('pin integrated result base; serve feature route with query and fragment')
        if name == 'subassemblies.js':
            text = replace(text, '../../results/mechanical-r2/', raw_base + RESULTS)
            for file in ('baseline-harness-bom.json', 'mechanical-followup-observations.json'):
                path = 'research/sources/mechanical-r2-2026-12-05/' + file
                remote_source(path)
                text = replace(text, '../../' + path, raw_base + path)
            text = replace(text, '../../research/evidence/${run.evidence}/installed-part-sources.json',
                           raw_base + 'research/evidence/${run.evidence}/installed-part-sources.json')
            for stage in ('mechanical-subassemblies-048', 'mechanical-subassemblies-retention-051'):
                remote_source('research/evidence/' + stage + '/installed-part-sources.json')
            text = replace(text, "'../../research/notebooks/'+run.notebook+'.md'",
                           "'../../history/stages/'+run.notebook+'.html'")
            changes.append('pin cassette results and source tables; use registered stage notebook routes')
        if name == 'sourcing.js':
            text = replace(text, "const base = new URL('../../', location.href);",
                           'const base = new URL(' + json.dumps(raw_base) + ');')
            changes.append('pin every historical source fetch, placement CSV and retained archive URL to verified consumer bytes')
        if name == 'sourcing.html':
            for path in (SOURCING + 'battery-comparison.svg', SOURCE_DIR + 'battery-options.json',
                         SOURCING + 'source-record.json'):
                text = replace(text, '../../' + path, remote_source(path)['url'])
            text = replace(text, '../../research/notebooks/mechanical-sourcing-047.md',
                           '../../history/stages/mechanical-sourcing-047.html')
            changes.append('pin verified sourcing evidence and figure; link registered historical notebook')
        if name.startswith('trials/'):
            stage = name[7:10]
            trial_run = next(run for run in failed if run[:3] == stage)
            folder = RESULTS + trial_run + '/'
            text = replace(text, '../../../' + folder, raw_base + folder, 4)
            matches = re.findall(r'src="../../../(research/evidence/[^"\n]+)"', text)
            if len(matches) != 1:
                raise ValueError('Unexpected failure figure transformation count')
            path = matches[0]
            remote_source(path)
            text = replace(text, '../../../' + path, raw_base + quote(path, safe='/'))
            changes.append('pin failed-run links, dynamic fetch base and actual figure')
        store(PREFIX + name, source_path, text.encode(), '; '.join(changes) or 'verbatim')

    features_path = RESULTS + active + '/features.html'
    feature_raw = snapshot.read(features_path)
    feature_url = raw_base + features_path
    parser = FeatureSource(snapshot, feature_url, verified)
    parser.feed(feature_raw.decode())
    schedule = json.loads(snapshot.read(RESULTS + active + '/cut-schedule.json'))
    for row in schedule.values():
        if 'features' in row:
            target = urlsplit(row['features'])
            if target.path != 'features.html' or unquote(target.fragment) not in parser.ids:
                raise ValueError('Missing local feature fragment: ' + row['features'])
    store(PREFIX + 'features.html', features_path, feature_view(feature_url, sha(feature_raw)),
          'bounded SHA-256 verified passive HTML viewer; retain feature fragments and pinned native links')
    manifest = dict(schema_version=1, repository=REPOSITORY, consumer_commit=snapshot.commit,
                    producers=producers, active_run=active, failed_runs=failed,
                    builder_sha256=sha(Path(__file__).read_bytes()), routes=routes,
                    copied_files=copied, remote_outputs=list(remote.values()), remote_indexes=indexes,
                    vendor_files=vendors, package_bytes=0)
    if sourcing is not None:
        manifest['sourcing'] = sourcing
    bound_size(manifest, sum(map(len, payloads.values())))
    payloads[MANIFEST] = encode(manifest)
    return payloads, manifest


def bound_size(manifest, public_bytes):
    # Include the manifest itself, including decimal digit changes.
    for _ in range(10):
        total = public_bytes + len(encode(manifest))
        if total == manifest['package_bytes']:
            break
        manifest['package_bytes'] = total
    if manifest['package_bytes'] > BUDGET:
        raise ValueError('Mechanical R2 local publication budget exceeded')


def site_manifest(root, manifest):
    routes = [r['public_path'] for r in manifest['copied_files'] if r['public_path'].endswith('.html')]
    if (manifest['routes'] != routes or not set(ROUTES) - {PREFIX + 'trials/054.html', PREFIX + 'sourcing.html'} <= set(routes)):
        raise ValueError('Unexpected Mechanical R2 routes')
    top = output_tree(root)
    found, total = set(), 0
    for row in manifest['copied_files']:
        name = row['public_path']
        validate_path(name)
        if not name.startswith(PREFIX) or name in found:
            raise ValueError('Invalid Mechanical R2 public inventory')
        found.add(name)
        raw = (root / name).read_bytes()
        if name in routes:
            if content_hash(raw) != row['study_content_sha256']:
                raise ValueError('Changed Mechanical R2 study content: ' + name)
        elif sha(raw) != row['initial_public_sha256']:
            raise ValueError('Changed Mechanical R2 study dependency: ' + name)
        row.update(public_sha256=sha(raw), public_bytes=len(raw))
        total += len(raw)
    actual = {p.relative_to(root).as_posix() for p in top.rglob('*') if p.is_file()}
    if found | {MANIFEST} != actual or not set(routes) <= found:
        raise ValueError('Mechanical R2 public inventory is stale')
    sources = ('scripts/build_research.py', 'scripts/build_milestone_site.py',
               'research/registry.json', 'research/hierarchy.json', 'research/pages.json')
    manifest['site_postprocessing'] = dict(
        change='Registered main navigation, stage facts and system context; study content unchanged',
        inputs={p: sha((root / p).read_bytes()) for p in sources if (root / p).is_file()})
    bound_size(manifest, total)
    return manifest


def record_site_derivatives(root=ROOT, check=False):
    root = Path(root).resolve()
    path = safe_target(root, MANIFEST)
    manifest = site_manifest(root, json.loads(path.read_bytes()))
    if check:
        if path.read_bytes() != encode(manifest):
            raise ValueError('Mechanical R2 site provenance is stale')
    else:
        path.write_bytes(encode(manifest))
    return manifest


def output_tree(root):
    top = safe_target(root, PREFIX.rstrip('/'))
    if top.exists() and any(path.is_symlink() for path in top.rglob('*')):
        raise ValueError('Symlink in output tree')
    return top


def build(root, lab, source=None, check=False):
    root = Path(root).resolve()
    snapshot = Snapshot(lab, selected_pin(root, source))
    payloads, manifest = prepare(root, snapshot)
    snapshot.verify_unchanged()
    top = output_tree(root)
    if check:
        if (root / MANIFEST).is_file() and 'site_postprocessing' in json.loads((root / MANIFEST).read_bytes()):
            expected = site_manifest(root, manifest)
            if (root / MANIFEST).read_bytes() != encode(expected):
                raise ValueError('Mechanical R2 publication provenance is stale')
            return expected
        if not top.is_dir() or any(not (root / p).is_file() or (root / p).read_bytes() != raw
                                   for p, raw in payloads.items()):
            raise ValueError('Mechanical R2 publication is stale')
        actual = {p.relative_to(root).as_posix() for p in top.rglob('*') if p.is_file()}
        if actual != set(payloads):
            raise ValueError('Mechanical R2 publication inventory is stale')
        return manifest
    owned = set()
    if (root / MANIFEST).is_file():
        previous = json.loads((root / MANIFEST).read_bytes())
        owned = {r['public_path'] for r in previous['copied_files']} | {MANIFEST}
        if any(not p.startswith(PREFIX) for p in owned):
            raise ValueError('Invalid previous adapter inventory')
    if top.exists():
        actual = {p.relative_to(root).as_posix() for p in top.rglob('*') if p.is_file()}
        if actual - owned:
            raise ValueError('Unowned output: ' + str(sorted(actual - owned)))
    top.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=top.parent) as temp:
        staged, backup = Path(temp) / 'staged', Path(temp) / 'backup'
        for name, raw in payloads.items():
            path = staged / name[len(PREFIX):]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        if top.exists():
            top.rename(backup)
        try:
            staged.rename(top)
        except OSError:
            if backup.exists():
                backup.rename(top)
            raise
    return manifest


def audit_sources(root, lab):
    """Git-object audit hook for integration with the site's evidence audit."""
    root = Path(root).resolve()
    record = json.loads((root / MANIFEST).read_bytes())
    consumer = pin(record['consumer_commit'])
    if selected_pin(root, None) != consumer:
        raise ValueError('Docs-selected Lab pin differs from Mechanical R2 consumer pin')
    return build(root, lab, source=consumer, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--lab', type=Path, required=True)
    parser.add_argument('--source', help='Explicit full artifact/consumer commit; defaults to selected Lab import')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    record = build(args.root, args.lab, args.source, check=args.check)
    print(record['consumer_commit'], record['package_bytes'], 'local bytes')


if __name__ == '__main__':
    main()
