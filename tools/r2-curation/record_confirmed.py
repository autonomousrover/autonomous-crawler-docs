"""Record one already confirmed Pages edition; invoked only inside hosted guard."""
from pathlib import Path
import copy,datetime,hashlib,json,re,subprocess,sys

def record(root,confirmation):
 root=Path(root);sys.path.insert(0,str(root/'scripts'))
 from prepare_experiment_publication import plugin_at,append_checkpoint
 from archive_showcase_v3 import archive,GitBatch,REPOSITORY
 def read(p):return json.loads((root/p).read_text())
 def api(p):return json.loads(subprocess.check_output(['gh','api','repos/pwdel/autonomous-crawler-docs/'+p]))
 commit=confirmation['source'];ident=confirmation['edition_id'];deployment=confirmation['deployment_id']
 assert re.fullmatch(r'[a-f0-9]{40}',commit) and ident=='mechanical-r2-curated-20261208'
 deployed=api('deployments/'+str(deployment));statuses=api('deployments/'+str(deployment)+'/statuses')
 assert deployed['sha']==commit and deployed['environment']=='github-pages' and statuses[0]['state']=='success'
 assert statuses[0]['environment_url'].rstrip('/')=='https://pwdel.github.io/autonomous-crawler-docs'
 at=statuses[0]['created_at'];assert at==confirmation['published_at']
 plugin=plugin_at(root/'tools/engineering-story/scripts/showcase.py')
 _,_,_,_,editions,_=plugin.context(root)
 if any(e['id']==ident for e in editions):
  current=next(e for e in editions if e['id']==ident);assert current['source']['commit']==commit and current['published_at']==at
  return
 assert editions[-1]['id']=='pre-curated-r2-20261208'
 with GitBatch(root) as reader:
  selection=json.loads(reader.read(commit,'research/showcase-selection.json'));registry=json.loads(reader.read(commit,'research/registry.json'));catalog=json.loads(reader.read(commit,'research/software.json'))
  cards=copy.deepcopy(selection['cards'])
  for card in cards:
   viewer=card['interactive']['path'];card['interactive']['sha256']=hashlib.sha256(reader.read(commit,viewer)).hexdigest();card['interactive']['source']={'repository':REPOSITORY,'commit':commit,'path':viewer}
   assert hashlib.sha256(reader.read(commit,card['preview']['path'])).hexdigest()==card['preview']['sha256']
 assert selection['id']==ident and cards[0]['node_id']=='mechanical-r2-publication-v1'
 canonical=plugin.presentation(root,cards)
 archived=archive(root,commit,ident,interactive=True,extra_paths=('results/afton','results/afton72','results/afton72-v2'))
 prefix=f'showcase/archive/{ident}/';manifest=read(prefix+'archive-manifest.json');artifacts={i['source_path']:i['archive'] for i in manifest['files']};nodes={n['id']:n for n in registry['nodes']};frozen=copy.deepcopy(cards)
 for original,card in zip(cards,frozen):
  card['experiment_snapshot']=copy.deepcopy(nodes[card['node_id']]);card['preview']=copy.deepcopy(artifacts[original['preview']['path']]);viewer=original['interactive']['path'];card['interactive']={'path':prefix+viewer,'source':copy.deepcopy(original['interactive']['source']),'sha256':artifacts[viewer]['sha256']}
 edition={'id':ident,'publication_status':'confirmed','published_at':at,'recorded_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'date_evidence':f'GitHub Pages deployment {deployment} confirmed source {commit} at {at}; https://api.github.com/repos/pwdel/autonomous-crawler-docs/deployments/{deployment}/statuses','replaces':editions[-1]['id'],'change_summary':'Place the unfinished R2 replay in the established four-card gallery, link the AI task analysis, and preserve the replaced homepage. Engineering remains paused and all mechanical gates remain open.','source':{'repository':REPOSITORY,'commit':commit,'path':'index.html'},'homepage_snapshot':archived['homepage_snapshot'],'assets':archived['assets'],'cards':frozen,'presentation':canonical,'software_catalog_snapshot':catalog}
 append_checkpoint(plugin,root,edition)
 pages=read('research/pages.json');owners=[c['node_id'] for c in frozen]
 for artifact in [edition['homepage_snapshot']]+edition['assets']:
  if artifact['path'].endswith('.html'):pages['pages'].setdefault(artifact['path'],owners)
 (root/'research/pages.json').write_text(json.dumps(pages,indent=2)+'\n')
 plan=read('research/publication-plan.json');plan['confirmed_deployment']={'commit':commit,'at':at,'checkpoint_id':ident,'extra_paths':['results/afton','results/afton72','results/afton72-v2'],'evidence':edition['date_evidence']};(root/'research/publication-plan.json').write_text(json.dumps(plan,indent=2)+'\n')
