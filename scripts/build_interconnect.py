"""Publish the recorded interconnect review from a clean immutable lab snapshot."""
import argparse
from contextlib import closing
import gzip
import io
import json
from pathlib import Path, PurePosixPath
import re
import tempfile
from urllib.parse import quote
import zipfile

from package_pages import GitBlobs, sha

ROOT=Path(__file__).resolve().parents[1]
LAB='web/interconnect/'
PREFIX='engineering/interconnect/'
MANIFEST=PREFIX+'publication-manifest.json'
OVERVIEW_ROUTE=PREFIX+'index.html'
ROUTES=[OVERVIEW_ROUTE,PREFIX+'assets/fixture/review.html']
CAPTURES='results/interconnect-captures/'
RAW='https://raw.githubusercontent.com/pwdel/autonomous-crawler-lab/'
ASSETS=('results/junction-carrier/run-05/','results/interconnect-schematic/run-09/',
        'results/interconnect-review/run-01/','results/rover-breadboard/run-03/',
        'breadboard/interconnect/','configs/interconnect/','research/sources/interconnect-2026-12-04/',CAPTURES)
STAGES=['interconnect-sourcing-043','electrical-interface-closure-044','rover-breadboard-045','junction-carrier-046']
UI=['index.html','style.css','costs.js','app.js','display.json','display-manifest.json','system-schematics.zip']


def encode(value):
    return (json.dumps(value,indent=2)+'\n').encode()


def validate(name):
    path=PurePosixPath(name)
    if (not path.parts or path.as_posix()!=name or path.is_absolute()
            or any(s.startswith('.') for s in path.parts)
            or re.search(r'[\\%?#:\x00-\x1f]',name)):
        raise ValueError('Invalid study path '+name)


def read_at(blobs,commit,path,digest=None):
    validate(path)
    if not re.fullmatch('[0-9a-f]{40}',commit):
        raise ValueError('Invalid source pin')
    raw=blobs.read(commit+':'+path)
    if digest and sha(raw)!=digest:
        raise ValueError('Source hash mismatch '+path)
    return raw


def pin_traces(raw,source):
    prefix=RAW+source['commit']+'/'+source['source'].rsplit('/',1)[0]+'/'
    for folder,count in [('analog',3),('lifecycle',1)]:
        old=(",'"+folder+"/'+name").encode()
        if raw.count(old)!=count:
            raise ValueError('Unexpected fixture raw link implementation')
        raw=raw.replace(old,(",'"+prefix+folder+"/'+name").encode())
    return raw


def compact_sheet(raw):
    stream=io.BytesIO()
    with gzip.GzipFile(fileobj=stream,mode='wb',mtime=0,compresslevel=6) as output:
        output.write(raw)
    return stream.getvalue()


def content_hash(raw,public_path=None):
    if public_path==OVERVIEW_ROUTE:
        from progress_notice import BYTE_BLOCK
        raw=BYTE_BLOCK.sub(b'',raw)
    raw=raw.replace(b'\r\n',b'\n')
    raw=re.sub(rb'<nav aria-label="Main navigation">.*?</nav>',b'',raw,flags=re.S)
    for name in (b'research-stage-facts',b'system-context'):
        raw=re.sub(b'<!-- '+name+b':start -->.*?<!-- '+name+b':end -->',b'',raw,flags=re.S)
    before,closing_tag,after=raw.partition(b'</main>')
    return sha(before.rstrip()+closing_tag+after)


def capture_assets(snapshot,blobs):
    paths={}
    for stage in STAGES:
        folder=CAPTURES+'stage-'+stage[-3:]+'/'
        meta=folder+('capture-run03.json' if stage.endswith('045') else 'capture-final.json')
        if meta not in snapshot.entries:
            continue
        raw=snapshot.read(meta)
        record=json.loads(raw)
        if record['method']!='browser-screenshot' or not record['captures']:
            raise ValueError('Missing browser capture '+meta)
        src=record['source']
        read_at(blobs,src['commit'],src['path'],src['sha256'])
        paths[meta]=sha(raw)
        for shot in record['captures']:
            name=shot['path']
            if not re.fullmatch(r'[\w.-]+\.(png|jpe?g|webp)',name) or not shot['captured_at']:
                raise ValueError('Invalid capture '+name)
            read_at(blobs,snapshot.commit,folder+name,shot['sha256'])
            paths[folder+name]=shot['sha256']
    return paths


def prepare(snapshot,blobs):
    commit=snapshot.commit
    files={n:snapshot.read(LAB+n) for n in UI}
    manifest=json.loads(files['display-manifest.json'])
    data=json.loads(files['display.json'])
    if list(data['notebooks'])!=STAGES:
        raise ValueError('Missing or unexpected stage')
    for name,digest in manifest['inputs'].items():
        read_at(blobs,manifest['producer'],name,digest)
        read_at(blobs,commit,name,digest)
    if set(manifest['outputs'])!={'display.json','system-schematics.zip'}:
        raise ValueError('Unexpected display outputs')
    for name,digest in manifest['outputs'].items():
        if sha(files[name])!=digest:
            raise ValueError('Display derivative mismatch '+name)
    bundle=data['bundle']
    with zipfile.ZipFile(io.BytesIO(files['system-schematics.zip'])) as archive:
        if sorted(archive.namelist())!=sorted(bundle['members']):
            raise ValueError('Missing native dependency')
        for member,digest in bundle['members'].items():
            original=read_at(blobs,bundle['commit'],bundle['prefix']+member,digest)
            if original!=archive.read(member):
                raise ValueError('Incorrect native dependency '+member)
    copies=[]
    pinned=[]
    payloads={}

    def store(path,source,source_commit,raw,public,change):
        validate(path)
        name=PREFIX+path
        if name in payloads or name==MANIFEST:
            raise ValueError('Duplicate output '+name)
        if name.endswith('.html') and name not in ROUTES:
            raise ValueError('Unregistered route '+name)
        copies.append(dict(public_path=name,source_path=source,source_commit=source_commit,
            source_sha256=sha(raw),initial_public_sha256=sha(public),public_sha256=sha(public),
            public_bytes=len(public),transformation=change))
        if name in ROUTES:
            copies[-1]['study_content_sha256']=content_hash(public,name)
        payloads[name]=public

    for path,digest in capture_assets(snapshot,blobs).items():
        key='captures/'+path[len(CAPTURES):]
        data['assets'][key]=dict(source=path,commit=commit,sha256=digest)
    for key,item in data['assets'].items():
        validate(key)
        source,rev=item['source'],item['commit']
        if not source.startswith(ASSETS):
            raise ValueError('Unexpected source '+source)
        raw=read_at(blobs,rev,source,item['sha256'])
        if snapshot.entries.get(source,('',))[0] not in ('100644','100755'):
            raise ValueError('Missing regular source '+source)
        read_at(blobs,commit,source,item['sha256'])
        if key.startswith(('fixture/analog/','fixture/lifecycle/')):
            item['url']=RAW+rev+'/'+quote(source,safe='/')
            pinned.append(dict(item))
            continue
        item['url']='assets/'+key
        public=raw
        change='verbatim'
        if key=='fixture/review.html':
            public=pin_traces(raw,item)
            change='pin four dynamic analog and lifecycle download paths to the accepted raw Git snapshot'
        elif key.startswith('schematic/') and '/svg/' in key:
            public=compact_sheet(raw)
            item['url']+='.gz'
            change='lossless gzip, mtime 0, level 6'
        store(item['url'],source,rev,raw,public,change)
    data['notebooks']={s:'../../history/stages/'+s+'.html' for s in STAGES}
    for name,raw in files.items():
        public=raw
        change='verbatim'
        if name=='display.json':
            public=encode(data)
            change='replace local URLs with public asset, compressed sheet or pinned raw URL, point notebooks to history, append committed captures'
        if name=='style.css':
            public+=b'\n#study nav[aria-label="Main navigation"]{display:flex;gap:1em;flex-wrap:wrap} #study .research-stage-facts{overflow-wrap:anywhere}\n'
            change='style added site navigation and provenance section'
        store(name,LAB+name,commit,raw,public,change)
    result=dict(source_commit=commit,producer=manifest['producer'],stages=STAGES,routes=ROUTES,
        builder_sha256=sha(Path(__file__).read_bytes()),copied_files=copies,pinned_sources=pinned,
        package_bytes=sum(len(b) for b in payloads.values()))
    return payloads,result


def validate_tree(root):
    from build_afton_mission import safe_target
    top=safe_target(root,PREFIX.rstrip('/'))
    if top.exists() and any(p.is_symlink() for p in top.rglob('*')):
        raise ValueError('Symlink in output tree')
    return top


def build(root,lab,source='HEAD'):
    from build_afton_mission import SourceSnapshot
    root=Path(root).resolve()
    snapshot=SourceSnapshot(lab,source)
    with closing(GitBlobs(snapshot.lab)) as blobs:
        payloads,manifest=prepare(snapshot,blobs)
    snapshot.verify_unchanged()
    top=validate_tree(root)
    old=set()
    if (root/MANIFEST).exists():
        old={r['public_path'] for r in json.loads((root/MANIFEST).read_bytes())['copied_files']}|{MANIFEST}
    if top.exists():
        unexpected={p.relative_to(root).as_posix() for p in top.rglob('*') if p.is_file()}-old
        if unexpected:
            raise ValueError('Unowned output: '+str(sorted(unexpected)))
    payloads[MANIFEST]=encode(manifest)
    top.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=top.parent) as temp:
        staged=Path(temp)/'staged'
        backup=Path(temp)/'backup'
        for name,raw in payloads.items():
            path=staged/name[len(PREFIX):]
            path.parent.mkdir(parents=True,exist_ok=True)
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


def record_site_derivatives(root=ROOT,check=False):
    root=Path(root).resolve()
    top=validate_tree(root)
    manifest_path=root/MANIFEST
    manifest=json.loads(manifest_path.read_bytes())
    if manifest['routes']!=ROUTES:
        raise ValueError('Unexpected interconnect routes')
    sources=['scripts/build_research.py','scripts/build_milestone_site.py','research/registry.json',
             'research/hierarchy.json','research/pages.json','scripts/build_interconnect.py',
             'scripts/progress_notice.py','research/mechanical-r2-progress.json']
    manifest['site_postprocessing']=dict(change='Registered stage facts, system context and main navigation on both HTML routes, plus the mechanical progress notice on the engineering overview',
        inputs={p:sha((root/p).read_bytes()) for p in sources if (root/p).is_file()})
    found=set()
    for row in manifest['copied_files']:
        path=row['public_path']
        validate(path)
        if not path.startswith(PREFIX) or path in found:
            raise ValueError('Unexpected interconnect output '+path)
        found.add(path)
        raw=(root/path).read_bytes()
        if path in ROUTES and content_hash(raw,path)!=row['study_content_sha256']:
            raise ValueError('Changed study content '+path)
        if path not in ROUTES and sha(raw)!=row['initial_public_sha256']:
            raise ValueError('Changed study dependency '+path)
        row.update(public_sha256=sha(raw),public_bytes=len(raw))
    actual={p.relative_to(root).as_posix() for p in top.rglob('*') if p.is_file()}
    if found|{MANIFEST}!=actual or not set(ROUTES)<=found:
        raise ValueError('Study dependencies differ from published inventory')
    if check:
        if encode(manifest)!=manifest_path.read_bytes():
            raise ValueError('Interconnect provenance is stale')
    else:
        manifest_path.write_bytes(encode(manifest))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lab',required=True,type=Path)
    parser.add_argument('--root',default=ROOT,type=Path)
    parser.add_argument('--source',default='HEAD')
    args=parser.parse_args()
    record=build(args.root,args.lab,args.source)
    print(record['source_commit'],len(record['copied_files']),'files',record['package_bytes'],'bytes')


if __name__=='__main__':
    main()
