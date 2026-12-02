#!/usr/bin/env python3
"""Freeze a committed homepage and its selected interactive asset trees."""
import argparse
import hashlib
from html import escape,unescape
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urljoin,urlsplit

BASE='https://pwdel.github.io/autonomous-crawler-docs/'


def archive(root,commit,ident,interactive=False):
    root=Path(root).resolve()
    if not re.fullmatch(r'[a-z][a-z0-9-]{0,79}',ident):raise ValueError('Invalid edition ID')
    destination=root/'showcase/archive'/ident
    if destination.exists():raise ValueError('Archive already exists; preserve old editions')
    paths=subprocess.check_output(['git','ls-tree','-r','--name-only',commit],cwd=root,text=True).splitlines()
    prefixes=['assets/']
    explicit={'index.html'}
    if interactive:
        prefixes+=['engineering/assets/','controller/']
        explicit.update({'engineering/packaging.html','engineering/loaded.html','engineering/electronics.html','showcase/demos/cad.html','showcase/demos/cad.js'})
        selection=json.loads(subprocess.check_output(['git','show',commit+':research/showcase-selection.json'],cwd=root))
        for card in selection['cards']:
            preview=Path(card['preview']['path'])
            if preview.is_absolute() or '..' in preview.parts:raise ValueError('Unsafe preview path')
            explicit.add(preview.as_posix())
    selected=[p for p in paths if p in explicit or any(p.startswith(prefix) for prefix in prefixes)]
    selected=[p for p in selected if '/tests/' not in p]
    missing=explicit-set(selected)
    if missing:raise ValueError('Committed archive inputs missing: '+str(missing))
    # Freeze exact source separately. Rebase non-asset navigation so old links
    # open canonical notebooks rather than nonexistent copies inside the archive.
    destination.mkdir(parents=True)
    assets=[];sources=[]
    for path in selected:
        original=subprocess.check_output(['git','show',commit+':'+path],cwd=root)
        content=original
        if path.endswith('.html'):
            def rebase(match):
                value=unescape(match[2]);url=urlsplit(value)
                if not value or value.startswith('#') or url.scheme or url.netloc:return match[0]
                normalized=urljoin('https://archive.invalid/'+path,value)
                target=urlsplit(normalized).path.lstrip('/')
                if target in selected:return match[0]
                return match[1]+escape(urljoin(BASE+path,value),quote=True)+match[3]
            content=re.sub(r'(href=[\"\'])(.*?)([\"\'])',rebase,content.decode()).encode()
        target=destination/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(content)
        record={'path':target.relative_to(root).as_posix(),'sha256':hashlib.sha256(content).hexdigest()}
        assets.append(record)
        sources.append({'source_path':path,'source_sha256':hashlib.sha256(original).hexdigest(),'archive':record})
    raw=destination/'original-homepage.html.txt'
    raw.write_bytes(subprocess.check_output(['git','show',commit+':index.html'],cwd=root))
    assets.append({'path':raw.relative_to(root).as_posix(),'sha256':hashlib.sha256(raw.read_bytes()).hexdigest()})
    manifest=destination/'archive-manifest.json'
    manifest.write_text(json.dumps({'repository':'https://github.com/pwdel/autonomous-crawler-docs','commit':commit,'method':'Exact assets; HTML non-asset hrefs rebased to canonical site. Original homepage bytes retained separately.','files':sources},indent=2)+'\n')
    assets.append({'path':manifest.relative_to(root).as_posix(),'sha256':hashlib.sha256(manifest.read_bytes()).hexdigest()})
    homepage=next(a for a in assets if a['path']==str((destination/'index.html').relative_to(root)))
    return {'homepage_snapshot':homepage,'assets':[a for a in assets if a!=homepage]}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path('.'));p.add_argument('--commit',required=True);p.add_argument('--id',required=True);p.add_argument('--interactive',action='store_true')
    a=p.parse_args();print(json.dumps(archive(a.root,a.commit,a.id,a.interactive)))
