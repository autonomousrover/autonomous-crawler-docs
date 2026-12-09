"""Build-time publication gate: review new interactive evidence and freeze outgoing UI.
A prepared build is never itself a confirmation of deployment.
"""
import json,subprocess,sys
from pathlib import Path

def interactive_candidates(nodes,baseline_nodes):
 def executed(n):
  return n['status']in('completed','failed','superseded') and any(a['path'].endswith('.html')for a in n['artifacts'])
 already={n['id']for n in baseline_nodes if executed(n)}
 return {n['id']for n in nodes if executed(n)and n['id']not in already}

def validate_declarations(required,declarations):
 by_id={}
 for declaration in declarations:
  ident=declaration['node_id']
  if ident in by_id:raise ValueError('Duplicate experiment publication declaration: '+ident)
  by_id[ident]=declaration
 for ident in required:
  declaration=by_id.get(ident,{})
  if declaration.get('major')is not True or not isinstance(declaration.get('interactive'),dict)or not declaration['interactive'].get('path')or not declaration['interactive'].get('source'):
   raise ValueError('New interactive evidence needs an explicit major interactive declaration: '+ident)
 return by_id

def enforce(root,registry,check=False):
 root=Path(root);path=root/'research/publication-plan.json'
 if not path.exists():raise ValueError('Missing required experiment publication plan')
 config=json.loads(path.read_text());baseline=json.loads(subprocess.check_output(['git','show',config['baseline_commit']+':research/registry.json'],cwd=root));required=interactive_candidates(registry['nodes'],baseline['nodes'])
 validate_declarations(required,config['publication_experiments'])
 selection=json.loads((root/'research/showcase-selection.json').read_text());proposal={k:config[k]for k in ['publication_experiments','reviews','software_reconciled']};proposal['cards']=selection['cards']
 # Import by script path also supports ordinary `python scripts/build_research.py`.
 sys.path.insert(0,str(root/'scripts'))
 from prepare_experiment_publication import prepare
 deployed=config['confirmed_deployment'];plan=prepare(root,proposal,root/'tools/engineering-story/scripts/showcase.py',deployed['commit'],deployed['evidence'],deployed['at'],deployed['checkpoint_id'],preserve=not check,extra_paths=deployed.get('extra_paths',()))
 if not plan['ready']:raise ValueError('Publication gate blocked: '+', '.join(plan['blockers']))
 if plan['checkpoint_created']:
  pages_path=root/'research/pages.json';pages=json.loads(pages_path.read_text());edition=json.loads((root/'research/showcases'/f"{plan['checkpoint_id']}.json").read_text());owners=[c['node_id']for c in edition['cards']]
  for artifact in [edition['homepage_snapshot']]+edition['assets']:
   if artifact['path'].endswith('.html'):pages['pages'].setdefault(artifact['path'],owners)
  pages_path.write_text(json.dumps(pages,indent=2)+'\n')
 return plan
