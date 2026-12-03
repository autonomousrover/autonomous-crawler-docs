"""Copy the committed mission replay and its exact data, preserving existing pages."""
import argparse,hashlib,json
from pathlib import Path
from build_afton_mission import SourceSnapshot,safe_target
ROOT=Path(__file__).resolve().parents[1]

def build(lab):
 source=SourceSnapshot(lab);rows=[]
 # Raw route curves remain pinned in the lab. Mirror viewer dependencies, exact
 # mission ledgers and previews without importing any original photos.
 prefixes=('web/afton72/','results/afton72-v2/','results/afton72/','results/afton-power-budget/','results/afton72-captures/')
 for name in sorted(source.entries):
  if not name.startswith(prefixes):continue
  if name.endswith('.csv') and not name.startswith('results/afton72/'):continue
  if name.startswith('results/afton72/') and not name.endswith(('viewer-data.json','mission.svg','execution-failure.txt','recovery-manifest.json','summary.json','.csv')):continue
  public='engineering/afton72/'+name.removeprefix('web/afton72/') if name.startswith('web/') else name
  raw=source.read(name);target=safe_target(ROOT,public);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
  rows.append(dict(source_path=name,public_path=public,source_sha256=hashlib.sha256(raw).hexdigest(),public_sha256=hashlib.sha256(raw).hexdigest()))
 source.verify_unchanged()
 manifest=dict(source_repository='https://github.com/pwdel/autonomous-crawler-lab',source_commit=source.commit,copied_files=rows,
  boundary='Byte-exact data/downloads copied from immutable lab commit; site navigation may decorate HTML later.')
 (ROOT/'engineering/afton72/publication-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 print('Published local replay dependencies from',source.commit,len(rows),'files')
def record_site_derivatives(root=ROOT,check=False):
 root=Path(root);target=root/'engineering/afton72/publication-manifest.json'
 manifest=json.loads(target.read_text())
 rows=[]
 for item in manifest['copied_files']:
  row=dict(item)
  row['public_sha256']=hashlib.sha256((root/row['public_path']).read_bytes()).hexdigest()
  if row['source_sha256']!=row['public_sha256'] and not row['public_path'].endswith('.html'):
   raise ValueError('Unexpected modified mission dependency: '+row['public_path'])
  rows.append(row)
 if check:
  if rows!=manifest['copied_files']:raise ValueError('Mission derivative hashes are stale')
 else:
  manifest['copied_files']=rows
  manifest['site_transformation']='scripts/build_research.py adds primary navigation,stage facts and milestone context to HTML only.'
  target.write_text(json.dumps(manifest,indent=2)+'\n')

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--lab',type=Path,required=True);build(p.parse_args().lab)
