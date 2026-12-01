#!/usr/bin/env python3
"""Sync lab-owned research records from a clean committed lab; preserve website-owned history."""
import argparse
import copy
import hashlib
import json
import re
from pathlib import Path
import subprocess
import sys
from urllib.parse import quote,unquote,urlsplit

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/research-workflow/scripts'))
from model import LINK,load,validate,within,write_json
from research import commit_change


def git(lab,*args):
    return subprocess.check_output(['git',*args],cwd=lab)


def prepare_lab_node(lab,sha,node,notebook_paths,repository):
    """Translate lab-local evidence to immutable publication references."""
    lab=lab.resolve()
    prepared=copy.deepcopy(node)
    for artifact in prepared['artifacts']:
        if 'repository' in artifact: continue
        path=within(lab,artifact['path']).relative_to(lab).as_posix()
        content=git(lab,'show',sha+':'+path)
        if hashlib.sha256(content).hexdigest()!=artifact['sha256']:
            raise ValueError('Committed lab artifact hash mismatch: '+path)
        artifact.update(repository=repository,commit=sha,path=path)
    notebook=node['notebook']
    text=git(lab,'show',sha+':'+notebook).decode()
    def replace(match):
        href=match.group(1)
        url=urlsplit(href)
        if url.scheme or url.netloc or not url.path: return match.group(0)
        target=(lab/notebook).parent/unquote(url.path)
        target=target.resolve()
        if not target.is_relative_to(lab):
            raise ValueError('Notebook link escapes lab: '+href)
        relative=target.relative_to(lab).as_posix()
        if relative in notebook_paths: return match.group(0)
        git(lab,'show',sha+':'+relative) # A published link must identify a committed file.
        if match.group(0).startswith('!'):
            if not repository.startswith('https://github.com/'):
                raise ValueError('Raw image publication needs a GitHub source repository')
            pinned='https://raw.githubusercontent.com/'+repository.removeprefix('https://github.com/').removesuffix('.git')+'/'+sha+'/'+quote(relative)
        else:
            pinned=repository.removesuffix('.git').rstrip('/')+'/blob/'+sha+'/'+quote(relative)
        if url.fragment: pinned+='#'+url.fragment
        whole=match.group(0); start=match.start(1)-match.start()
        return whole[:start]+pinned+whole[start+len(href):]
    return prepared,LINK.sub(replace,text).encode()


def prepare_history(lab,sha,repository):
    incoming=json.loads(git(lab,'show',sha+':research/registry.json'))
    paths={n['notebook'] for n in incoming['nodes']}
    notebooks={}
    nodes=[]
    for node in incoming['nodes']:
        prepared,content=prepare_lab_node(lab,sha,node,paths,repository)
        nodes.append(prepared); notebooks[prepared['notebook']]=content
    incoming['nodes']=nodes
    return incoming,notebooks


def sync(lab,check=False):
    if git(lab,'status','--porcelain').strip():
        raise ValueError('Commit the lab before syncing its research register.')
    sha=git(lab,'rev-parse','HEAD').decode().strip()
    imported=json.loads((ROOT/'research/lab-import.json').read_text())
    project,registry=load(ROOT)
    incoming,notebooks=prepare_history(lab,sha,imported['repository'])
    ids={n['id'] for n in incoming['nodes']}
    old_ids=set(imported['node_ids'])
    if old_ids-ids:
        raise ValueError('Lab removed historical stage IDs; preserve/supersede them upstream before syncing.')
    old,_=prepare_history(lab,imported['commit'],imported['repository'])
    actual={n['id']:n for n in registry['nodes']}
    for expected in old['nodes']:
        if actual.get(expected['id'])!=expected:
            raise ValueError('Lab-owned metadata was edited in the website checkout; reconcile upstream: '+expected['id'])
    edge_key=lambda edge:(edge['from'],edge['to'],edge['relation'])
    actual_edges={edge_key(e):e for e in registry['edges']}
    for expected in old['edges']:
        if actual_edges.get(edge_key(expected))!=expected:
            raise ValueError('Lab-owned edge metadata was edited in the website checkout')
    for path,digest in imported['notebook_sha256'].items():
        if hashlib.sha256(within(ROOT,path).read_bytes()).hexdigest()!=digest:
            raise ValueError('Lab-owned notebook was edited in the website checkout; reconcile it upstream: '+path)
    if sha==imported['commit']:
        return dict(lab_commit=sha,nodes=len(incoming['nodes']),changed=False)
    if check:
        raise ValueError('A newer committed lab register is available; run sync_research.py --lab PATH and rebuild.')
    old_edges={edge_key(e) for e in old['edges']}
    registry=copy.deepcopy(registry)
    registry['nodes']=[n for n in registry['nodes'] if n['id'] not in old_ids]+incoming['nodes']
    registry['edges']=[e for e in registry['edges'] if edge_key(e) not in old_edges]+incoming['edges']
    prior={}
    try:
        for node in incoming['nodes']:
            target=within(ROOT,node['notebook'])
            if not target.is_relative_to(ROOT/'research/notebooks'):
                raise ValueError('Unexpected lab notebook destination')
            prior[target]=target.read_bytes() if target.exists() else None
            target.write_bytes(notebooks[node['notebook']])
        validate(ROOT,project,registry)
        commit_change(ROOT,registry,'sync-lab',dict(before=imported['commit'],after=sha,node_ids=sorted(ids)))
    except Exception:
        for target,content in prior.items():
            if content is None: target.unlink(missing_ok=True)
            else: target.write_bytes(content)
        raise
    imported.update(commit=sha,node_ids=sorted(ids),notebook_sha256={n['notebook']:hashlib.sha256((ROOT/n['notebook']).read_bytes()).hexdigest() for n in incoming['nodes']})
    write_json(ROOT/'research/lab-import.json',imported)
    return dict(lab_commit=sha,nodes=len(ids),changed=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lab',type=Path,required=True)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    try:
        print(json.dumps(sync(args.lab.resolve(),args.check),sort_keys=True))
    except (ValueError,KeyError,OSError,subprocess.CalledProcessError) as error:
        print('error: '+str(error),file=sys.stderr); sys.exit(1)
