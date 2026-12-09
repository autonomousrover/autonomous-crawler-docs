"""Register the already published R2 replay, then select it for the existing gallery."""
from pathlib import Path
import copy,datetime,hashlib,json
ROOT=Path(__file__).resolve().parents[2];ID='mechanical-r2-publication-v1';DOCS='https://github.com/pwdel/autonomous-crawler-docs';PUB='7df62f6563ade7d93494e9bd37ceb69fa14e15f9'
def read(p):return json.loads((ROOT/p).read_text())
def write(p,v):(ROOT/p).write_text(json.dumps(v,indent=2)+'\n')
def configure():
 registry=read('research/registry.json');assert not any(n['id']==ID for n in registry['nodes'])
 evidence='research/evidence/r2-ai-review-20261208/ui-verified/';cap=read(evidence+'capture-audit.json');assert cap['status']=='passed' and cap['inventory_rows']==823
 paths=['engineering/assets/mechanical-r2-preview/exploded-desktop.png','engineering/assets/mechanical-r2-preview/provenance.json']+[evidence+p for p in ['mobile-viewer.jpg','capture-audit.json','provenance.json','source.json','toolchain.json','cleanup.json']]
 artifacts=[{'path':p,'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest(),'description':'Existing published recorded-result replay/capture evidence; no new engineering execution'} for p in paths]
 artifacts.append({'path':'engineering/mechanical-r2/index.html','repository':DOCS,'commit':PUB,'sha256':hashlib.sha256((ROOT/'engineering/mechanical-r2/index.html').read_bytes()).hexdigest(),'description':'Immutable previously published recorded-result viewer'})
 visuals=[]
 for name in ['mobile-viewer.jpg']:
  c=next(c for c in cap['captures'] if c['path']==name);visuals.append({'kind':'screenshot','artifact':evidence+name,'alt':'Actual R2 recorded assembly on mobile, with views and section controls; mechanical checks remain failed.','caption':'Actual sandboxed Chromium replay capture, not a new CAD or physical test.','raw_artifacts':[evidence+'capture-audit.json',evidence+'provenance.json'],'capture':{'source':{'repository':DOCS,'commit':cap['source'],'path':'engineering/mechanical-r2/index.html'},'captured_at':c['captured_at'],'method':'browser-screenshot','tool':{'name':'Playwright (sandbox-enabled unbranded Chromium)','version':'1.65.2'},'context':'Recorded056 result replay; no engineering qualification.'}})
 node={'id':ID,'title':'Unfinished Mechanical R2 assembly and AI task review','stage':'analysis','status':'completed','evidence_kind':'documentation','created_at':'2026-12-09T02:28:18Z','updated_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'question':'Can the existing unfinished R2 assembly, failed checks, parts and AI task lessons be inspected without implying mechanical acceptance?','outcome':'Previously published replay exposes four views, sectioning, 823 parts rows and six failed study cases. Hosted UI48211139575 passed18control checks and15distinct pinned input checks. The mechanical design remains unqualified; publication completion is separate from engineering completion.','notebook':'research/notebooks/'+ID+'.md','software':[{'name':'Node.js','version':'26.13.1','role':'Actual recorded-result capture runtime','evidence':evidence+'toolchain.json'},{'name':'Playwright','version':'1.65.2','role':'Actual sandbox-enabled Chromium replay capture','evidence':evidence+'toolchain.json'}],'parts':[],'sources':[{'repository':DOCS,'commit':PUB,'path':'engineering/ai-mechanical-review.html'},{'repository':DOCS,'commit':'7fd175113f8d8f4e90c5769b8faf0772fae113b3','path':evidence+'capture-audit.json'},{'repository':DOCS,'commit':PUB,'path':'research/sources/r2-ai-review-20261208/selected-chat-analysis.json'}],'artifacts':artifacts,'metadata_notes':'Retrospective documentation registration of the already deployed December8 R2 publication, not a new experiment or rerun. Producing056 native data remains immutable3c6a9e56c2b2158010849db401d04a96ad3782e5. Capture versions above are later replay tools, not inferred CAD versions. Approved single3500mAh standard2S battery. No physical hardware measured.','next_steps':'Engineering remains paused. Proposed recovery freezes the BOM, finishes one subassembly/gate at a time and bounds diagnostics; these proposals have not fixed or validated the vehicle.','visuals':visuals}
 registry['nodes'].append(node);registry['edges'].append({'from':'integrated-engineering-publication-v1','to':ID,'relation':'informs','rationale':'Later documentary replay publication follows earlier visual publication practice; neither grants mechanical or physical acceptance.'});write('research/registry.json',registry)
 notebook=ROOT/node['notebook'];notebook.write_text('''# Unfinished Mechanical R2 assembly and AI task review

This retrospectively records the existing December8 publication, not new CAD work. [Interactive result](../../engineering/mechanical-r2/index.html) · [Mechanical and AI task analysis](../../engineering/ai-mechanical-review.html) · [Saved preview](../../engineering/mechanical-r2-preview.html).

## Question

Can readers inspect the unfinished R2 result, parts and AI task lessons without mistaking publication for mechanical acceptance?

## Hypothesis

A bounded documentary replay and explicit failed-check labels can expose useful progress without closing engineering gates.

## Inputs and assumptions

Use only the previously published056 packet, the original capture48211139575, immutable source hashes and selected final/user chat analysis. No new hardware, CAD or physics run.

## Procedure

Replay the existing assembly with the pinned browser/runtime, verify input hashes and representative controls, and publish source-linked parts, limitations and task analysis. The earlier capture provenance records actual versions, times and cleanup.

## Observations and raw results

Hosted actual UI run48211139575 used Node26.13.1, Playwright1.65.2 and sandbox-enabled unbranded Chromium161.0.8206.0. Rotation, four views, section, search and locate,823inventory rows, six case selectors, visibility/reset and mobile layout passed. Fifteen immutable input files were verified; source hashes, capture times, original provider ZIP and cleanup are preserved in [capture provenance](../evidence/r2-ai-review-20261208/ui-verified/provenance.json). Later browser appearance does not establish engineering acceptance.

## Failures and exclusions

The recorded056 result contains three equipment decks, supports, component/PCB models, wiring, one3500mAh standard2S pack and solar roof. All six declared study cases failed. Three unintended rigid overlaps, invalid native queries and STEP correspondence remain unresolved. Fit, service, manufacturing, production review, loaded-platform behaviour and physical qualification remain open. No measurement, fabrication or new native run is reported here.

## Interpretation

The coupled component research, support design, wiring, enclosure and validation work lacked a small frozen deliverable and diagnostic stopping rule. Available AI budget was exhausted without closing the original gates. Mesh size was not established as the immediate cause. The linked analysis preserves the small native-state failure and distinguishes proposals from proven remedies.

## Limitations

Publication does not establish fit, manufacture, loaded behaviour or physical qualification. The task recommendations have not been adopted or validated as a vehicle fix.

## Next steps

Freeze one BOM, compare at most two enclosures and finish one removable subassembly and acceptance gate at a time. Separate rigid solids, flexible route envelopes and display meshes. Bound each diagnostic by a hypothesis, decision value and time/token/iteration limit. These are recommendations, not a successful vehicle fix. Research remains paused.
''')
 notebook.write_text(notebook.read_text().replace('../../engineering/','https://pwdel.github.io/autonomous-crawler-docs/engineering/'))
 hierarchy=read('research/hierarchy.json');hierarchy['classifications'][ID]={'kind':'reference','milestones':['product-rover','system-vehicle'],'rationale':'Inspect the existing failed mechanical result and task lessons; documentary publication does not close fit/manufacturing/physical gates.'};write('research/hierarchy.json',hierarchy)
 pages=read('research/pages.json')
 for p in ['engineering/mechanical-r2/index.html','engineering/mechanical-r2-preview.html','engineering/ai-mechanical-review.html']:pages['pages'][p]=[ID]
 write('research/pages.json',pages)
 sources=read('research/source-map.json')
 for p in ['research/sources/r2-ai-review-20261208/selected-chat-analysis.json','docs/research/010-r2-ai-mechanical-review.md',node['notebook']]:sources['sources'][p]=[ID]
 sources['sources']['research/r2-homepage.json']=[ID];write('research/source-map.json',sources)
 previous=read('research/r2-homepage.json');previous.pop('section_html',None);previous.update(placement='demonstrations gallery, lead card',featured_selection_unchanged=False,publication_node=ID,retired_standalone_source=PUB);write('research/r2-homepage.json',previous)
 selection=read('research/showcase-selection.json');assert [c['node_id'] for c in selection['cards']]==['junction-carrier-046','pi-service-priority-042','afton-solar-mission-038','afton-imagery-route-030'];selection['id']='mechanical-r2-curated-20261208';selection['cards']=[read('tools/r2-curation/card.json')]+selection['cards'][:3];write('research/showcase-selection.json',selection)
 plan=read('research/publication-plan.json');plan['confirmed_deployment']={'commit':PUB,'at':'2026-12-09T02:28:18Z','checkpoint_id':'pre-curated-r2-20261208','extra_paths':['results/afton','results/afton72','results/afton72-v2'],'evidence':'GitHub Pages deployment8397733675 succeeded at7df62f6563ade7d93494e9bd37ceb69fa14e15f9 on2026-12-09T02:28:18Z. https://api.github.com/repos/pwdel/autonomous-crawler-docs/deployments/8397733675/statuses ; main run48212474441 and live receipt saved in prior checkpoint.'};plan['publication_experiments']=[p for p in plan['publication_experiments'] if p['node_id']!='integrated-engineering-publication-v1']+[{'node_id':ID,'major':True,'interactive':selection['cards'][0]['interactive']}];plan['reviews']=[p for p in plan['reviews'] if p['node_id']!='integrated-engineering-publication-v1']+[{'node_id':ID,'decision':'feature','rationale':'Lead the existing four-card gallery with the current unfinished mechanical assembly and task review. Retain wiring, useful-work budgeting and solar mission; photographed trail stays in its five-phase Afton series. Remove the separate long R2 section. Preserve the actual outgoing deployed homepage and its complete viewer/dependency closure.'}];plan['software_reconciled']=True;write('research/publication-plan.json',plan)
 for p in ['engineering/mechanical-r2/index.html','engineering/ai-mechanical-review.html']:
  path=ROOT/p;s=path.read_text();import re;s=re.sub(r'<p class="hint">The expandable stage facts above identify.*?</p>','',s);path.write_text(s)
 # The publication gate validates proposed notebook destinations before the full
 # site build, so render the new notebook with the normal renderer first.
 import sys
 sys.path.insert(0,str(ROOT/'tools/research-workflow/scripts'))
 from render import stage_page
 output=ROOT/read('research/project.json')['output'];target=output/'stages'/f'{ID}.html';target.parent.mkdir(parents=True,exist_ok=True)
 target.write_text(stage_page(ROOT,node,registry,output))
if __name__=='__main__':configure()
