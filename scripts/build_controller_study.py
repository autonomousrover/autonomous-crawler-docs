"""Generate the software reference and focused controller-study pages from registered data."""
from html import escape as e
from collections import Counter
import json
from pathlib import Path
import re

START='<!-- controller-experiment:start -->'
END='<!-- controller-experiment:end -->'
BLOCK=re.compile(re.escape(START)+r'.*?'+re.escape(END),re.S)


def frame(title,body):
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} — Autonomous Crawler</title><link rel="icon" href="../assets/favicon.png"><link rel="stylesheet" href="../assets/site.css"></head><body><a class="skip" href="#main">Skip to content</a><header class="site-header wrap"><a class="brand" href="../index.html"><img src="../assets/logo.png" width="42" height="42" alt="">Autonomous Crawler</a><nav aria-label="Research sections"><a href="../controller/">Controller experiment</a><a href="../experiments/controller-program.html">Experiment program</a><a href="../software/">Software platforms</a><a href="../history/graph.html">Full history</a></nav></header><main class="wrap report" id="main">{body}</main><footer class="wrap"><a href="../index.html">Project home</a><a href="../history/">Registered notebooks</a></footer></body></html>\n'''


def catalog_body(catalog,sources,registry=None):
    # Keep the historical catalog artifact unchanged; show actual newer executions.
    import copy
    catalog=copy.deepcopy(catalog)
    for platform in catalog['platforms']:
        if platform['name'] not in {'QGIS','COLMAP'}:continue
        candidates=[(node,tool) for node in (registry or {}).get('nodes',[]) if node['status'] in {'completed','failed','superseded'} for tool in node.get('software',[]) if tool['name']==platform['name'] and tool.get('version')]
        if candidates:
            node,tool=max(candidates,key=lambda row:row[0]['created_at'])
            platform.update(status='used',version=tool['version'],evidence=node['id'])
    refs={p['repository']:p for p in sources['projects']}
    body='<h1>Open-source software platforms</h1><p>Choose a tool for an experimental question, then pin its version and inputs on that experiment. This shortlist recovers the earlier <a href="../docs/architecture.md">architecture research</a> and <a href="../docs/research/001-initial-codex-research.md">preserved discussion</a>; it is not an exhaustive directory.</p>'
    body+='<p><strong>Used versions</strong> below identify existing project runs, not current upstream releases. <strong>Candidates</strong> have not been selected or exercised by this project. CAD, data tools, firmware frameworks and viewers serve different roles from physics/circuit simulators.</p>'
    body+='<p><a href="../experiments/controller-program.html">Start with the controller-centered experiment sequence</a>. Keep the existing numerical tools for questions they can answer; introduce a larger integration/terrain/radio stack when the simpler experiment leaves a specific uncertainty unresolved.</p>'
    categories=list(dict.fromkeys(p['category'] for p in catalog['platforms']))
    for category in categories:
        body+=f'<section><h2>{e(category)}</h2><div class="software-table-wrap"><table class="software-table"><thead><tr><th scope="col">Project / source</th><th scope="col">Experimental role</th><th scope="col">Project use</th><th scope="col">License reference</th></tr></thead><tbody>'
        for platform in catalog['platforms']:
            if platform['category']!=category: continue
            source=refs[platform['repository']]
            url=platform.get('homepage') or source.get('url') or 'https://github.com/'+platform['repository']
            status='Candidate; version not selected'
            if platform['status']=='used':
                status=f'Used version <strong>{e(platform["version"])}</strong><br><a href="../history/stages/{e(platform["evidence"])}.html">Stage evidence</a>'
            license_name=source.get('license_spdx','NOASSERTION')
            license_name='Consult project/component license' if license_name=='NOASSERTION' else license_name
            license_url=source.get('license_file_url') or url
            source_note='' if source['verified'] else '<br><small>Repository API lookup unavailable; official documentation linked.</small>'
            body+=f'<tr data-platform="{e(platform["name"],quote=True)}"><th scope="row"><a href="{e(url,quote=True)}">{e(platform["name"])}</a>{source_note}</th><td>{e(platform["role"])}</td><td>{status}</td><td><a href="{e(license_url,quote=True)}">{e(license_name)}</a></td></tr>'
        body+='</tbody></table></div></section>'
    body+='<h2>Real-route data sources</h2><p>The Afton mission uses the <a href="https://www.mapillary.com/developer/api-documentation/">Mapillary Graph API</a> for publicly attributed source imagery, <a href="https://mntopo.gis.data.mn.gov/">Minnesota MnTopo</a> for lidar-derived terrain and the <a href="https://files.dnr.state.mn.us/maps/state_parks/spk00100_summer.pdf">official DNR park map</a>. These are data services and sources; their licenses are separate from the open-source processing tools. <a href="../engineering/afton/route.html">Inspect the five Afton experiments</a>.</p>'
    body+='<h2>Selection and reproducibility</h2><p>ROS 2/Gazebo distribution pairing and supported host platforms need to be selected together using <a href="https://gazebosim.org/docs/latest/ros_installation/">the official compatibility guide</a>. The checked upstream revision in the source ledger is discovery evidence, not the producing revision of an older experiment.</p>'
    body+='<p>Repository license metadata is only a pointer: component licenses, datasets, assets, model weights and hosted-service terms are checked for the selected experiment. An unresolved SPDX entry is shown explicitly. See <a href="../research/evidence/software-platform-sources-2026-12-01.json">the dated source/commit ledger</a> for actual lookup results.</p>'
    return body


def focused_graph(nodes,edges):
    positions=[(240,15),(240,125),(20,245),(490,245),(20,365),(20,485),(490,605),(20,605),(240,725)]
    positions += [(240,835+110*i) for i in range(max(0,len(nodes)-len(positions)))]
    by_id={n['id']:(n,positions[i]) for i,n in enumerate(nodes)}
    labels=['Controller interface baseline','EXP-001 · command-state replay','EXP-002 · Pi power / wake','EXP-003 · GNSS workbench','EXP-004 · camera capture options','EXP-005 · edge / cloud / hybrid','EXP-006 · fresh observations','EXP-007 · power / interface layout','EXP-008 · integration decision']
    height=max(840,positions[len(nodes)-1][1]+110)
    out=f'<div class="study-graph"><svg xmlns="http://www.w3.org/2000/svg" width="850" height="{height}" role="img" aria-labelledby="study-title study-desc"><title id="study-title">Controller-centered experiment dependencies</title><desc id="study-desc">Arrows are prerequisites, not proof of execution. Equivalent notebook links and prerequisite lists follow the diagram.</desc><defs><marker id="study-arrow" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto"><path d="M0,0 L0,6 L8,3 Z" fill="#47634f"/></marker></defs>'
    for edge in edges:
        if edge['from'] not in by_id or edge['to'] not in by_id: continue
        _,(x,y)=by_id[edge['from']];_,(tx,ty)=by_id[edge['to']]
        out+=f'<path d="M{x+160},{y+70} C{x+160},{y+100} {tx+160},{ty-30} {tx+160},{ty}" fill="none" stroke="#47634f" marker-end="url(#study-arrow)"/>'
    for i,node in enumerate(nodes):
        _,(x,y)=by_id[node['id']];color='#e3efe3' if node['status']=='completed' else '#f4f3eb'
        label=labels[i] if i<len(labels) else node['title'][:42]
        out+=f'<a href="../history/stages/{node["id"]}.html"><rect x="{x}" y="{y}" width="320" height="70" rx="5" fill="{color}" stroke="#47634f"/><text x="{x+12}" y="{y+26}" font-size="13">{e(label)}</text><text x="{x+12}" y="{y+50}" font-size="12">{e(node["stage"])} · {e(node["status"])}</text></a>'
    return out+'</svg></div>'


def program_body(registry):
    nodes=sorted([n for n in registry['nodes'] if n.get('series')=='controller-centered-v1'],key=lambda n:n['study_order'])
    progress='; '.join(f'{count} {e(status)}' for status,count in sorted(Counter(n['status'] for n in nodes).items()))
    body=f'<h1>A controller-centered experiment program</h1><p>Begin with an existing rover, a documented ESC/steering interface and an always-on ESP32-S3. Preserve the earlier controller design as history; test each new question in its own notebook. Current registered series: {progress}. Each notebook identifies its evidence and execution scope.</p>'
    body+='<p><a href="../controller/">Open EXP-001 and the existing controller workbench</a> · <a href="../software/">Choose a software platform</a> · <a href="../history/graph.html">Browse the complete historical graph</a></p>'
    body+='<h2>Who does what</h2><p><strong>Primary ESP32:</strong> local actuator requests, freshness/stop policy, GNSS acquisition and power supervision. <strong>Optional Pi + camera:</strong> capture, local perception and logging while powered. <strong>Optional camera MCU:</strong> compressed-image capture and upload. <strong>Server:</strong> optional image processing/planning that returns timestamped observations or bounded requests.</p>'
    body+='<p>The primary controller keeps its local deadlines when a Pi is off or a server is unreachable. Choose an observation-age limit from the route/speed/stop budget before allowing perception to affect motion; an arbitrary photo interval is not evidence that continuous navigation works.</p>'
    body+='<h2>Can the Pi shut down and wake later?</h2><p>The Pi can request an orderly OS shutdown. To make it electrically off and later cold-boot it, an always-powered controller operates an external switch/eFuse or regulator-enable path. It wakes on its schedule or an outside request, checks supply and application readiness, then accepts observations. Shutdown request, heartbeat and shutdown-complete are separate signals.</p>'
    body+='<p>Validate discharge, off-domain GPIO/USB paths and reset behavior in the selected circuit. The official <a href="https://raw.githubusercontent.com/raspberrypi/firmware/master/boot/overlays/README">gpio-shutdown / gpio-poweroff reference</a> explains the external-switch requirement and altered reboot/GPIO3 wake behavior. Pi-model and OS details must be pinned for EXP-002. Existing <a href="../experiments/energy-compute.html">energy/supervisor simulations</a> already explore assumed timing and faults; EXP-002 focuses that work on the camera lifecycle.</p>'
    body+='<h2>Where should images be processed?</h2><ul><li><strong>Pi local:</strong> use a compatible camera and rpicam/Picamera2; measure boot, capture, inference and shutdown overhead as well as useful running power.</li><li><strong>Camera to server:</strong> evaluate a camera-capable ESP32 board, then include image compression, memory/pin use, Wi-Fi upload, retries and response age in the budget.</li><li><strong>Hybrid:</strong> keep small local checks and command timing onboard, using the Pi/server when its observations will still be useful.</li></ul>'
    body+='<p><a href="https://github.com/espressif/esp32-camera">Espressif’s camera driver</a> documents PSRAM and format/Wi-Fi resource constraints. <a href="https://www.raspberrypi.com/documentation/accessories/camera-software.html">Raspberry Pi’s camera documentation</a> covers its capture stack. Camera hardware, model accuracy, energy and end-to-end latency are experimental inputs, not assumed capabilities of the current controller board.</p>'
    body+='<h2>GNSS workbench: direct to the primary controller</h2><p>A compatible GNSS breakout can communicate directly with the primary ESP32; a second MCU or Pi is not required just to read fixes. The proposed UART allocation below carries forward the existing interface plan. It is a logical GPIO/net allocation, not a verified header-hole layout or a physically tested breadboard.</p>'
    body+='<table class="software-table"><thead><tr><th scope="col">Reference connection</th><th scope="col">Proposed role</th></tr></thead><tbody><tr><td>Regulated 3.3 V and common GND → SparkFun MAX-M10S breakout</td><td>Check exact breakout revision and supply/current requirements</td></tr><tr><td>GNSS TX → ESP32 GPIO4</td><td>UART1 receive; capture fix time and validity</td></tr><tr><td>ESP32 GPIO5 → GNSS RX</td><td>Optional UART1 configuration transmit</td></tr><tr><td>GNSS PPS → ESP32 GPIO6</td><td>Optional timing input; not a heading measurement</td></tr></tbody></table>'
    body+='<p>The <a href="https://docs.sparkfun.com/SparkFun_u-blox_MAX-M10S/hardware_overview/">breakout guide</a> specifies 3.3 V and UART/I²C, with a default UART rate of 38400 baud. EXP-003 will add the detailed breadboard/net checks and invalid/stale-fix replay. The receiver measures position; usable navigation accuracy and heading need separate evidence.</p>'
    body+='<h2 id="focused-graph">The focused experimental graph</h2>'+focused_graph(nodes,registry['edges'])+'<h2>Protocols and decisions, one by one</h2><ol class="experiment-queue">'
    for node in nodes:
        body+=f'<li><h3><a href="../history/stages/{node["id"]}.html">{e(node["title"])}</a> — {e(node["status"])}</h3><p>{e(node["question"])}</p>'
        protocol=node.get('protocol')
        if protocol:
            body+='<p><strong>Acceptance evidence:</strong> '+e(protocol['acceptance'])+'</p><p><strong>Planned tools:</strong> '+e(', '.join(protocol['tools']))+'</p>'
            body+='<p><strong>Prerequisites:</strong> '+' · '.join(f'<a href="../history/stages/{p}.html">{e(p)}</a>' for p in protocol['parents'])+'</p>'
        else: body+='<p>'+e(node['outcome'])+'</p>'
        body+='</li>'
    return body+'</ol><p>Each linked notebook uses the common question, hypothesis, inputs, procedure, raw results, failures, interpretation, limitations and next-step format. Tool versions are captured when a stage actually runs. Historical evidence and new planned work remain distinct.</p>'


def controller_block(node):
    summary=node['result_summary']
    body=START+'\n<section data-controller-experiment="EXP-001" class="controller-experiment"><p class="eyebrow">Registered experiment · executed host model</p><h2>EXP-001: command freshness and stop-state replay</h2>'
    body+='<p><strong>Question:</strong> Does the published command-state model inhibit startup, require neutral synchronization, expire stale requests and prevent automatic restart?</p><p><strong>Hypothesis:</strong> With synthetic 50 ms ticks, arming requires 3000 ms of fresh neutral requests; a 250 ms gap latches timeout. Reconnect or stop-switch reclosure requires rearm. Software stop requests neutral without asserting motor power removal.</p>'
    body+='<p><strong>Method:</strong> Archive the unchanged browser command model, preregister the protocol, then replay eight cases on the host. The exact Node version, input hashes, base commit and raw event rows are linked from the <a href="../history/stages/controller-command-replay-001.html">standard experimental notebook</a>.</p><p><a href="results.html"><strong>View all eight recorded trace plots and raw event tables</strong></a> · <a href="../review/">Screenshots and visual index</a></p><table class="software-table"><thead><tr><th scope="col">Case</th><th scope="col">Observed model result</th></tr></thead><tbody>'
    for case in summary['scenarios']:
        values='; '.join(f'{k}: {v}' for k,v in case['result'].items())
        body+=f'<tr><th scope="row">{e(case["id"])}</th><td>{e(values)} — {"acceptance checks met" if case["passed"] else "acceptance failure"}</td></tr>'
    body+='</tbody></table><p><strong>Interpretation:</strong> These observations describe this software state model. No ESP32 firmware was flashed, no Wi-Fi link or electrical circuit was modeled, and no physical braking or stop distance was measured.</p><p>The schematic, breadboard and interactive example below remain a proposed bench workbench. <a href="../history/stages/v1-controller-guide.html">The original design entry</a> is retained alongside the new experiment.</p><p><strong>Next:</strong> <a href="../experiments/controller-program.html">EXP-002 Pi power/wake, EXP-003 GNSS, then camera and edge/cloud experiments</a> · <a href="../software/">Open-source software platforms</a>.</p></section>\n'+END
    return body


def generated_pages(root,registry):
    from render_controller_results import load_recording,results_body
    rows,summary,origin=load_recording(root)
    catalog=json.loads((root/'research/software-platforms.json').read_text())
    sources=json.loads((root/'research/evidence/software-platform-sources-2026-12-01.json').read_text())
    node=next(n for n in registry['nodes'] if n['id']=='controller-command-replay-001')
    current=(root/'controller/index.html').read_text()
    current=current.replace('<h1>From ESP32 to steering and throttle.</h1>','<h1>EXP-001 · ESP32 controller experiment</h1>')
    current=current.replace('<title>ESP32 steering and throttle controller | Autonomous Crawler</title>','<title>EXP-001 ESP32 controller experiment | Autonomous Crawler</title>')
    block=controller_block(node)
    if BLOCK.search(current): current=BLOCK.sub(lambda _:block,current,count=1)
    else:
        end=current.index('</h1>')+len('</h1>');current=current[:end]+'\n'+block+current[end:]
    return {'controller/results.html':frame('EXP-001 visual results',results_body(rows,summary,origin)),
            'software/index.html':frame('Open-source software platforms',catalog_body(catalog,sources,registry)),
            'experiments/controller-program.html':frame('Controller-centered experiment program',program_body(registry)),
            'controller/index.html':current}
