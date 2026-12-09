"""Guarded hosted source preparation; no CAD, simulation or main-branch write."""
from pathlib import Path
import base64,hashlib,json,os,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'));import pages_dispatch as pd
OUT=Path(os.environ['RUNNER_TEMP'])/'pages-research-evidence'
def git(*a,env=None):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=ROOT,env=env,text=True).strip()
def child():
 assert os.environ['RUNNER_ENVIRONMENT']=='github-hosted' and git('rev-parse','HEAD')==os.environ['GITHUB_SHA']
 subprocess.run([sys.executable,'-B','-m','unittest','discover','-s','tests','-p','test_archive_pinned_external.py','-v'],cwd=ROOT,check=True)
 subprocess.run([sys.executable,'-B','-m','unittest','discover','-s','tests','-p','test_pages_package.py','-v'],cwd=ROOT,check=True)
 confirmation=ROOT/'tools/r2-curation/confirmed.json'
 if confirmation.exists():
  from record_confirmed import record
  record(ROOT,json.loads(confirmation.read_text()))
 from configure import configure
 if not any(n['id']=='mechanical-r2-publication-v1' for n in json.loads((ROOT/'research/registry.json').read_text())['nodes']):configure()
 subprocess.run([sys.executable,'-B','scripts/build_research.py'],cwd=ROOT,check=True,env={**os.environ,'GIT_NO_LAZY_FETCH':'1'})
 changed=git('status','--porcelain=v1','--untracked-files=all')
 # Generated sites, documented publication inputs and frozen archives only.
 names=git('ls-files','--modified','--others','--exclude-standard','-z').split('\0');names=[p for p in names if p]
 assert all(p=='index.html' or p.split('/')[0] in {'research','history','systems','engineering','showcase','software','review'} for p in names),names
 assert all(not p.startswith('tools/') for p in names)
 if names:subprocess.run(['git','add','--',*names],cwd=ROOT,check=True)
 record={'source':os.environ['GITHUB_SHA'],'run':os.environ['GITHUB_RUN_ID'],'new_native_or_simulation_runs':0,'paths':names,'tree':git('write-tree'),'outgoing_source':json.loads(confirmation.read_text())['source'] if confirmation.exists() else '7df62f6563ade7d93494e9bd37ceb69fa14e15f9','local_or_remote_limits_changed':False}
 pd.write_json(OUT/'prepared.json',record)
 env={**os.environ,'GIT_CONFIG_COUNT':'3','GIT_CONFIG_KEY_0':'user.name','GIT_CONFIG_VALUE_0':'github-actions[bot]','GIT_CONFIG_KEY_1':'user.email','GIT_CONFIG_VALUE_1':'41898282+github-actions[bot]@users.noreply.github.com','GIT_CONFIG_KEY_2':'http.https://github.com/.extraheader','GIT_CONFIG_VALUE_2':'AUTHORIZATION: basic '+base64.b64encode(('x-access-token:'+os.environ['GH_TOKEN']).encode()).decode()}
 branch='refs/heads/publish/paused-status-20261206';assert git('ls-remote','origin',branch,env=env).split()[0]==os.environ['GITHUB_SHA']
 if names:subprocess.run(['git','commit','-m','Prepare generated curated R2 homepage and outgoing archive'],cwd=ROOT,env=env,check=True)
 commit=git('rev-parse','HEAD');pd.write_json(OUT/'prepared-commit.json',{'commit':commit,**record})
 if commit!=os.environ['GITHUB_SHA']:subprocess.run(['git','push','origin','HEAD:'+branch],cwd=ROOT,env=env,check=True)
 assert git('ls-remote','origin',branch,env=env).split()[0]==commit
 pd.write_json(OUT/'push.json',{'commit':commit,'branch':branch,'verified':True,'main_untouched':True,'draft_checkpoint_only':True,'package_gate_pending':True})
 site=Path(os.environ['TMPDIR'])/'curation-package-check';proc=subprocess.run([sys.executable,'-B','scripts/package_pages.py','--output',str(site),'--source',commit],cwd=ROOT,capture_output=True,text=True,env={**os.environ,'GIT_NO_LAZY_FETCH':'1'});(OUT/'package-preflight.log').write_text((proc.stdout+proc.stderr)[-32768:])
 from collections import defaultdict
 groups=defaultdict(lambda:defaultdict(int));largest=[]
 for f in site.rglob('*'):
  if f.is_file():
   rel=f.relative_to(site).as_posix();size=f.stat().st_size;group='/'.join(rel.split('/')[:3]) if rel.startswith('showcase/archive/') else rel.split('/')[0];groups[group][f.suffix]+=size;largest.append({'path':rel,'bytes':size})
 manifest=site/'assets/pages-transport-manifest.json';counts=json.loads(manifest.read_text())['counts'] if manifest.exists() else {}
 pd.write_json(OUT/'package-shape.json',{'source':commit,'exit_code':proc.returncode,'counts':counts,'by_group_extension':dict(groups),'largest_files':sorted(largest,key=lambda x:x['bytes'],reverse=True)[:60],'cap':900000000,'draft_pushed_not_deployed':True})
 assert proc.returncode==0,'Package preflight failed; durable draft retained, main untouched'
 assert site.is_relative_to(Path(os.environ['TMPDIR'])) and (site/'.pages-package-owned.json').is_file();shutil.rmtree(site)

def main():
 assert os.environ['GITHUB_RUN_ATTEMPT']=='1';OUT.mkdir(exist_ok=False)
 assert pd.sha256(ROOT/pd.LAUNCHER)==pd.VENDOR_HASHES[pd.LAUNCHER]
 assert pd.sha256(ROOT/pd.POLICY)=='12ccda62bc573d85c306944df271e160747b75fa0bb5764f70314649c4400ea8'
 sys.path.insert(0,str(ROOT/pd.LAUNCHER.parent));from job_dispatch import main as dispatch
 pd.guard(dispatch,ROOT,OUT,'hydrate-docs','r2-curate-'+os.environ['GITHUB_RUN_ID']+'-hydrate',os.environ['GITHUB_SHA'])
 opts=['--workspace',str(ROOT),'--policy',str(ROOT/pd.POLICY)];ad=pd.invoke(dispatch,['check',*opts],OUT/'curate-admission.json');assert ad['launcher_exit']==0 and ad['status']=='ready'
 t=pd.invoke(dispatch,['run',*opts,'--job-id','r2-curate-'+os.environ['GITHUB_RUN_ID']+'-prepare','--',sys.executable,'-B',str(Path(__file__).resolve()),'--child'],OUT/'curate-terminal.json')
 if t.get('checkpoint'):
  cp=Path(t['checkpoint'])
  for name,p in [('curate-checkpoint.json',cp),('curate-output.log',cp.with_name('output.log'))]:
   if p.is_file():shutil.copyfile(p,OUT/name)
 if t.get('scratch_path'):pd.write_json(OUT/'curate-cleanup.json',{'scratch_removed':not Path(t['scratch_path']).exists()})
 assert t['status']=='succeeded' and t['exit_code']==0 and t['reason'] is None and not Path(t['scratch_path']).exists(),t
if __name__=='__main__':
 if '--child' in sys.argv:child()
 else:main()
