"""Bounded native verification driver. Two total attempts, with failures retained."""
import datetime, hashlib, json, os, subprocess, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
base=root/'docs/architecture/gaphor-pilot/native'
base.mkdir(parents=True,exist_ok=True)
existing=sorted(base.glob('attempt-*'))
if len(existing)>=2:
    raise SystemExit('One initial attempt and one correction exhausted; no further runs authorized')
out=base/f'attempt-{len(existing)+1}'
out.mkdir()
app=Path(os.environ['GAPHOR_APP'])
model=root/'docs/architecture/gaphor-pilot/rover-perception.gaphor'
env=dict(os.environ, PERCEPTION_MODEL=str(model), PERCEPTION_RESULT=str(out))
record={'attempt':len(existing)+1,'correction_maximum':1,'started_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),'app':str(app),'input_sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'commands':[],'status':'failed'}
try:
    commands=[[str(app),'exec',str(root/'scripts/verify_portable_perception.py')],[str(app),'export','-f','svg','-o',str(out/'svg'),str(out/'roundtrip.gaphor')],[str(app),'export','-f','png','-o',str(out/'png'),str(out/'roundtrip.gaphor')]]
    for i,command in enumerate(commands):
        result=subprocess.run(command,cwd=root,env=env,capture_output=True,text=True,timeout=90)
        (out/f'command-{i+1}.stdout.txt').write_text(result.stdout)
        (out/f'command-{i+1}.stderr.txt').write_text(result.stderr)
        record['commands'].append({'argv':command,'exit_code':result.returncode})
        if result.returncode:
            raise RuntimeError(f'Native command {i+1} failed: {result.stderr[-1200:]}')
        if i==0 and not (out/'native-result.json').is_file():
            raise RuntimeError('Native execution produced no result manifest')
    assert len(list((out/'svg').rglob('*.svg')))==7, 'Expected seven native SVG exports'
    assert len(list((out/'png').rglob('*.png')))==7, 'Expected seven native PNG exports'
    record['status']='pass'
except Exception as exc:
    record['error']=str(exc)
finally:
    record['finished_at']=datetime.datetime.now(datetime.timezone.utc).isoformat()
    record['artifacts']={str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.rglob('*')) if p.is_file()}
    (out/'manifest.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(record,indent=2))
sys.exit(0 if record['status']=='pass' else 1)
