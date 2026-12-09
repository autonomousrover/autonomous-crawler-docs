#!/usr/bin/env python3
"""Prepare an experiment publication, preserving its explicitly confirmed predecessor."""
import argparse
import copy
from datetime import datetime,timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import sys

from archive_showcase_v3 import archive,GitBatch,REPOSITORY


def plugin_at(path):
    path=Path(path).resolve()
    spec=importlib.util.spec_from_file_location('publication_showcase_contract',path)
    plugin=importlib.util.module_from_spec(spec);spec.loader.exec_module(plugin)
    if not all(hasattr(plugin,name)for name in ['plan_publication','edition_presentation']):raise ValueError('Plugin does not support plan-publication; supply Engineering Story 0.3.1+')
    return plugin


def append_checkpoint(plugin,root,edition):
    """Append immutable source-backed snapshots, never reinterpret them from HEAD."""
    _,registry,_,config,editions,_=plugin.context(root)
    nodes={node['id']:node for node in registry['nodes']}
    plugin.edition_valid(root,edition,nodes,editions[-1] if editions else None)
    plugin.check_history(editions+[edition]);plugin.check_inputs(root,config,editions+[edition])
    if edition['id'] in {item['id'] for item in editions}:raise ValueError('Checkpoint edition already exists')
    relative=f'research/showcases/{edition["id"]}.json'
    destination=root/relative
    if not destination.parent.resolve().is_relative_to(root):raise ValueError('Escaping edition destination')
    destination.parent.mkdir(parents=True,exist_ok=True)
    data=plugin.encoded(edition);reference={'path':relative,'sha256':hashlib.sha256(data).hexdigest()}
    config['editions'].append(reference)
    temporary=root/'research/showcase.json.tmp'
    if temporary.exists() or temporary.is_symlink():raise ValueError('Pending showcase write exists')
    created=False
    try:
        with destination.open('xb') as stream:created=True;stream.write(data)
        with temporary.open('xb') as stream:stream.write(plugin.encoded(config))
        os.replace(temporary,root/'research/showcase.json')
    except Exception:
        if created and reference not in plugin.read(root/'research/showcase.json')['editions']:destination.unlink()
        temporary.unlink(missing_ok=True);raise


def prepare(root,proposal,plugin_script,deployed_commit,deployment_evidence,deployed_at,checkpoint_id,
            preserve=False,recorded_at=None,extra_paths=()):
    root=Path(root).resolve();plugin=plugin_at(plugin_script)
    if not re.fullmatch(r'[a-f0-9]{40}',deployed_commit):raise ValueError('Explicit full deployed commit required')
    if not deployment_evidence.strip():raise ValueError('Confirmed outgoing deployment evidence required')
    deployed_time=plugin.timestamp(deployed_at)
    recorded_at=recorded_at or datetime.now(timezone.utc).isoformat()
    if deployed_time>plugin.timestamp(recorded_at):raise ValueError('Confirmed deployment time follows archival preparation')
    if not re.fullmatch(r'[a-z][a-z0-9-]{0,79}',checkpoint_id):raise ValueError('Invalid checkpoint ID')
    with GitBatch(root) as reader:
        outgoing=json.loads(reader.read(deployed_commit,'research/showcase-selection.json'))
        deployed_registry=json.loads(reader.read(deployed_commit,'research/registry.json'))
        deployed_catalog=json.loads(reader.read(deployed_commit,'research/software.json'))
        cards=copy.deepcopy(outgoing['cards'])
        for card in cards:
            viewer=card['interactive']['path']
            card['interactive']['sha256']=hashlib.sha256(reader.read(deployed_commit,viewer)).hexdigest()
            card['interactive']['source']={'repository':REPOSITORY,'commit':deployed_commit,'path':viewer}
            actual=hashlib.sha256(reader.read(deployed_commit,card['preview']['path'])).hexdigest()
            if actual!=card['preview']['sha256']:raise ValueError('Deployed selection preview does not match deployed Git bytes')
    _,_,_,_,editions,_=plugin.context(root)
    canonical=plugin.presentation(root,cards)
    matching=next((edition['id'] for edition in reversed(editions)
                   if plugin.edition_presentation(root,edition)==canonical),None)
    candidate=copy.deepcopy(proposal)
    candidate['current_confirmed']={'edition_id':matching,'cards':cards}
    plan=plugin.plan_publication(root,candidate)
    checkpoint_created=False
    if preserve and plan['preservation_required'] and matching is None:
        # Reviews/table reconciliation must be finished before writing archives.
        other=[blocker for blocker in plan['blockers'] if blocker!='preserve-current-confirmed']
        if not other:
            archived=archive(root,deployed_commit,checkpoint_id,interactive=True,extra_paths=extra_paths)
            prefix=f'showcase/archive/{checkpoint_id}/'
            try:
                frozen={node['id']:node for node in deployed_registry['nodes']}
                archived_cards=copy.deepcopy(cards)
                manifest=plugin.read(root/(prefix+'archive-manifest.json'))
                artifacts={item['source_path']:item['archive'] for item in manifest['files']}
                for original,card in zip(cards,archived_cards):
                    card['experiment_snapshot']=copy.deepcopy(frozen[card['node_id']])
                    card['preview']=copy.deepcopy(artifacts[original['preview']['path']])
                    viewer=original['interactive']['path']
                    card['interactive']={'path':prefix+viewer,'source':copy.deepcopy(original['interactive']['source']),
                                         'sha256':artifacts[viewer]['sha256']}
                edition={'id':checkpoint_id,'publication_status':'confirmed','published_at':deployed_at,'recorded_at':recorded_at,
                         'date_evidence':deployment_evidence+'; source-backed outgoing checkpoint, not the proposed publication.',
                         'replaces':editions[-1]['id'] if editions else None,
                         'change_summary':'Preserve the confirmed outgoing homepage before the proposed experiment publication.',
                         'source':{'repository':REPOSITORY,'commit':deployed_commit,'path':'index.html'},
                         'homepage_snapshot':archived['homepage_snapshot'],'assets':archived['assets'],
                         'cards':archived_cards,'presentation':canonical,'software_catalog_snapshot':deployed_catalog}
                append_checkpoint(plugin,root,edition)
            except Exception:
                references=plugin.read(root/'research/showcase.json')['editions']
                if not any(ref['path']==f'research/showcases/{checkpoint_id}.json' for ref in references):
                    shutil.rmtree(root/prefix)
                raise
            candidate['current_confirmed']['edition_id']=checkpoint_id
            plan=plugin.plan_publication(root,candidate);checkpoint_created=True
    return plan|{'deployed_source':deployed_commit,'deployment_evidence':deployment_evidence,
                 'checkpoint_created':checkpoint_created,'checkpoint_id':candidate['current_confirmed']['edition_id']}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path('.'))
    parser.add_argument('--plugin-script',required=True,type=Path)
    parser.add_argument('--proposal',required=True,type=Path)
    parser.add_argument('--deployed-commit',required=True)
    parser.add_argument('--deployment-evidence',required=True)
    parser.add_argument('--deployed-at',required=True)
    parser.add_argument('--checkpoint-id',required=True)
    parser.add_argument('--preserve',action='store_true',help='Archive/record outgoing confirmed state automatically when needed')
    parser.add_argument('--extra-path',action='append',default=[])
    args=parser.parse_args()
    try:
        result=prepare(args.root,json.loads(args.proposal.read_text()),args.plugin_script,args.deployed_commit,
                       args.deployment_evidence,args.deployed_at,args.checkpoint_id,preserve=args.preserve,extra_paths=args.extra_path)
        print(json.dumps(result,sort_keys=True));return 0 if result['ready'] else 1
    except (ValueError,KeyError,TypeError,OSError) as error:
        print('error: '+str(error),file=sys.stderr);return 1


if __name__=='__main__':sys.exit(main())
