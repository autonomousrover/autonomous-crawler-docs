"""Copy only verified visualization exports from a committed lab snapshot."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

DOCS = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--lab',type=Path,default=DOCS.parent/'autonomous-crawler-lab')
args = parser.parse_args(); lab = args.lab.resolve()
if subprocess.check_output(['git','status','--porcelain'],cwd=lab,text=True).strip():
    raise SystemExit('Commit the lab before syncing gallery assets.')
sha = subprocess.check_output(['git','rev-parse','HEAD'],cwd=lab,text=True).strip()
target = DOCS/'visuals/data'; target.mkdir(parents=True,exist_ok=True)
manifest = json.loads((lab/'results/visuals/manifest.json').read_text())
manifest['lab_commit'] = sha
for kind in ('mechanics','navigation'):
    for entry in manifest[kind]:
        source = lab/'results/visuals'/entry['file']; destination = target/entry['file']
        destination.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(source,destination)
        entry['sha256'] = hashlib.sha256(source.read_bytes()).hexdigest()
shutil.copy2(lab/'pcb/carrier.glb',target/'carrier.glb')
shutil.copy2(lab/'pcb/glb-metadata.json',target/'pcb-metadata.json')
posters = DOCS/'visuals/posters'; posters.mkdir(parents=True,exist_ok=True)
poster_manifest = json.loads((lab/'results/visuals/posters/manifest.json').read_text())
for name in ('crawler','rollover','navigation'):
    source = lab/'results/visuals/posters'/f'{name}.png'
    if hashlib.sha256(source.read_bytes()).hexdigest() != poster_manifest['posters'][name]['image_sha256']:
        raise SystemExit(f'Poster source hash mismatch: {name}')
    shutil.copy2(source,posters/f'{name}.png')
pcb_poster = json.loads((lab/'pcb/poster-metadata.json').read_text())
if hashlib.sha256((lab/'pcb/carrier-3d.png').read_bytes()).hexdigest() != pcb_poster['rendered_image_sha256']:
    raise SystemExit('PCB poster source hash mismatch')
shutil.copy2(lab/'pcb/carrier-3d.png',posters/'pcb.png')
(target/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
provenance = {
    'lab_commit':sha,
    'mechanics':'Reproduced native MuJoCo geometry poses; every original CSV sample and summary checked by the exporter.',
    'navigation':'Recorded kinematic trajectory; display wheel spin derived from travel, not measured contact physics.',
    'pcb':'Native KiCad GLB, bare carrier with copper/pads/mask/silkscreen; no assembled modules.',
    'browser':'Three.js 0.187.0, locally bundled; playback interpolates recordings and does not rerun physics.',
    'static_renders':{'simulation':poster_manifest,'pcb':pcb_poster},
    'data_sha256':{str(p.relative_to(target)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(target.rglob('*')) if p.is_file()},
    'notes':f'https://github.com/pwdel/autonomous-crawler-lab/blob/{sha}/notes/visual-replays.md'
}
existing = DOCS/'visuals/provenance.json'
existing.write_text(json.dumps(provenance,indent=2)+'\n')
print(f'Synced {len(manifest["mechanics"])} mechanics and {len(manifest["navigation"])} navigation replays plus PCB from {sha[:12]}')
