#!/usr/bin/env python3
"""One-time import of committed lab history plus the site's historical research stages."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
REPO='https://github.com/pwdel/autonomous-crawler-docs'
LAB_REPO='https://github.com/pwdel/autonomous-crawler-lab'
SITE='https://pwdel.github.io/autonomous-crawler-docs'
sys.path.insert(0,str(ROOT/'tools/research-workflow/scripts'))
from model import load,validate,write_json
from research import commit_change,now

SPECS=[
 ('project-provenance','Original research, source preservation and project questions','research','adfdef4',
  ['docs/research/001-initial-codex-research.md','docs/research/002-context-preservation.md','docs/engineering-handoff.md','docs/requirements.md','docs/architecture.md','docs/hardware.md'],
  'What user goals, earlier proposals and source gaps define the project?',
  'Preserved the six-turn Codex source and distinguished user requirements, assistant hypotheses and missing earlier material.',
  'Earlier performance, range and price claims remain unverified; original ChatGPT material and the earlier vehicle plan were not supplied.'),
 ('v1-scope','V1 scope and two-repository research structure','requirements','84182d5',
  ['docs/engineering-handoff.md','docs/requirements.md','docs/architecture.md','README.md'],
  'Which V1 platform and repository boundaries were authorized?',
  'Recorded ESP32 primary, Wi-Fi/GNSS, externally switched secondary Pi and separate public lab/documentation repositories.',
  'Specific hardware revisions, physical interfaces and performance remain to be measured.'),
 ('v1-hardware-shortlist','Manufacturer-sourced crawler and electronics shortlist','research','de6ef43',
  ['docs/research/003-v1-hardware-sources.md'],
  'Which exact crawler, ESP32 and GNSS candidates can be investigated without conflating variants?',
  'Recorded manufacturer geometry, catalog identities, board-revision differences, GNSS limitations and procurement gaps.',
  'Candidate parts were not purchased or validated; distributor HTTP 403 prevented live stock/price verification. Historical prices are not current quotes.'),
 ('v1-power-architecture','Sourced power, watchdog and signal-allocation proposal','design','05b74a3',
  ['docs/research/004-power-controls-sources.md'],
  'How should always-on logic, externally switched compute and independent actuator permission be separated?',
  'Recorded candidate external regulator/switch/watchdog/measurement functions and the proposed logical interface contracts.',
  'This is sourced design research, not a fabricated protection circuit or bench validation.'),
 ('v1-notebook-publication','First published executed engineering notebook','documentation','de6ef43',
  ['scripts/build_reports.py','experiments/manifest.json','docs/verification.md'],
  'Can executed model notes and raw evidence be published with source-snapshot provenance?',
  'Published mechanics, drive/navigation, energy/compute, electrical/carrier and mission reports from committed lab evidence.',
  'Publication does not calibrate the numerical models against an actual crawler.'),
 ('v1-browser-gallery','Recorded 3-D gallery and static renditions publication','documentation','ecd21f7',
  ['visuals/provenance.json','visuals/index.html','visuals/src/player.js','scripts/sync_visuals.py','package-lock.json','package.json'],
  'Can users inspect native recorded motion and CAD while retaining their provenance and limitations?',
  'Published all 21 mechanics and eight navigation replays, native KiCad carrier GLB, four source-backed renditions and six scientific plots.',
  'Three.js playback interpolates recorded states; it does not rerun physics or demonstrate a working physical vehicle.'),
 ('v1-controller-guide','ESP32 steering/throttle bench proposal and interactive command model','design','3bebb33',
  ['docs/research/005-controller-bench-sources.md','docs/controller-verification.md','controller/wiring.json','controller/index.html','controller/control-model.js','scripts/build_controller_diagrams.py'],
  'What simple proposed bench wiring and local command model can clarify steering/throttle integration?',
  'Published sourced candidate wiring, schematic/breadboard diagrams and a tested browser-side command state model.',
  'No compiled/flashed firmware, actual controller, power circuit or real stopping behavior is claimed. Owned chassis revision remains unconfirmed.')
]


def git(root,*args):
    return subprocess.check_output(['git',*args],cwd=root)


def main(lab):
    project,registry=load(ROOT)
    if registry['nodes']:
        raise SystemExit('Site registry already exists; use sync_research.py for later lab updates.')
    if git(lab,'status','--porcelain').strip():
        raise SystemExit('Commit the lab before importing its historical register.')
    lab_sha=git(lab,'rev-parse','HEAD').decode().strip()
    lab_registry=json.loads(git(lab,'show',lab_sha+':research/registry.json'))
    registry=copy.deepcopy(lab_registry)
    for node in registry['nodes']:
        (ROOT/node['notebook']).write_bytes(git(lab,'show',lab_sha+':'+node['notebook']))
    parts={p['name']:p for n in registry['nodes'] for p in n['parts']}
    for ident,title,stage,ref,paths,question,outcome,limits in SPECS:
        ref=git(ROOT,'rev-parse',ref).decode().strip()
        date=git(ROOT,'show','-s','--format=%cI',ref).decode().strip()
        selected=git(ROOT,'ls-tree','-r','--name-only',ref,'--',*paths).decode().splitlines()
        if not selected:
            raise ValueError('No source evidence for '+ident+' at '+ref)
        artifacts=[dict(repository=REPO,commit=ref,path=p,description=p,
                        sha256=hashlib.sha256(git(ROOT,'show',ref+':'+p)).hexdigest()) for p in selected]
        node=dict(id=ident,title=title,stage='analysis' if stage=='documentation' else stage,status='completed',evidence_kind='documentation',
            created_at=date,updated_at=date,question=question,outcome=outcome,next_steps='Follow the registered measurement plan; preserve source snapshots and historical tool metadata.',
            notebook=f'research/notebooks/{ident}.md',parts=[],software=[],artifacts=artifacts,
            sources=[dict(repository=REPO,commit=ref,path=selected[0])],
            metadata_notes='Retrospective source-backed import. Dates identify committed evidence. Authoring/generator runtime versions were not recorded for this historical stage; no numerical or physical execution is inferred.',
            links=[])
        if ident in ('v1-hardware-shortlist','v1-controller-guide'):
            node['parts']=[copy.deepcopy(p) for name,p in parts.items() if name.startswith(('Redcat','ESP32','SparkFun'))]
        if ident=='v1-power-architecture':
            node['parts']=[copy.deepcopy(p) for name,p in parts.items() if name.startswith(('ESP32','Raspberry','TI '))]
        if ident=='v1-controller-guide':
            node['parts'] += [dict(name='INJORA MB100-G2 brushed ESC candidate',revision='G2, not MB100/NANO; installation unconfirmed',
                product_url='https://www.injora.com/products/injora-mb100-g2-waterproof-brushed-esc-40a-for-1-24-1-18-rc-crawler-scx24-ax24-trx4m',
                manual_url='https://cdn.shopify.com/s/files/1/0279/0034/6416/files/MB100-G2_Instruction_Manual.pdf?v=1777273600'),
                dict(name='TI SN74AHCT125 buffer candidate',revision='PDIP N package in proposed bench guide',product_url='https://www.ti.com/product/SN74AHCT125',manual_url='https://www.ti.com/lit/ds/symlink/sn74ahct125.pdf')]
            node['links']=[dict(label='Original controller guide',url=SITE+'/controller/')]
        if ident=='v1-browser-gallery':
            package=json.loads(git(ROOT,'show',ref+':package.json'))
            node['software']=[dict(name=name,version=version,role='pinned browser/build dependency',evidence='package.json and lockfile at '+ref)
                              for group in ('dependencies','devDependencies') for name,version in package.get(group,{}).items()]
            node['metadata_notes'] += ' Library/build dependency versions are from the committed lock; original Node process version was not preserved.'
            node['links']=[dict(label='Recorded gallery',url=SITE+'/visuals/')]
        if ident=='v1-notebook-publication':
            node['links']=[dict(label='Original experiment index',url=SITE+'/experiments/')]
        refs='\n'.join('[Original source: '+p+']('+REPO+'/blob/'+ref+'/'+p+')' for p in selected)
        (ROOT/node['notebook']).write_text(f'''# {title}

## Question
{question}

## Hypothesis
Retrospective reconstruction, not a preregistration: preserving original sources and explicit evidence boundaries makes the next engineering decision auditable.

## Inputs and assumptions
Use the pinned original documents and catalog/manual references. Earlier assistant proposals and manufacturer specifications are distinct from physical measurements.

## Procedure
Read the original stage at commit `{ref}`. Reproduction/generation procedures, where applicable, remain in its committed source. Unrecorded historical authoring tools are disclosed rather than guessed.

## Observations and raw results
{outcome}

{refs}

## Failures and exclusions
Retain source gaps, conflicting variants, unavailable distributor checks and all original stated limitations. No physical trial is inferred from publication.

## Interpretation
{outcome}

## Limitations
{limits}

## Next steps
Follow the graph into the relevant lab evidence and planned measurements. Record new results as new stages, preserving original IDs and tool snapshots.
''')
        registry['nodes'].append(node)
    timestamp=now()
    environment={'captured_at':timestamp,'python':platform.python_version(),
                 'node':subprocess.check_output(['node','--version'],text=True).strip().removeprefix('v'),
                 'plugin_runtime':json.loads((ROOT/'tools/research-workflow/PROVENANCE.json').read_text()),
                 'lab_snapshot':lab_sha,'scope':'Environment captured for research organization and validation, not assigned retrospectively to older experiments.'}
    environment_path='research/evidence/organization-environment-2026-12-01.json'
    write_json(ROOT/environment_path,environment)
    node=dict(id='research-site-organization-v1',title='Research notebook, graph and navigation organization',stage='analysis',status='completed',evidence_kind='documentation',
        created_at=timestamp,updated_at=timestamp,question='How can research stages, evidence and planned work be navigated without losing earlier public URLs?',
        outcome='Organized the existing research register and generated stage-linked notebook/navigation views; scientific results remain unchanged.',
        next_steps='Use new/amend/link for future stages, sync the committed lab and rebuild/verify the site before publication.',
        notebook='research/notebooks/research-site-organization-v1.md',parts=[],
        software=[dict(name=name,version=environment[name.lower()],role='organization/test runtime',evidence=environment_path) for name in ['Python','Node']],
        sources=[dict(repository=LAB_REPO,commit=lab_sha,path='research/registry.json')],
        artifacts=[dict(path=environment_path,sha256=hashlib.sha256((ROOT/environment_path).read_bytes()).hexdigest(),description='Actual organization environment and vendored plugin provenance')],
        metadata_notes='Administrative/documentation stage; no hardware used. Historical execution versions are preserved on their own stage records.',links=[])
    (ROOT/node['notebook']).write_text('''# Research notebook, graph and navigation organization

## Question
How can both repositories preserve research lineage, exact stage facts and navigable publication?

## Hypothesis
One lab-owned research register plus website-owned publication records can preserve stable IDs, raw evidence and existing URLs.

## Inputs and assumptions
The clean committed lab register and existing website Git history are the inputs. No new simulation or physical result is inferred.

## Procedure
Install the local Research Workflow plugin and five project agents. Import committed lab notebooks, register earlier documentation, verify hashes against Git objects, build history and attach stage facts to existing routes.

## Observations and raw results
The generated history exposes notebook, tool/version, part/manual, source/artifact and predecessor/successor links. Validation outputs are recorded in the migration verification note and CI.

## Failures and exclusions
Historical unknown versions remain explicit. Existing untracked duplicate files are outside this migration and were left untouched. Old source gaps and failed experimental outcomes remain in the register.

## Interpretation
This is organization and provenance work, not new evidence of vehicle performance.

## Limitations
Scientific adequacy still needs evidence review; missing historical metadata cannot be reconstructed from today's installed tools.

## Next steps
Add new experimental stages in the lab, commit its evidence, sync and rebuild the website, and verify publication.
''')
    registry['nodes'].append(node)
    def edge(a,b,reason):
        registry['edges'].append(dict(**{'from':a,'to':b},relation='informs',rationale=reason))
    for a,b,reason in [
      ('project-provenance','v1-scope','Preserved user requirements and source gaps frame V1 scope.'),
      ('v1-scope','lab-foundation','Authorized separate executable lab and documentation roles.'),
      ('v1-scope','v1-hardware-shortlist','The ESP32/Wi-Fi/GNSS scope frames candidate component research.'),
      ('v1-scope','v1-power-architecture','The ESP32 primary and switched secondary compute scope frames the proposed power contract.'),
      ('v1-power-architecture','v1-hardware-shortlist','The later committed shortlist reviews exact module and board constraints against the proposed interface contract.'),
      ('v1-power-architecture','lab-electrical-v1','Circuit experiments explore the documented power/stop assumptions.'),
      ('v1-power-architecture','lab-carrier-layout-v1','Logical interfaces inform the preliminary carrier routing.'),
      ('lab-mechanics-v1','v1-notebook-publication','The published notebook cites committed model evidence.'),
      ('lab-drive-navigation-v1','v1-notebook-publication','Drive/navigation raw outcomes remain traceable from the report.'),
      ('lab-energy-compute-v1','v1-notebook-publication','Energy/compute assumptions and failures are published.'),
      ('lab-electrical-v1','v1-notebook-publication','Electrical transients and console evidence inform the report.'),
      ('lab-carrier-layout-v1','v1-notebook-publication','Preliminary CAD remains explicitly bounded in publication.'),
      ('lab-mission-replay-v1','v1-notebook-publication','The report distinguishes energy replay from a full digital twin.'),
      ('v1-notebook-publication','v1-browser-gallery','The gallery provides visual inspection alongside existing reports.'),
      ('lab-recorded-replays-v1','v1-browser-gallery','All recorded cases feed the browser gallery.'),
      ('lab-native-pcb-glb-v1','v1-browser-gallery','The native bare-board export feeds the orbitable viewer.'),
      ('lab-static-renditions-v1','v1-browser-gallery','Headless views remain available without interactive rendering.'),
      ('v1-hardware-shortlist','v1-controller-guide','Exact chassis and board interfaces frame the bench proposal.'),
      ('v1-power-architecture','v1-controller-guide','The simplified guide preserves unresolved independent watchdog/stop requirements.'),
      ('v1-browser-gallery','research-site-organization-v1','Existing gallery URLs receive registered stage facts and graph navigation.'),
      ('v1-controller-guide','research-site-organization-v1','The controller page is registered with its actual evidence boundary.')]:
        edge(a,b,reason)
    project.update(output='history',repositories=[dict(role='documentation',url=REPO),dict(role='lab',url=LAB_REPO)])
    write_json(ROOT/'research/project.json',project)
    validate(ROOT,project,registry)
    commit_change(ROOT,registry,'historical-site-import',{'lab_commit':lab_sha,'node_ids':[n['id'] for n in registry['nodes']]})
    pages={
      'history/index.html':['research-site-organization-v1'],
      'history/graph.html':['research-site-organization-v1'],
      'index.html':['project-provenance','research-site-organization-v1'],
      '404.html':['research-site-organization-v1'],
      'controller/index.html':['v1-controller-guide'],
      'visuals/index.html':['v1-browser-gallery','lab-recorded-replays-v1','lab-native-pcb-glb-v1','lab-static-renditions-v1'],
      'experiments/index.html':['v1-notebook-publication'],
      'experiments/mechanics.html':['lab-mechanics-v1'],
      'experiments/drive-navigation.html':['lab-drive-navigation-v1'],
      'experiments/energy-compute.html':['lab-energy-compute-v1'],
      'experiments/electrical-pcb.html':['lab-electrical-v1','lab-carrier-layout-v1'],
      'experiments/mission.html':['lab-mission-replay-v1'],
      'experiments/hardware-sources.html':['v1-hardware-shortlist'],
      'experiments/power-architecture.html':['v1-power-architecture']}
    write_json(ROOT/'research/pages.json',dict(schema_version=1,pages=pages))
    source_map={}
    for p in git(ROOT,'ls-files').decode().splitlines():
        if p.startswith('docs/') and p.endswith('.md'):
            owner='v1-scope'
            if 'research/001-' in p or 'research/002-' in p: owner='project-provenance'
            elif '003-' in p: owner='v1-hardware-shortlist'
            elif '004-' in p: owner='v1-power-architecture'
            elif 'controller' in p: owner='v1-controller-guide'
            elif 'docs/experiments/' in p:
                slug=Path(p).stem
                owner={'mechanics':'lab-mechanics-v1','drive-navigation':'lab-drive-navigation-v1','energy-compute':'lab-energy-compute-v1','electrical-pcb':'lab-electrical-v1','mission':'lab-mission-replay-v1'}.get(slug,'v1-notebook-publication')
            source_map[p]=[owner]
    write_json(ROOT/'research/source-map.json',dict(schema_version=1,sources=source_map))
    write_json(ROOT/'research/lab-import.json',dict(schema_version=1,repository=LAB_REPO,commit=lab_sha,node_ids=[n['id'] for n in lab_registry['nodes']],notebook_sha256={n['notebook']:hashlib.sha256(git(lab,'show',lab_sha+':'+n['notebook'])).hexdigest() for n in lab_registry['nodes']}))
    print(f'Imported {len(registry["nodes"])} stages and {len(registry["edges"])} edges from lab {lab_sha[:12]}')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lab',type=Path,required=True)
    main(parser.parse_args().lab.resolve())
