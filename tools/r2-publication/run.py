"""Hosted publication rendering only; unchanged shared Pages policy."""
from pathlib import Path
import hashlib,json,os,subprocess,sys,tempfile,urllib.request
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
OUT=Path(os.environ["RUNNER_TEMP"])/"r2-publication-evidence"
def write(n,d):OUT.mkdir(exist_ok=True);(OUT/n).write_text(json.dumps(d,indent=2)+"\n")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def child():
 assert os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted"
 scratch=Path(os.environ["TMPDIR"]);tools=scratch/"runtime";tools.mkdir()
 from html.parser import HTMLParser
 from urllib.parse import urlsplit,unquote
 class Images(HTMLParser):
  def __init__(self,route):super().__init__();self.paths=[];self.route=route
  def handle_starttag(self,t,a):
   d=dict(a);u=urlsplit(d.get("src",""))
   if t=="img" and u.path and not u.scheme and not u.netloc:
    path=((ROOT/self.route).parent/unquote(u.path)).resolve();assert path.is_relative_to(ROOT)
    self.paths.append("/"+path.relative_to(ROOT).as_posix())
 paths=[]
 for route in ["index.html","history/graph.html"]:
  images=Images(route);images.feed((ROOT/route).read_text());paths.extend(images.paths)
 subprocess.run(["git","-c","gc.auto=0","sparse-checkout","add","--stdin"],input="\n".join(sorted(set(paths)))+"\n",text=True,cwd=ROOT,check=True)
 p=json.loads((HERE/"runtime-pins.json").read_text());node=p["node"];name=f"node-v{node}-linux-x64.tar.xz";archive=scratch/name
 with urllib.request.urlopen("https://nodejs.org/dist/v"+node+"/"+name,timeout=30) as r,archive.open("xb") as f:
  count=0
  while b:=r.read(1048576):
   count+=len(b);assert count<=64*1024*1024;f.write(b)
 assert sha(archive)==p["node_archive_sha256"]
 subprocess.run(["tar","-xJf",str(archive),"-C",str(tools)],check=True);archive.unlink()
 bin=tools/name.removesuffix(".tar.xz")/"bin";env={**os.environ,"PATH":str(bin)+":"+os.environ["PATH"],"PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD":"1","npm_config_cache":str(scratch/"npm-cache")}
 assert subprocess.check_output([bin/"node","--version"],text=True).strip()=="v"+node
 subprocess.run([str(bin/"npm"),"--prefix",str(tools),"install","--no-save","--no-package-lock","--ignore-scripts","--no-fund","--no-audit","playwright-core@"+p["playwright"]],env=env,check=True)
 package=tools/"node_modules/playwright-core";assert sha(package/"lib/coreBundle.js")==p["playwright_bundle_sha256"]
 from install_chromium import install_snapshot
 browser,digest,version=install_snapshot(p["chromium"],scratch,tools,OUT);assert digest==p["chromium"]["archive_sha256"]
 write("toolchain.json",{"node":node,"node_archive_sha256":p["node_archive_sha256"],"playwright":p["playwright"],"chromium_version":version,"chromium_archive_sha256":digest,"chromium_executable_sha256":sha(browser),"browser_brand":"unbranded Chromium","research_execution":False})
 alias=Path(os.environ["R2_ALIAS_ROOT"])/"scratch";alias.symlink_to(scratch,target_is_directory=True)
 browser_env={**env,**dict.fromkeys(("TMPDIR","TMP","TEMP"),str(alias)),"MECHANICAL_R2_OWNED_BROWSER":str(browser),"R2_PLAYWRIGHT":str(package)}
 subprocess.run([str(bin/"node"),"--require",str(HERE/"owned_browser_group.cjs"),str(HERE/"capture.cjs"),str(ROOT),str(OUT)],env=browser_env,check=True,timeout=420)
def main():
 assert os.environ.get("GITHUB_RUN_ATTEMPT")=="1","New source/run required; no retry"
 OUT.mkdir(exist_ok=False);launcher=ROOT/"tools/pages-dispatch-v0.8.0/scripts/job_dispatch.py";policy=ROOT/"configs/pages-dispatch-policy.json"
 assert sha(launcher)=="517c65631de83c6cda2888d627b73a36398658af0cdf1cd1ef61271d9ef1f604"
 assert sha(policy)=="12ccda62bc573d85c306944df271e160747b75fa0bb5764f70314649c4400ea8"
 assert subprocess.check_output(["git","rev-parse","HEAD"],text=True,cwd=ROOT).strip()==os.environ["GITHUB_SHA"]
 write("source.json",{"source_commit":os.environ["GITHUB_SHA"],"run":os.environ["GITHUB_RUN_ID"],"attempt":1,"new_cad_or_research_run":False,"files":{p:sha(ROOT/p) for p in ["index.html","engineering/mechanical-r2/index.html","engineering/mechanical-r2/app.js","engineering/mechanical-r2/style.css","engineering/ai-mechanical-review.html","assets/showcase.js","assets/site.css","scripts/package_pages.py","scripts/pages_transport_runtime.js"]}})
 args=["--workspace",str(ROOT),"--policy",str(policy)]
 check=subprocess.run([sys.executable,"-B",str(launcher),"check",*args],capture_output=True,text=True)
 (OUT/"admission.json").write_text(check.stdout);assert check.returncode==0,"Shared admission denied"
 job="r2-ui-"+os.environ["GITHUB_RUN_ID"]+"-a1"
 with tempfile.TemporaryDirectory(prefix="r2-",dir="/tmp") as alias:
  result=subprocess.run([sys.executable,"-B",str(launcher),"run",*args,"--job-id",job,"--",sys.executable,"-B",str(HERE/"run.py"),"--child"],env={**os.environ,"R2_ALIAS_ROOT":alias},capture_output=True,text=True)
 (OUT/"terminal.json").write_text(result.stdout)
 if result.stderr:(OUT/"controller-stderr.log").write_text(result.stderr[:32768])
 terminal=json.loads(result.stdout)
 cleanup={"scratch_removed":None,"owned_group_alive":None,"reservation_present":None,"short_alias_removed":not Path(alias).exists()}
 if terminal.get("scratch_path"):
  scratch=Path(terminal["scratch_path"]);jobdir=scratch.parent
  assert jobdir.name==job
  cleanup["scratch_removed"]=not scratch.exists()
  for name in ("checkpoint.json","output.log"):
   file=jobdir/name
   if file.is_file():
    b=file.read_bytes();assert len(b)<=4194304;(OUT/name).write_bytes(b)
  active=Path(json.loads(check.stdout)["state_root"])/"active.json"
  if active.exists():cleanup["reservation_present"]=job in json.loads(active.read_bytes())
 if terminal.get("process_group"):
  try:os.killpg(terminal["process_group"],0);cleanup["owned_group_alive"]=True
  except ProcessLookupError:cleanup["owned_group_alive"]=False
  except PermissionError:pass
 write("cleanup.json",cleanup)
 if result.returncode==0:assert cleanup=={"scratch_removed":True,"owned_group_alive":False,"reservation_present":False,"short_alias_removed":True},cleanup
 write("result.json",{"run":os.environ["GITHUB_RUN_ID"],"source":os.environ["GITHUB_SHA"],"exit_code":result.returncode,"terminal":terminal,"research_run":False,"accounting":"All install/browser files in owned scratch; short alias removed; default shared state and unchanged Pages policy."})
 raise SystemExit(result.returncode)
if __name__=="__main__":
 if "--child" in sys.argv:child()
 else:main()
