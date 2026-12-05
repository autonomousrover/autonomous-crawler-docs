"""Publish the existing EXP-001 recording; rendering never executes its model."""
import csv
from html import escape as e
import hashlib
import json
from pathlib import Path
import platform

ROOT=Path(__file__).resolve().parents[1]
DATA=Path('research/evidence/controller-replay')
FIGURES=Path('controller/assets/results')
EXPLANATIONS={
    'startup':('Startup stays inhibited','Both recorded events are disarmed with no output pulse and permit false. The two events share time zero; neither is hidden.'),
    'neutral-synchronization':('Neutral before arming','Fresh neutral requests reach the armed state at 3000 ms. A neutral pulse is a model request, not evidence of a stopped motor.'),
    'throttle-and-release':('Bounded throttle, then release','The requested ESC pulse rises to 1600 µs and returns to 1500 µs on release. No speed, torque or distance was modeled.'),
    'link-loss':('Command gap latches timeout','After the last fresh request at 3000 ms, timeout appears at 3250 ms. Reconnection leaves the state latched in timeout with a neutral request.'),
    'late-receive':('A late packet cannot renew an expired command','A receive-first call at 4000 ms remains in timeout with a 1500 µs neutral request. There are no recorded samples between the preceding row and this event.'),
    'physical-stop':('Stop reclosure does not rearm','Opening the modeled switch inhibits pulses and permit. Reclosing it leaves the model disarmed with permit false. No physical switch was exercised.'),
    'soft-stop':('Software stop keeps neutral pulses','The model enters stopped at 3100 ms, requests 1500 µs and keeps permit true. This is not a motor-power cutoff.'),
    'invalid-traffic':('Rejected traffic does not extend freshness','Three invalid/duplicate/out-of-order requests are rejected. Timeout still occurs at 3250 ms; every rejected event remains in the table.')
}


def load_recording(root=ROOT):
    origin=json.loads((root/DATA/'SOURCE.json').read_text())
    for name,item in origin['files'].items():
        raw=(root/DATA/name).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=item['sha256']:
            raise ValueError('Archived replay hash mismatch: '+name)
    raw_rows=list(csv.DictReader((root/DATA/'events.csv').read_text().splitlines()))
    rows=[dict(row,time_ms=int(row['time_ms']),esc_us=float(row['esc_us']) if row['esc_us'] else None,
               servo_us=float(row['servo_us']) if row['servo_us'] else None,
               permit=row['permit']=='true') for row in raw_rows]
    summary=json.loads((root/DATA/'summary.json').read_text())
    if {r['scenario'] for r in rows}!={s['id'] for s in summary['scenarios']}:
        raise ValueError('Trace and summary cases differ')
    return rows,summary,origin


def results_body(rows,summary,origin):
    manifest=json.loads((ROOT/DATA/'run-manifest.json').read_text())
    body='<h1>EXP-001 · Visual results</h1><p class="eyebrow">Recorded host replay · eight cases · '+str(len(rows))+' event rows</p>'
    body+='<p>Read the actual command-model outputs below. This is a visual publication of the saved run, <strong>not a new simulation</strong>. No ESP32, radio, motor, electrical circuit or moving vehicle was tested.</p>'
    body+=f'<p>Original execution: <strong>Node {e(manifest["node"])}</strong>, {e(manifest["executed_at"])}. <a href="../history/stages/controller-command-replay-001.html">Experimental notebook and exact versions</a> · <a href="../history/stages/controller-results-visuals-v1.html">Visual publication provenance</a>.</p>'
    body+='<p><a href="../review/">Screenshots and visual index of all resulting work</a> · <a href="index.html">Controller diagrams and workbench</a> · <a href="../experiments/controller-program.html">Next experiments and focused graph</a></p>'
    body+='<nav aria-label="Recorded cases">'+' · '.join(f'<a href="#{case["id"]}">{e(EXPLANATIONS[case["id"]][0])}</a>' for case in summary['scenarios'])+'</nav>'
    body+='<h2>How to read the traces</h2><p>Each figure shows requested ESC pulse (µs), permit (0/1) and model state against synthetic time (ms). Points are recorded events. Step lines only guide the eye between events; they are not additional observations. Missing pulses are inhibited, never replaced by zero. Cases are independent and each includes its own initial synchronization. Startup has two events at the same time, so use its table to distinguish them.</p>'
    for case in summary['scenarios']:
        key=case['id'];selected=[r for r in rows if r['scenario']==key];title,explanation=EXPLANATIONS[key]
        body+=f'<section id="{key}" data-case="{key}" class="result-case"><h2>{e(title)}</h2><p><strong>{"Acceptance checks met" if case["passed"] else "Acceptance failure"}.</strong> {e(explanation)}</p><figure><a href="assets/results/{key}.svg"><img src="assets/results/{key}.svg" alt="{e(title)}: recorded ESC request, permit and state versus synthetic milliseconds" width="1200" height="660" loading="lazy"></a><figcaption>{len(selected)} events. <a href="assets/results/{key}.svg">Full-size SVG</a> · <a href="assets/results/{key}.png">PNG download</a></figcaption></figure>'
        body+='<p>Declared checks: '+', '.join(e(name.replace('_',' '))+': '+('passed' if value else 'failed') for name,value in case['checks'].items())+'.</p>'
        body+=f'<details><summary>Inspect all {len(selected)} recorded events for this case</summary><div class="software-table-wrap"><table class="software-table"><thead><tr><th>Time (ms)</th><th>Action</th><th>State</th><th>ESC (µs)</th><th>Steering (µs)</th><th>Permit</th><th>Accepted</th></tr></thead><tbody>'
        for i,row in enumerate(selected):
            pulse=lambda value:'Inhibited' if value is None else f'{value:g}'
            body+=f'<tr data-event-row="{key}-{i}"><td>{row["time_ms"]}</td><td>{e(row["action"])}</td><td>{e(row["state"])}</td><td>{pulse(row["esc_us"])}</td><td>{pulse(row["servo_us"])}</td><td>{str(row["permit"]).lower()}</td><td>{e(row["accepted"]) or "—"}</td></tr>'
        body+='</tbody></table></div></details></section>'
    base=f'{origin["repository"]}/blob/{origin["commit"]}/'
    body+='<h2>Raw evidence and reproduction</h2><ul>'
    for name,item in origin['files'].items():
        body+=f'<li><a href="{base+item["source_path"]}">{e(name)} at the producing lab snapshot</a> · <a href="../{DATA/name}">byte-identical local copy</a></li>'
    body+='</ul><p>Rendering environment and input/output hashes: <a href="assets/results/render-manifest.json">figure manifest</a>. Source times and values are preserved; these visualizations add no measurements.</p>'
    return body


def render_figures(root=ROOT):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    rows,summary,origin=load_recording(root)
    out=root/FIGURES;out.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'svg.fonttype':'none','svg.hashsalt':'exp001-recorded-results'})
    states=['disarmed','sync','armed','timeout','hardware-stop','stopped']
    for case in summary['scenarios']:
        key=case['id'];r=[row for row in rows if row['scenario']==key]
        t=[row['time_ms'] for row in r]
        fig,axes=plt.subplots(3,1,figsize=(12,6.6),sharex=True,height_ratios=[2,1,1.4],layout='constrained')
        fig.suptitle(EXPLANATIONS[key][0]+' | '+key,weight='bold',fontsize=15)
        pulse=[float('nan') if row['esc_us'] is None else row['esc_us'] for row in r]
        axes[0].step(t,pulse,where='post',color='#285c44');axes[0].plot(t,pulse,'.',color='#285c44',markersize=3)
        axes[0].set_ylabel('ESC request (µs)');axes[0].set_ylim(1475,1625);axes[0].axhline(1500,color='#777',ls=':',lw=.8)
        if all(row['esc_us'] is None for row in r): axes[0].text(.5,.5,'No pulse: outputs inhibited',transform=axes[0].transAxes,ha='center')
        axes[1].step(t,[int(row['permit']) for row in r],where='post',color='#976326');axes[1].plot(t,[int(row['permit']) for row in r],'.',color='#976326',markersize=3)
        axes[1].set_ylabel('Permit');axes[1].set_yticks([0,1],['false','true']);axes[1].set_ylim(-.2,1.2)
        y=[states.index(row['state']) for row in r]
        axes[2].step(t,y,where='post',color='#3d5999');axes[2].plot(t,y,'.',color='#3d5999',markersize=3)
        present=sorted(set(y));axes[2].set_yticks(present,[states[i] for i in present]);axes[2].set_ylim(min(y)-.4,max(y)+.4);axes[2].set_ylabel('Model state');axes[2].set_xlabel('Synthetic time (ms) · points are recorded events; lines guide the eye')
        for ax in axes: ax.grid(axis='x',alpha=.2);ax.spines[['top','right']].set_visible(False)
        axes[2].set_xlim((-1,1) if min(t)==max(t) else (min(t)-30,max(t)+30))
        fig.savefig(out/(key+'.svg'),metadata={'Date':None,'Description':'Saved host-model output; no hardware measurements.'})
        svg=out/(key+'.svg')
        text=svg.read_text().replace('<style type="text/css">','<style type="text/css">text{font-family:Arial,Helvetica,sans-serif !important}')
        svg.write_text('\n'.join(line.rstrip() for line in text.splitlines())+'\n')
        fig.savefig(out/(key+'.png'),dpi=150)
        plt.close(fig)
    outputs={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob('*')) if p.suffix in {'.svg','.png'}}
    manifest={'scope':'Rendering existing EXP-001 results; no new model execution','python':platform.python_version(),'matplotlib':matplotlib.__version__,'origin':origin,'rows':len(rows),'cases':len(summary['scenarios']),'output_sha256':outputs}
    (out/'render-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')


if __name__=='__main__': render_figures()
