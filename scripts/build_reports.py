"""Render committed lab notes and selected research as dependency-free static pages."""
import argparse
import hashlib
import html
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import markdown

DOCS=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--lab',type=Path,default=DOCS.parent/'autonomous-crawler-lab')
args=parser.parse_args();lab=args.lab.resolve()
status=subprocess.check_output(['git','status','--porcelain'],cwd=lab,text=True)
if status.strip():
 raise SystemExit('Commit the lab working tree before publishing reports; report content must match its cited snapshot.')
sha=subprocess.check_output(['git','rev-parse','HEAD'],cwd=lab,text=True).strip()
def docs_source_sha(source):
 pinned=subprocess.check_output(['git','log','-1','--format=%H','--',str(source.relative_to(DOCS))],cwd=DOCS,text=True).strip()
 original=subprocess.check_output(['git','show',pinned+':'+str(source.relative_to(DOCS))],cwd=DOCS)
 if hashlib.sha256(original).digest()!=hashlib.sha256(source.read_bytes()).digest():
  raise SystemExit('Commit the source document before publishing its immutable snapshot: '+str(source.relative_to(DOCS)))
 return pinned
out=DOCS/'experiments';assets=out/'assets';assets.mkdir(parents=True,exist_ok=True)
items=[('mechanics','Mechanics and traction',lab/'notes/mechanics.md',lab/'results/mechanics'),
       ('drive-navigation','Drive, steering and navigation',lab/'notes/drive-navigation.md',lab/'results/drive_navigation'),
       ('mission','Connected motor-energy replay',lab/'notes/mission.md',lab/'results/mission'),
       ('energy-compute','Energy and compute supervision',lab/'notes/energy-compute.md',lab/'results/energy_compute'),
       ('electrical-pcb','Electrical transients and PCB',lab/'notes/electrical-pcb.md',lab/'results/electrical'),
       ('hardware-sources','Crawler and DigiKey shortlist',DOCS/'docs/research/003-v1-hardware-sources.md',None),
       ('power-architecture','Power architecture and pin map',DOCS/'docs/research/004-power-controls-sources.md',None)]
manifest=[]

def frame(title,body):
 return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(title)} — Autonomous Crawler</title><link rel="icon" href="../assets/favicon.png"><link rel="stylesheet" href="../assets/site.css"></head><body><a class="skip" href="#main">Skip to content</a><header class="site-header wrap"><a class="brand" href="../index.html"><img src="../assets/logo.png" alt="" width="42" height="42">Autonomous Crawler</a><nav aria-label="Notebook navigation"><a href="index.html">Experiments</a><a href="../visuals/">3-D gallery</a><a href="../controller/">Controller wiring</a></nav></header><main class="wrap report" id="main">{body}</main><footer class="wrap"><a href="../index.html">Project home</a><a href="https://github.com/pwdel/autonomous-crawler-docs">Documentation repository</a></footer></body></html>'''

for slug,title,source,figdir in items:
 if not source.exists():continue
 text=source.read_text();is_lab=source.is_relative_to(lab); repo='autonomous-crawler-lab' if is_lab else 'autonomous-crawler-docs';base=lab if is_lab else DOCS
 source_commit=sha if is_lab else docs_source_sha(source)
 # Resolve every Markdown relative link against its source, then map to Pages images or GitHub.
 used=set()
 def link(match):
  target=match.group(1)
  if '://' in target or target.startswith('#'):return match.group(0)
  relative,sep,anchor=target.partition('#');file=(source.parent/relative).resolve()
  if file.suffix.lower() in ('.png','.svg') and file.is_file() and file.is_relative_to(lab):
   dest=slug+'-'+file.name;shutil.copy2(file,assets/dest);used.add(file.name);return f'](assets/{dest})'
  if file.is_relative_to(base):return f'](https://github.com/pwdel/{repo}/blob/{source_commit}/{file.relative_to(base).as_posix()}{sep}{anchor})'
  return match.group(0)
 text=re.sub(r'\]\(([^)]+)\)',link,text)
 if is_lab:
  archive=DOCS/'docs/experiments'/(slug+'.md');archive.parent.mkdir(parents=True,exist_ok=True)
  archived=text.replace('](assets/','](../../experiments/assets/')
  provenance=f'Archived from [lab {sha[:12]}](https://github.com/pwdel/{repo}/blob/{sha}/{source.relative_to(base).as_posix()}).\n\n'
  archive.write_text(provenance+archived)
 body=markdown.markdown(text,extensions=['tables','fenced_code','toc'])
 if slug in ('mechanics','drive-navigation','electrical-pcb'):
  mode={'mechanics':'mechanics','drive-navigation':'navigation','electrical-pcb':'pcb'}[slug]
  poster={'mechanics':'crawler','drive-navigation':'navigation','electrical-pcb':'pcb'}[slug]
  end=body.index('</h1>')+5
  callout=f'<p><a href="../visuals/?mode={mode}">Open the interactive 3-D view</a></p><figure><a href="../visuals/?mode={mode}"><img src="../visuals/posters/{poster}.png" alt="Static 3-D rendition from the recorded simulation or native CAD geometry"></a><figcaption>Geometry rendition; use the linked 3-D viewer to orbit and inspect the source model.</figcaption></figure>'
  body=body[:end]+callout+body[end:]
 figures=[]
 if figdir and figdir.exists():figures+=sorted(figdir.glob('*.png'))
 if slug=='electrical-pcb':figures+=list((lab/'pcb').glob('carrier-routed.png'))
 extra=[]
 for file in figures:
  if f'src="assets/{slug}-{file.name}"' in body:continue
  dest=slug+'-'+file.name;shutil.copy2(file,assets/dest)
  extra.append(f'<figure><img src="assets/{dest}" alt="{html.escape(file.stem.replace("-"," ").replace("_"," "))}"></figure>')
 if extra:body+='<h2>Experiment figures</h2>'+''.join(extra)
 sourcepath=source.relative_to(base).as_posix()
 body+=f'<aside class="source-note">Source: <a href="https://github.com/pwdel/{repo}/blob/{source_commit}/{sourcepath}">{html.escape(sourcepath)}</a>.'
 if is_lab:body+=f' Lab snapshot <code>{sha[:12]}</code>. Raw data and inputs are in the lab repository.'
 body+='</aside>'
 (out/(slug+'.html')).write_text(frame(title,body))
 manifest.append(dict(slug=slug,title=title,source=sourcepath,source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),lab_commit=sha if is_lab else None))
listing='<h1>Experiments and engineering notes</h1><p><a href="controller-program.html">Controller-centered experiment program</a> · <a href="../controller/">EXP-001 controller workbench</a> · <a href="../software/">Open-source software platforms</a></p><p><a href="../visuals/">Open the playable 3-D gallery and rendered views</a></p><p>Executed simulations, assumptions, raw evidence and sourced component research. The models have not been calibrated against a physical crawler.</p><div class="report-list">'
for entry in manifest:listing+=f'<a href="{entry["slug"]}.html">{html.escape(entry["title"])}</a>'
listing+='</div><h2>Reproducibility</h2><p>Run scripts, configurations, tests and raw results are kept in the <a href="https://github.com/pwdel/autonomous-crawler-lab">experimentation repository</a>. Each experiment links to the lab commit used for this report.</p>'
(out/'index.html').write_text(frame('Experiment notebook',listing))
(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(f'Generated {len(manifest)} reports from lab {sha[:12]}')
if (DOCS/'research/registry.json').is_file():
 subprocess.run([sys.executable,str(DOCS/'scripts/sync_research.py'),'--lab',str(lab)],check=True)
 subprocess.run([sys.executable,str(DOCS/'scripts/build_research.py')],check=True)
