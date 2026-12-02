"""Publish readable engineering reports from one immutable lab Git snapshot.

This adapter owns engineering/ only. It never edits the research registry,
hierarchy, route register, shared navigation, or older experimental viewers.
"""
from __future__ import annotations
import argparse
import base64
import csv
from html import escape
import io
import json
import hashlib
from pathlib import Path
import re
import platform
import shutil
import subprocess
import tarfile

LAB_URL = 'https://github.com/pwdel/autonomous-crawler-lab'
ROOT = Path(__file__).resolve().parents[1]
SECTIONS = [('index.html','Overview'),('electronics.html','Electronics'),
            ('packaging.html','Carriage CAD'),('loaded.html','Loaded crawler')]


THREE_VERSION='0.187.0'
THREE_TARBALL_URL='https://registry.npmjs.org/three/-/three-0.187.0.tgz'
THREE_INTEGRITY='sha512-Qiu7R+Cmh8CstZsY1uJOSWnVlfo7ZtNLV7mF8Jltk3LB3AtDu9cRZlcnRKkAk8Y4z6KKw35z7Y7Urd7jWY8etA=='
# Paired official npm0.187.0 archive payloads, verified2026-12-02.
VENDOR_FILES={
 'three.module.js':('build/three.module.js',658900,'104f56145899722094556490d787aae0617cc2fc3382f31df02d724ea1aee341'),
 'three.core.js':('build/three.core.js',1474799,'613e370f76638fdef83926642bf256dc9615684922de1ce1f63a8583e5d78578'),
 'OrbitControls.js':('examples/jsm/controls/OrbitControls.js',40918,'e7fca2fe9e7670a828af9b28084669a5909445b7f36f1f26cee9bf8f2961c32c'),
 'THREE-LICENSE.txt':('LICENSE',1081,'8b378ebe60e2fe500158cb0ac71cb5e8b7d92953c2abcc63a0eb90499653b5bc')}


def validate_vendor_payloads(payloads):
    records=[]
    for name,(_,size,digest) in VENDOR_FILES.items():
        value=payloads.get(name,b'')
        if len(value)!=size or hashlib.sha256(value).hexdigest()!=digest:
            raise ValueError(f'Invalid official Three.js{THREE_VERSION} payload: {name}; expected{size} bytes/{digest}, found{len(value)} bytes')
        records.append({'name':name,'bytes':size,'sha256':digest})
    core=payloads['three.core.js']
    exported=re.search(rb'export\s*\{([^}]+)\}\s*;',core)
    required=[b'ACESFilmicToneMapping',b'BufferGeometry',b'MeshStandardMaterial']
    if not exported or not all(re.search(rb'\b'+name+rb'\b',exported.group(1)) for name in required):
        raise ValueError('Three.js core is missing the renderer module required exports')
    if not re.search(rb"\bREVISION\s*=\s*['\"]187['\"]",core):
        raise ValueError('Three.js core revision is not187')
    return records


def write_verified_vendor(destination,payloads):
    records=validate_vendor_payloads(payloads)
    destination=Path(destination);destination.mkdir(parents=True,exist_ok=True)
    for record in records:
        target=destination/record['name'];temporary=destination/('.'+record['name']+'.tmp')
        # Explicit bytes avoid FileProvider/macOS fast-copy producing an empty file.
        temporary.write_bytes(payloads[record['name']]);temporary.replace(target)
        actual=target.read_bytes()
        if len(actual)!=record['bytes'] or hashlib.sha256(actual).hexdigest()!=record['sha256']:
            raise RuntimeError(f'Vendor write/readback mismatch: {target}')
    return records


def install_vendor(root,archive=None):
    root=Path(root);destination=root/'engineering/assets/vendor'
    if archive is not None:
        archive_bytes=Path(archive).read_bytes()
        integrity='sha512-'+base64.b64encode(hashlib.sha512(archive_bytes).digest()).decode()
        if integrity!=THREE_INTEGRITY:raise ValueError('Official Three.js archive integrity mismatch')
        with tarfile.open(fileobj=io.BytesIO(archive_bytes),mode='r:gz') as package:
            metadata=json.loads(package.extractfile('package/package.json').read())
            if metadata['version']!=THREE_VERSION:raise ValueError('Three.js package version mismatch')
            payloads={name:package.extractfile('package/'+info[0]).read() for name,info in VENDOR_FILES.items()}
        origin='Verified official npm archive'
    else:
        payloads={name:(destination/name).read_bytes() if (destination/name).exists() else b'' for name in VENDOR_FILES}
        try:
            validate_vendor_payloads(payloads)
            origin='Previously vendored official archive bytes, reverified against frozen hashes'
        except ValueError:
            metadata=json.loads((root/'node_modules/three/package.json').read_bytes())
            if metadata['version']!=THREE_VERSION:raise ValueError('Installed Three.js package version mismatch')
            payloads={name:(root/'node_modules/three'/info[0]).read_bytes() for name,info in VENDOR_FILES.items()}
            origin='Installed official package bytes, verified against frozen npm archive payload hashes'
    records=write_verified_vendor(destination,payloads)
    provenance={'three':THREE_VERSION,'source_url':THREE_TARBALL_URL,'archive_integrity':THREE_INTEGRITY,
                'source':origin,'files':records,'validation':'Exact bytes andSHA256, pairedversion, requiredcoreexports, revision187; reread afterwrite.'}
    (destination/'vendor-provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
    return provenance


def human(value):
    return str(value).replace('_',' ').replace('-', ' ')


def number(value, digits=4):
    if isinstance(value,bool):return 'yes' if value else 'no'
    return 'unknown' if value is None else f'{value:.{digits}g}' if isinstance(value,(float,int)) else str(value)


def cell(value):
    if isinstance(value,(dict,list)):
        return '<code>'+escape(json.dumps(value,separators=(',',': ')))+'</code>'
    return escape(number(value))


def link(url,label):
    if not str(url).startswith(('https://','http://')):
        return escape(str(label))
    return f'<a href="{escape(url,quote=True)}">{escape(str(label))}</a>'


class Snapshot:
    def __init__(self,lab,revision='HEAD'):
        self.lab=Path(lab)
        self.commit=self.git('rev-parse',f'{revision}^{{commit}}').decode().strip()
        self.paths=set(self.git('ls-tree','-r','--name-only',self.commit).decode().splitlines())
    def git(self,*args):
        return subprocess.check_output(['git','-C',str(self.lab),*args],stderr=subprocess.DEVNULL)
    def read(self,name):
        if name not in self.paths:
            return None
        return self.git('show',f'{self.commit}:{name}')
    def json(self,name,default=None):
        value=self.read(name)
        return default if value is None else json.loads(value)
    def rows(self,name):
        value=self.read(name)
        return [] if value is None else list(csv.DictReader(io.StringIO(value.decode())))
    def url(self,name):
        return f'{LAB_URL}/blob/{self.commit}/{name}'


def table(headers,rows,table_id=None,search=False):
    if not rows:
        return '<p class="pending">No committed result rows are available in this snapshot.</p>'
    ident=table_id or 'recorded data'
    idattr=f' id="{escape(table_id,quote=True)}"' if table_id else ''
    controls=(f'<label class="search-label" for="search-{ident}">Search this table '
              f'<input id="search-{ident}" type="search" data-search="{ident}" placeholder="Part, pin, net, case or value"></label>'
              f'<p class="table-count" id="count-{ident}" aria-live="polite">{len(rows)} rows</p>') if search else ''
    return controls+f'<div class="table-scroll" tabindex="0" role="region" aria-label="{escape(ident)} table"><table{idattr}><thead><tr>'+''.join(f'<th scope="col">{escape(h)}</th>' for h in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{v}</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table></div>'


def frame(title,body,current,commit):
    nav=''.join(f'<a href="{name}"'+(' aria-current="page"' if name==current else '')+f'>{label}</a>' for name,label in SECTIONS)
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)} — Autonomous Crawler</title><link rel="icon" href="../assets/favicon.png"><link rel="stylesheet" href="../assets/site.css"><link rel="stylesheet" href="assets/engineering.css"></head><body><a class="skip" href="#main">Skip to content</a><header class="site-header wrap"><a class="brand" href="../index.html"><img src="../assets/logo.png" width="42" height="42" alt="">Autonomous Crawler</a><nav aria-label="Main navigation"><a href="../index.html">Project</a><a href="../systems/">Systems</a><a href="../systems/evidence.html">Evidence</a><a href="../history/graph.html">History</a></nav></header><main class="wrap report engineering" id="main"><p class="eyebrow">Integrated engineering studies · ESP32 primary · optional switched Pi</p><h1>{escape(title)}</h1><nav class="engineering-nav" aria-label="Engineering studies">{nav}</nav>{body}<section class="source-note"><h2>Snapshot and evidence boundary</h2><p>Published artifact snapshot: {link(LAB_URL+'/tree/'+commit,commit)}. Figures, native CAD, tables and replays are copied from that exact Git object. Producing tool versions and earlier input commits are reported separately. A model result does not establish installed hardware performance or a system acceptance gate.</p><p><a href="assets/publication-manifest.json">Copied-file hashes and source paths</a> · <a href="assets/lab/results/execution-context-20261202.json">Execution provenance</a> · <a href="../systems/">System acceptance gates</a> · <a href="../history/graph.html">Research history</a></p></section></main><footer class="wrap"><a href="../index.html">Project home</a><a href="../history/">Registered notebooks</a></footer><script src="assets/tables.js" defer></script></body></html>\n'''


def pending(stage):
    return f'<p class="pending">{escape(stage)} results are not present in the selected committed snapshot. No executed result is claimed here. Rebuild after the result snapshot is committed.</p>'


def tools_block(manifest):
    if not manifest:
        return '<p>Producing software versions are pending a committed run manifest.</p>'
    values=manifest.get('tools') or {k:v for k,v in manifest.items() if k in ['python','platform','ngspice_version','numpy_version','matplotlib_version','mujoco_version','mujoco','numpy','python_version','engine','engine_version']}
    return '<details><summary>Actual producing software and run manifest</summary>'+table(['Tool / record','Recorded value'],[[escape(human(k)),cell(v)] for k,v in values.items()])+'</details>'


def figure(path,alt,caption):
    return f'<figure><a href="{path}"><img src="{path}" alt="{escape(alt,quote=True)}" loading="lazy"></a><figcaption>{caption} <a href="{path}">Open full-size artifact</a></figcaption></figure>'


def overview(s):
    electronics=s.json('results/integrated-electronics/summary.json')
    cad=s.json('results/packaging/summary.json')
    loaded=s.json('results/loaded-crawler/summary.json')
    cad_revisions=[s.json(path) for path in ['results/packaging-service-v2/summary.json','results/packaging-complete-openings/summary.json']]
    case_count=sum(len(r['cases']) for r in [cad,*cad_revisions] if r)
    latest=next((r for r in reversed(cad_revisions) if r),cad)
    body='<p class="lede">Follow the complete chain: a pin-level electronics proposal, a printed carriage study and a loaded crawler sensitivity model. Each study preserves failures and shows what still needs a physical measurement.</p><div class="scope-note"><strong>Research demonstrator.</strong> The owned crawler and its internal mounting space remain unconfirmed. These are host, behavioral circuit, native CAD and rigid-body models; no assembled rover, firmware, stop circuit or payload rating is verified.</div><div class="engineering-cards">'
    entries=[('electronics.html','01 · Electronics','Power, pin networks and lifecycle',f'{len(electronics["circuits"])} circuit cases and {len(electronics["host"]["lifecycle"])} host cases' if electronics else 'Committed results pending'),
             ('packaging.html','02 · Carriage','Native CAD and conditional fit',f'{case_count} retained geometry cases; stock-box fit unknown' if cad else 'Committed results pending'),
             ('loaded.html','03 · Loaded crawler','Recorded motion under load',f'{len(loaded)} retained rigid-body cases' if loaded else 'Committed results pending')]
    for href,label,title,status in entries:
        body+=f'<article><p class="eyebrow">{label}</p><h2><a href="{href}">{title}</a></h2><p>{escape(status)}</p></article>'
    body+='</div><h2>What the models answer</h2><ol><li>Electronics: does the declared interface and timing policy retain an independently inhibited actuator path while the optional Pi changes state?</li><li>Carriage: do complete allocated part envelopes, cable/service zones and native printed solids fit the declared enclosure geometry?</li><li>Loaded model: how do added mass, raised center of gravity, friction and terrain change signed progress, inversion and wheel clearance?</li></ol><h2>How to read a result</h2><p>“Contract met” means a software or declared numerical criterion held. A deliberately failed voltage, collision or climbing case remains a useful result. Missing cable, thermal, RF, mount and chassis measurements keep an installation indeterminate even when a simpler model passes.</p>'
    if cad:
        row=next((c for c in cad['cases'] if c['case_id']=='custom-two-level-125'),None)
        if row:
            body+=f'<p><strong>Original EXP-010:</strong> custom hard-envelope fit: {"pass" if row["hard_envelope_pass"] else "fail"}; represented cable/service/RF keepouts: {"pass" if row["represented_keepouts_pass"] else "fail"}. <a href="packaging.html#case-custom-two-level-125">Inspect every failed constraint</a>.</p>'
    if latest and latest is not cad:
        row=latest['cases'][0]
        body+=f'<p><strong>Latest EXP-013:</strong> represented hard-envelope fit: {"pass" if row["hard_envelope_pass"] else "fail"}; declared service zones: {"pass" if row["represented_keepouts_pass"] else "fail"}. Actual stock-box fit, full RF, mount strength and thermal gates remain unverified. <a href="packaging.html#case-{escape(row["case_id"],quote=True)}">Inspect the corrective design</a>.</p>'
    return body


def bom_table(rows):
    output=[]
    shown={'reference','quantity','manufacturer_part','value','population','product_url','manual_url','manual_revision'}
    for row in rows:
        extra='<details><summary>Package, values and provenance</summary><dl>'+''.join(f'<dt>{escape(human(k))}</dt><dd>{escape(v)}</dd>' for k,v in row.items() if k not in shown)+'</dl></details>'
        refs=link(row.get('product_url',''),'Product')+' · '+link(row.get('manual_url',''),'Manual')+'<br><small>'+escape(row.get('manual_revision','unknown revision'))+'</small>'
        output.append([f'<code>{escape(row["reference"])}</code>',escape(row.get('quantity','')),escape(row.get('manufacturer_part','')),escape(row.get('value','')),escape(row.get('population','')),refs,extra])
    return table(['Reference','Qty','Manufacturer part','Value / role','Population','Manufacturer sources','Full record'],output,'bom',True)


def electronics(s):
    summary=s.json('results/integrated-electronics/summary.json')
    manifest=s.json('results/integrated-electronics/run-manifest.json')
    body='<p class="lede">An ESP32 owns actuator requests and GNSS acquisition. A separate power latch supervises the optional Pi and camera. The pin-level proposal keeps power rails, control requests, shutdown completion and independent inhibition visible.</p><div class="scope-note"><strong>Proposed wiring; generic models.</strong> These tables describe a reference circuit and logical pin network. They are not assembly-ready fabrication instructions or a verified physical breadboard. Native SMT power/safety islands still require layout, adapters, thermal checks and component verification.</div>'
    if summary:
        body+=figure('assets/lab/results/integrated-electronics/overview.svg','Integrated electronics model overview','Recorded host and circuit model overview.')
        body+=tools_block(manifest)
        body+='<h2>Circuit outcomes</h2><p>Expected failures remain failures of the stated model criterion. Agreement with an expected failure does not turn the power rail into a usable design.</p>'
        rows=[]
        for name,c in summary['circuits'].items():
            metrics='<br>'.join(escape(human(k))+': <strong>'+cell(v)+'</strong>' for k,v in c.get('metrics',{}).items())
            rows.append([escape(human(name)),f'<strong class="{str(c["status"]).lower()}">{escape(c["status"])}</strong>',escape(c.get('expected','')),metrics,link(s.url('results/integrated-electronics/'+name+'.csv'),'Raw trace')])
        body+=table(['Circuit case','Observed criterion','Expected','Recorded metrics','Evidence'],rows,'circuits',True)
        body+='<h2>Pi lifecycle and independent actuator policy</h2><p>Each row is a host replay, with its final state preserved. “Contract met” checks the declared software scenario; it does not exercise real GPIO, radio, watchdog timing or physical braking.</p>'
        rows=[]
        for name,c in summary['host']['lifecycle'].items():
            f=c.get('final',{})
            rows.append([escape(human(name)), 'met' if c.get('accepted') else '<strong class="fail">not met</strong>',escape(str(f.get('phase',''))),cell(f.get('pi_power')),cell(f.get('interface_enabled')),cell(f.get('actuator')),cell(f.get('clean_cut')),escape(human(f.get('fault',''))),link(s.url('results/integrated-electronics/host-'+name+'.csv'),'Trace')])
        body+=table(['Scenario','Host contract','Final phase','Pi rail','Interface','Actuator','Clean cut','Fault / condition','Evidence'],rows,'host',True)
        body+='<h2>Observation freshness</h2>'+table(['Case','Capture time (ms)','Receive time (ms)','Now (ms)','Frame','Accepted','Expected','Contract met'],[[escape(human(r['case'])),cell(r.get('capture_ms')),cell(r.get('received_ms')),cell(r.get('now_ms')),escape(r.get('frame','')),cell(r.get('accepted')),cell(r.get('expected')),cell(r.get('contract_pass'))] for r in summary['host']['observations']],'observations')
        body+='<h2>Model limitations</h2><p>The behavioral regulator sources do not account for converted battery power. Do not infer battery efficiency, energy balance or component temperature. Actual rail droop, fuse/switch/wire ratings, off-domain leakage, Pi capacitance, GNSS antenna bias and shutdown behavior need bench measurements. The 6 V pack corner and regulator tolerance remain deliberate headroom failure cases.</p>'
    else: body+=pending('Electronics')
    body+='<h2 id="bill-of-materials">Complete reference bill of materials</h2><p>All component references, including resistors, capacitors, bias parts, reset/rearm components and adapters, are retained. Expand each full record for package, value basis, uncertainty, geometry/mass provenance and notes. A manufacturer link does not establish procurement or installation approval.</p><p><a href="assets/lab/configs/integrated-electronics/bom.csv">Download full BOM CSV</a> · <a href="assets/lab/configs/integrated-electronics/source-ledger.json">Source ledger</a></p>'+bom_table(s.rows('configs/integrated-electronics/bom.csv'))
    pins=s.rows('configs/integrated-electronics/pin-net-map.csv')
    body+='<h2 id="pin-network">Pin network and bench connections</h2><p>Search a component reference, pin, GPIO, rail or net. Power-domain labels distinguish always-on logic from the switched Pi supply. Empty fields are unspecified, not inferred connections.</p><p><a href="assets/lab/configs/integrated-electronics/pin-net-map.csv">Download pin/network CSV</a></p>'+table(['Reference','Pin','Net','Domain','ESP GPIO','Direction','Default','Source ID'],[[f'<code>{escape(r.get(k,""))}</code>' for k in ['reference','pin','net','domain','esp_gpio','direction','default','source_id']] for r in pins],'pins',True)
    if summary:
        body+='<h2>Logical net buses and workbench</h2><p>The diagram groups logical buses; it is not a physical solderless-board footprint or wire routing proof. Use the complete bus table to inspect every member.</p>'+figure('assets/lab/results/integrated-electronics/logical-breadboard.svg','Logical component and power-domain bus diagram','Logical breadboard and net-bus map; view full size for component-pin labels.')
        buses=s.rows('results/integrated-electronics/logical-net-buses.csv')
        body+=table(['Net','All connected component pins'],[[f'<code>{escape(r["net"])}</code>',escape(r['component_pins']).replace(';','; ')] for r in buses],'buses',True)
    return body


def packaging(s):
    studies=[]
    for directory in ['results/packaging','results/packaging-service-v2','results/packaging-complete-openings']:
        data=s.json(directory+'/summary.json')
        if data:
            for case in data['cases']:case['_result_root']=directory;case['_study_id']=data['study_id']
            studies.append(data)
    summary={'cases':[case for study in studies for case in study['cases']], 'tools':studies[0]['tools']} if studies else None
    payload=s.json('results/packaging/payload-for-physics.json')
    body='<p class="lede">Native closed printed solids surround explicitly labeled electronics-envelope proxies. This study tests a declared custom carriage; the crawler’s usable stock-box space and roof attachment remain unmeasured.</p>'
    if not summary:return body+pending('Carriage CAD')
    for study in studies:
        body+='<p><strong>'+escape(study['study_id'])+'</strong> · frozen input snapshot '+link(LAB_URL+'/tree/'+study['source_snapshot']['commit'],study['source_snapshot']['commit'])+'</p>'+tools_block(study)
    body+='<p>Generations remain separate: EXP-010 is the original carriage and payload used by EXP-011; EXP-012 retains its failed opening revision; EXP-013 corrects the order of native port cuts and support ledges. The loaded model was not rerun with the revised carriage mass.</p>'
    body+='<div class="scope-note"><strong>Conditional geometry only.</strong> A hard-envelope pass can coexist with a failed service/RF keepout. Full installation remains indeterminate until the actual body, steering, suspension, wiring, RF, cooling and structural mounting are checked.</div>'
    rows=[]
    for c in summary['cases']:
        rows.append([escape(c['_study_id']),f'<a href="#case-{escape(c["case_id"])}">{escape(human(c["case_id"]))}</a>', 'pass' if c['hard_envelope_pass'] else '<strong class="fail">fail</strong>', 'pass' if c['represented_keepouts_pass'] else '<strong class="fail">fail</strong>', 'complete allocated model' if c.get('mass_complete') else 'incomplete: carrier mass omitted',number(c['mass_properties']['nominal_mass_g'])+' g','unmeasured'])
    body+=table(['Study','Retained case','Hard envelopes','Represented keepouts','Mass boundary','Printed / modeled mass','Stock-box fit'],rows,'cad-cases')
    body+='<h2>Explore the native assembly</h2><p>Drag to orbit, scroll to zoom. The displayed triangles come from the exported native CAD tessellation. Electronics remain hard-envelope proxies; toggling them does not reveal supplier-detailed board models. Orange boxes are the separately declared service/RF zones.</p><div class="viewer-controls"><label>Retained case <select id="cad-case">'+''.join(f'<option value="{escape(c["_result_root"]+"/"+c["case_id"])}"'+(' selected' if c is summary['cases'][-1] else '')+f'>{escape(human(c["case_id"]))}</option>' for c in summary['cases'])+'</select></label><label><input id="show-lid" type="checkbox"> Lid</label><label><input id="show-tray" type="checkbox"> Tray</label><label><input id="show-proxies" type="checkbox" checked> Electronics proxies</label><label><input id="show-keepouts" type="checkbox" checked> Service / RF zones</label><button id="reset-view" type="button">Reset view</button></div><div id="cad-viewer" class="cad-viewer" role="img" aria-label="Interactive native carriage mesh viewer"></div><p id="cad-view-status" class="viewer-status" aria-live="polite">Loading native CAD tessellation…</p><script type="importmap">{"imports":{"three":"./assets/vendor/three.module.js"}}</script><script type="module" src="assets/cad-viewer.js"></script>'
    if payload:
        body+='<h2>Original EXP-010 payload consumed by EXP-011</h2>'+table(['Quantity','CAD-derived allocation'],[['Nominal modeled payload',number(payload['nominal_payload_kg']*1000)+' g'],['Conservative payload (+25%)',number(payload['conservative_payload_kg']*1000)+' g'],['Full collision-envelope size (m)',cell(payload['payload_size_m'])],['Weighted mass CG above chassis frame (m)',cell(payload['payload_com_chassis_m'])],['Envelope geometric center above chassis frame (m)',cell(payload['payload_box_center_chassis_m'])]])+'<p>The mass replaces the earlier 60 g enclosure allowance with actual native base/lid/tray volume × declared PETG density. Other part weights remain conservative allocations. The geometric center and weighted CG are distinct; the motion model receives both. Neither is a measured vehicle CG.</p><p><a href="assets/lab/results/packaging/payload-for-physics.json">Exact physics payload JSON</a></p>'
    for c in summary['cases']:
        cid=c['case_id'];prefix='assets/lab/'+c['_result_root']+'/'+cid+'/'
        body+=f'<section id="case-{escape(cid)}" class="result-case"><h2>{escape(human(cid))}</h2>'+figure(prefix+'dimensions-top.svg','Dimensioned top projection of '+human(cid),'Dimensioned projection; lower and upper levels overlap in this top view.')
        downloads=[('assembly.step','Native assembly STEP'),('assembly.glb','Native assembly GLB'),('assembly-meshes.json','Native tessellation JSON')]
        for part in ['base','lid','tray']:
            for ext in ['step','stl']:
                if f"{c['_result_root']}/{cid}/{part}.{ext}" in s.paths:downloads.append((part+'.'+ext,part.title()+' '+ext.upper()))
        body+='<p class="downloads">'+' · '.join(f'<a href="{prefix+name}">{label}</a>' for name,label in downloads)+'</p>'
        if not c.get('mass_complete'):body+='<p class="scope-note">This comparison omits the unknown populated legacy carrier mass and external electronics. Its mass is printed material only; it is excluded from the loaded baseline.</p>'
        failures=[]
        for r in c.get('containment_checks',[]):
            if not r['inside_with_margin']:failures.append([escape(r['id']),'cavity containment','outside the declared clearance boundary'])
        for r in c.get('component_pair_checks',[]):
            if not r['pass']:failures.append([escape(r['a']+' / '+r['b']),'hard envelope',number(r['gap_mm'])+' mm signed gap'])
        for r in c.get('printed_material_checks',[]):
            if not r['pass']:failures.append([escape(r['component']+' / '+r['printed_part']),'printed material',number(r['intersection_mm3'])+' mm³ intersection'])
        for r in c.get('keepout_checks',[]):
            if not r['pass']:failures.append([escape(human(r['keepout'])+' / '+human(r['obstacle'])),escape(human(r['kind'])),number(r['gap_mm'])+' mm signed gap' if 'gap_mm' in r else number(r['intersection_mm3'])+' mm³ intersection'])
        body+='<h3>Failed represented constraints</h3>'+(table(['Objects / condition','Constraint','Observed modeled geometry'],failures) if failures else '<p>No represented constraint failed in this case. Unmodeled installation requirements remain open.</p>')
        mass=c['mass_properties'];body+='<details><summary>Complete modeled mass and center-of-gravity ledger</summary>'+table(['Item','Mass (g)','CG in CAD frame (mm)','Basis'],[[escape(human(r['name'])),number(r['mass_g']),cell(r['com_mm']),escape(r['basis'])] for r in mass['entries']])+'</details><p><a href="'+prefix+'report.json">Full checks, all pair gaps and unresolved gates</a></p></section>'
    body+='<h2>Measurements still needed</h2><ul><li>Owned chassis revision, stock-box cross-sections, roof/rail mount coordinates and complete steering, tire, suspension and body-hinge sweeps.</li><li>Actual component heights and masses, plug mating lengths, cable bend/coil envelope and retained FPC routing.</li><li>All-direction antenna clearance and installed RF/EMI tests; enclosed thermal behavior and load-bearing mount strength.</li><li>Scale/axis checks, a physical mockup, weighed printed parts and measured loaded CG.</li></ul>'
    return body


def loaded(s):
    rows=s.json('results/loaded-crawler/summary.json')
    manifest=s.json('results/loaded-crawler/manifest.json')
    body='<p class="lede">A generic miniature crawler carries the CAD-derived mass and collision envelope through declared grade, side-slope and obstacle cases. Signed motion, inversion and clearance failures remain visible.</p><div class="scope-note"><strong>Uncalibrated rigid-body evidence.</strong> Tire friction, wheel torque, suspension, braking and base mass are assumptions. This is not a measured Redcat digital twin, a payload rating, a physical stopping test or an autonomous route trial.</div>'
    if rows is None:return body+pending('Loaded crawler')
    body+=tools_block(manifest)
    body+='<p><strong>Payload lineage:</strong> EXP-011 consumes the original EXP-010 model allocation: 413.1757 g nominal and 516.469625 g conservative. EXP-011 was not rerun with EXP-013; that revision changes the carriage geometry and mass without replacing these recorded runs.</p>'
    selected=next((r for r in rows if r['name']=='grade_b0.6_cad_conservative_s20_mu0.6'),None)
    nominal=next((r for r in rows if r['name']=='grade_b0.6_cad_nominal_s0_mu0.6'),None)
    if selected:
        body+='<div class="scope-note"><strong>Positive command progress does not establish a controlled run or return to rest.</strong> The preregistered poster case advances '+number(selected.get('command_end_progress_m'),6)+' m during the command, then ends the two-second zero-torque coast at '+number(selected.get('terminal_chassis_speed_m_s'),6)+' m/s. Its coast displacement is '+number(selected.get('coast_signed_progress_m'),6)+' m and full-run signed displacement is '+number(selected.get('signed_progress_m'),6)+' m.'
        if nominal:body+=' Even the level-ground nominal case advances '+number(nominal.get('command_end_progress_m'),6)+' m during the command and ends the coast at '+number(nominal.get('terminal_chassis_speed_m_s'),6)+' m/s.'
        body+=' Neither result is physical braking evidence or mission acceptance.</div>'
    if 'results/loaded-crawler/poster.png' in s.paths:
        body+=figure('assets/lab/results/loaded-crawler/poster.png','Static poster from the recorded loaded crawler preview','Recorded-state preview poster; the saved trajectory and camera are preserved in the producing preview artifact.')
    if 'results/loaded-crawler/preview.html' in s.paths:
        body+='<h2>Recorded motion preview</h2><p>The preview replays saved states. It does not simulate new physics in the browser. Choose a retained case and inspect its recorded failures.</p><iframe class="recorded-preview" title="Recorded loaded crawler motion preview" data-recorded-src="assets/lab/results/loaded-crawler/preview.html.txt"></iframe><p id="recorded-load-status" class="viewer-status" aria-live="polite">Loading the saved-state preview…</p><p><a href="assets/lab/results/loaded-crawler/preview.html.txt" download="preview.html">Download offline preview source</a></p>'
    else:body+='<p class="pending">The recorded-state preview is not in this committed snapshot yet.</p>'
    for candidate in ['loaded-crawler.png','loaded.png','summary.png','poster.png']:
        if 'results/loaded-crawler/'+candidate in s.paths:
            body+=figure('assets/lab/results/loaded-crawler/'+candidate,'Recorded loaded crawler result figure','Producing-run result artifact.');break
    outcomes={}
    for row in rows:outcomes[row.get('outcome','unspecified')]=outcomes.get(row.get('outcome','unspecified'),0)+1
    body+='<h2>Every retained outcome</h2>'+table(['Model outcome','Case count'],[[escape(human(k)),str(v)] for k,v in sorted(outcomes.items())])
    body+='<p>The recorded outcome label summarizes its declared command-period criterion. Full-run signed displacement and the later coast can tell a different story; negative displacement is rollback. Peak tilt and sustained inversion are separate metrics. The nonzero coast distance follows the declared unpowered interval and must not be described as a measured braking distance.</p>'
    body+=table(['Recorded case','Group','Base / payload (kg)','Grade / side slope (°)','Friction','Command progress (m)','Full-run progress (m)','Coast displacement (m)','Terminal speed (m/s)','Peak tilt (°)','Sustained inversion','Minimum payload / wheel gap (m)','Outcome','Raw trace'],[[f'<code>{escape(r["name"])}</code>',escape(human(r.get('group',''))),number(r.get('base_mass_kg'))+' / '+number(r.get('payload_kg')),number(r.get('slope_deg'))+' / '+number(r.get('side_slope_deg')),number(r.get('friction')),number(r.get('command_end_progress_m')),number(r.get('signed_progress_m')),number(r.get('coast_signed_progress_m')),number(r.get('terminal_chassis_speed_m_s')),number(r.get('peak_tilt_deg')),cell(r.get('sustained_inversion')),number(r.get('minimum_payload_wheel_gap_m')),escape(human(r.get('outcome',''))),link(s.url('results/loaded-crawler/'+r['name']+'.csv'),'CSV')] for r in rows],'loaded-cases',True)
    body+='<h2>Limits and reproduction</h2><p>The full supplied collision cuboid includes air between the printed enclosure and roof-mounted parts. Its geometric center differs from the mass CG. Both frames are declared in the payload file. The generic suspension and rigid cylindrical contacts do not reproduce the real vehicle’s live axles, tires or soil. Base mass, payload position, steering/body clearance, damping and motor behavior need calibration.</p><p><a href="assets/lab/results/loaded-crawler/summary.json">All numerical case fields</a> · <a href="assets/lab/configs/packaging/physics-protocol.json">Frozen case matrix and acceptance criteria</a> · '+link(s.url('experiments/loaded_crawler.py'),'Exact producing model source')+'</p>'
    return body


def build(root,lab,revision='HEAD',three_tarball=None):
    root=Path(root);s=Snapshot(lab,revision);out=root/'engineering';assets=out/'assets'
    assets.mkdir(parents=True,exist_ok=True)
    local=assets/'lab'
    if local.exists():shutil.rmtree(local)
    copied=[]
    prefixes=['configs/integrated-electronics/','configs/packaging/','results/integrated-electronics/','results/packaging/','results/loaded-crawler/']
    for name in sorted(s.paths):
        if not (any(name.startswith(p) for p in prefixes) or name.startswith(('results/packaging-service-v2/','results/packaging-complete-openings/')) or name=='results/execution-context-20261202.json'):continue
        suffix=Path(name).suffix.lower()
        selected=(name.startswith('configs/') or suffix in {'.json','.svg','.png','.html','.js','.css','.glb','.step','.stl','.txt'} or name.endswith('logical-net-buses.csv'))
        if not selected:continue
        content=s.read(name);asset_name=name+'.txt' if Path(name).suffix.lower()=='.html' else name;target=local/asset_name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(content)
        copied.append({'source_path':name,'public_path':'engineering/assets/lab/'+asset_name,'sha256':hashlib.sha256(content).hexdigest(),'bytes':len(content)})
    for filename,title,renderer in [('index.html','From pin networks to loaded motion',overview),('electronics.html','Electronics, power and control',electronics),('packaging.html','Carriage CAD and payload budget',packaging),('loaded.html','Loaded crawler: every recorded case',loaded)]:
        (out/filename).write_text(frame(title,renderer(s),filename,s.commit))
    vendor_metadata=install_vendor(root,three_tarball)
    (assets/'engineering.css').write_text(CSS)
    (assets/'tables.js').write_text(TABLE_JS)
    (assets/'cad-viewer.js').write_text(VIEWER_JS)
    provenance={'source_repository':LAB_URL,'source_commit':s.commit,'copied_files':copied,'renderer':{'python':platform.python_version(),'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},'viewer':vendor_metadata,'routes':['engineering/'+n for n,_ in SECTIONS]}
    (assets/'publication-manifest.json').write_text(json.dumps(provenance,indent=2)+'\n')
    return provenance


CSS='''.engineering .lede{font-size:1.16rem;max-width:70ch}.engineering-nav{flex-wrap:wrap;margin:1rem 0 2rem;padding:1rem 0;border-block:1px solid var(--line);gap:1.4rem}.engineering-nav a[aria-current]{text-decoration:underline;font-weight:800}.scope-note,.pending{background:#fff7df;border-left:4px solid #a67418;padding:1.2rem;margin-block:1.5rem}.engineering-cards{display:grid;grid-template-columns:repeat(3,1fr);gap:1.2rem;margin:2rem 0}.engineering-cards article{padding:1.4rem;background:var(--tint);border-top:3px solid var(--forest)}.engineering-cards h2{font-size:1.4rem;margin-top:0}.engineering-cards .eyebrow{font-size:.72rem}.table-scroll{overflow:auto;max-height:640px;border:1px solid var(--line);margin:1rem 0 2rem}.engineering .table-scroll table{display:table;margin:0;width:100%;font-size:.86rem}.table-scroll thead{position:sticky;top:0;z-index:1}.table-scroll th{background:#e6eee5}.table-scroll td{max-width:40rem;min-width:5rem;overflow-wrap:anywhere}.table-scroll tr[hidden]{display:none}.table-scroll code{font-size:.86em}.table-scroll details{min-width:15rem}.table-scroll dl{margin:.7rem 0}.table-scroll dt{font-weight:700;margin-top:.6rem}.table-scroll dd{margin:0}.search-label{display:flex;gap:1rem;align-items:center;font-weight:600;margin-top:1.2rem}.search-label input{flex:1;max-width:36rem;padding:.6rem;border:1px solid #78917f;border-radius:3px;font:inherit}.table-count{font-size:.85rem;color:var(--muted);margin:.4rem 0}.fail{color:#963b22}.pass{color:#21603a}figcaption{font-size:.9rem;color:var(--muted)}.downloads{line-height:2}.viewer-controls{display:flex;align-items:center;gap:1rem;flex-wrap:wrap;background:var(--tint);padding:1rem}.viewer-controls label{display:flex;align-items:center;gap:.4rem}.viewer-controls select,.viewer-controls button{font:inherit;padding:.35rem}.cad-viewer{height:480px;background:#e9ede8;border:1px solid var(--line);overflow:hidden}.cad-viewer canvas{display:block;max-width:100%;touch-action:none}.viewer-status{font-size:.9rem;margin:.5rem 0;color:var(--muted)}.recorded-preview{width:100%;height:700px;border:1px solid var(--line);background:#e9ede8}.source-note h2{font-size:1.1rem;margin:0 0 .6rem}.engineering details>summary{cursor:pointer;font-weight:650}.engineering .result-case{padding:1rem 0 2rem}@media(max-width:720px){.engineering-cards{grid-template-columns:1fr}.cad-viewer{height:390px}.search-label{display:block}.search-label input{display:block;width:100%;margin-top:.5rem}.recorded-preview{height:650px}}
'''
TABLE_JS='''document.querySelectorAll('[data-recorded-src]').forEach(async frame=>{const status=document.getElementById('recorded-load-status');try{const response=await fetch(frame.dataset.recordedSrc);if(!response.ok)throw Error('Saved preview is unavailable');frame.srcdoc=await response.text();if(status)status.textContent='Loaded recorded states; no new physics runs in this preview.';}catch(error){if(status)status.textContent='Recorded preview unavailable: '+error.message+'. Use the preserved source download and poster.';}});
document.querySelectorAll('[data-search]').forEach(input=>{const table=document.getElementById(input.dataset.search);const rows=[...table.tBodies[0].rows];const count=document.getElementById('count-'+input.dataset.search);input.addEventListener('input',()=>{const query=input.value.trim().toLowerCase();let shown=0;for(const row of rows){row.hidden=!row.textContent.toLowerCase().includes(query);if(!row.hidden)shown++;}count.textContent=shown+' of '+rows.length+' rows';});});\n'''
VIEWER_JS='''import * as THREE from 'three';
import {OrbitControls} from './vendor/OrbitControls.js';
const host=document.getElementById('cad-viewer'),status=document.getElementById('cad-view-status');
const scene=new THREE.Scene();scene.background=new THREE.Color('#e9ede8');
const camera=new THREE.PerspectiveCamera(40,1,.0001,10);camera.up.set(0,0,1);
const renderer=new THREE.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,2));host.appendChild(renderer.domElement);
const controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=true;
scene.add(new THREE.HemisphereLight(0xffffff,0x53614e,2.3));const light=new THREE.DirectionalLight(0xffffff,3);light.position.set(.2,-.3,.5);scene.add(light);
let group=new THREE.Group(),keepouts=new THREE.Group(),bounds=new THREE.Box3(),generation=0;scene.add(group,keepouts);
const colors={base:'#7e9690',lid:'#b9c8c3',tray:'#a4acba',pi:'#326e42',esp32:'#34465d','gnss':'#a6473f','safety-carrier':'#b28e4d','gnss-antenna':'#2f3435','gnss-coax-coil':'#4b5051',camera:'#273b40'};
function visibility(){for(const mesh of group.children){const n=mesh.name;mesh.visible=n==='lid'?document.getElementById('show-lid').checked:n==='tray'?document.getElementById('show-tray').checked:mesh.userData.proxy?document.getElementById('show-proxies').checked:true;}keepouts.visible=document.getElementById('show-keepouts').checked;}
function reset(){const center=bounds.getCenter(new THREE.Vector3()),size=bounds.getSize(new THREE.Vector3()),r=Math.max(size.x,size.y,size.z);controls.target.copy(center);camera.position.copy(center).add(new THREE.Vector3(r*1.2,-r*1.55,r*1.05));camera.lookAt(center);controls.update();}
function dispose(g){for(const m of g.children){m.geometry?.dispose();if(Array.isArray(m.material))m.material.forEach(x=>x.dispose());else m.material?.dispose();}g.clear();}
async function load(){const gen=++generation,id=document.getElementById('cad-case').value;status.textContent='Loading native tessellation…';try{const prefix='assets/lab/'+id+'/';const responses=await Promise.all([fetch(prefix+'assembly-meshes.json'),fetch(prefix+'export-coordinates.json')]);if(responses.some(r=>!r.ok))throw Error('Native mesh artifact unavailable');const [data,meta]=await Promise.all(responses.map(r=>r.json()));if(gen!==generation)return;dispose(group);dispose(keepouts);for(const obj of data.objects){const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.Float32BufferAttribute(obj.vertices.flat().map(v=>v/1000),3));geo.setIndex(obj.triangles.flat());geo.computeVertexNormals();const proxy=obj.representation==='component-envelope-proxy';const material=new THREE.MeshStandardMaterial({color:colors[obj.name]||'#537c5c',roughness:.7,metalness:.05,transparent:!proxy,opacity:obj.name==='base'?.62:.85,side:THREE.DoubleSide});const mesh=new THREE.Mesh(geo,material);mesh.name=obj.name;mesh.userData.proxy=proxy;group.add(mesh);}for(const box of meta.keepout_boxes_mm||[]){const geo=new THREE.BoxGeometry(...box.size.map(v=>v/1000));const lines=new THREE.LineSegments(new THREE.EdgesGeometry(geo),new THREE.LineBasicMaterial({color:'#b36c08'}));lines.position.set(...box.min.map((v,i)=>(v+box.size[i]/2)/1000));lines.name=box.id;keepouts.add(lines);geo.dispose();}bounds.setFromObject(group);visibility();reset();status.textContent=data.objects.length+' native CAD objects. Electronics are envelope proxies; orange outlines show declared service/RF zones. Lid and tray controls reveal internal levels.';}catch(error){status.textContent='3D viewer unavailable: '+error.message+'. Use the native downloads and dimensioned SVG below.';}}
for(const id of ['show-lid','show-tray','show-proxies','show-keepouts'])document.getElementById(id).addEventListener('change',visibility);document.getElementById('cad-case').addEventListener('change',load);document.getElementById('reset-view').addEventListener('click',reset);
new ResizeObserver(()=>{const w=host.clientWidth,h=host.clientHeight;renderer.setSize(w,h);camera.aspect=w/h;camera.updateProjectionMatrix();}).observe(host);
function animate(){requestAnimationFrame(animate);controls.update();renderer.render(scene,camera);}animate();load();
'''

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lab',type=Path,default=ROOT.parent/'autonomous-crawler-lab')
    parser.add_argument('--revision',default='HEAD',help='Immutable lab snapshot to publish; defaults to lab HEAD')
    parser.add_argument('--three-tarball',type=Path,help='Optional official0.187.0 archive; integrity and payloads strictlyverified')
    args=parser.parse_args();manifest=build(ROOT,args.lab,args.revision,args.three_tarball)
    print(json.dumps({'source_commit':manifest['source_commit'],'copied_files':len(manifest['copied_files']),'routes':manifest['routes']},indent=2))
