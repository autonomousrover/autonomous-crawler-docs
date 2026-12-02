"""Publish solar engineering pages AFTER build_integrated_engineering.py.

All copied bytes come from a single immutable lab Git object. Public motion
classification comes exclusively from the separate adjudication, never raw
018/020 outcome labels. Revised029 classifications use that runner's qualified
geometry+motion flags. This adapter owns no registry or shared navigation.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from html import escape
import hashlib
import json
import math
from pathlib import Path
import platform
import re

from build_integrated_engineering import Snapshot, cell, figure, frame, human, link, number, table, tools_block

ROOT=Path(__file__).resolve().parents[1]
SECTIONS=[('solar.html','Solar integration'),('solar-cad.html','Native CAD'),
          ('solar-power.html','Protected power'),('solar-energy.html','Daily energy'),
          ('solar-dynamics.html','Adjudicated motion')]
ADJUDICATION='results/solar-adjudication/adjudicated-summary.json'
MIRROR='engineering/assets/lab/'


def mirror_owned(name):
    return (name.startswith(('configs/solar/','results/solar-','results/visual-captures-solar-20261202/',
                             'results/visual-captures-solar-revision-20261202/','web/solar/')) or
            (name.startswith('notes/solar') and name.endswith('.md')))


def transport_original(name):
    return (name.startswith(('results/solar-service-revision/','results/solar-routed-clearance/'))
            and (Path(name).name in {'assembly-meshes.json','assembly.glb'}or Path(name).suffix.lower()=='.step'))


def selected(name):
    return mirror_owned(name)and not transport_original(name)


def local(name,label):
    return f'<a href="assets/lab/{escape(name,quote=True)}">{escape(label)}</a>'


def iframe(path,title):
    return (f'<iframe class="recorded-preview" src="assets/lab/{escape(path,quote=True)}" '
            f'title="{escape(title,quote=True)}" loading="lazy" style="height:850px"></iframe>'
            f'<p>{local(path,"Open interactive view in its own page")}</p>')


def source_block(s,folder):
    path=next((f'results/{folder}/{name}'for name in ['run-manifest.json','manifest.json']
               if f'results/{folder}/{name}'in s.paths),None)
    if path is None:return '<p>Producing manifest is not present in this snapshot.</p>'
    manifest=s.json(path)
    if manifest.get('runtime')and not manifest.get('tools'):manifest={**manifest,'tools':manifest['runtime']}
    return tools_block(manifest)+f'<p>{local(path,"Exact producing tools, input snapshot and output hashes")}</p>'


def recorded_figure(s,path,caption):
    return figure('assets/lab/'+path,caption,caption)if path in s.paths else''


def notebooks(*ids):
    return '<p>Research notebooks: '+ ' · '.join(
        f'<a href="../history/stages/{ident}.html">{escape(human(ident))}</a>'for ident in ids)+'</p>'


def inventory_table(s,path='configs/solar/inventory.json',table_id='solar-components'):
    rows=s.json(path,{}).get('components',[])
    values=[]
    for r in rows:
        values.append([f'<code>{escape(r["id"])}</code>',escape(str(r.get('part',r.get('name','')))),
                       escape(r.get('scope','')),escape(r.get('group','')),cell(r.get('quantity')),
                       cell(r.get('mass_nominal_g')),cell(r.get('mass_low_g')),cell(r.get('mass_high_g')),
                       escape(r.get('mass_basis','')),link(r.get('product_url',''),'Product'),
                       link(r.get('manual_url',''),'Manual'),escape(r.get('manual_revision',''))])
    return (f'<p>All <strong>{len(rows)} component rows</strong> are retained, including base and excluded alternatives. '
            'Mass fields are row totals; quantity does not multiply them. Assembled-module internal BOM rows '
            'are identified by their declared scope rather than silently added a second time.</p>'+
            table(['ID','Component','Scope','Assembly','Qty','Nominal g','Low g','High g','Mass basis',
                   'Product','Manual','Manual revision'],values,table_id,True))


def overview(s,adjudicated):
    cases=s.json('results/solar-packaging/summary.json',{}).get('cases',[])
    body='<p class="lede">Solar generation, protected battery power, a shutdown reserve and every payload component are now represented in one reproducible model. The expanded packaging remains unresolved; none of these studies validates the real crawler.</p>'
    body+='<div class="scope-note"><strong>Current engineering outcome:</strong> the frozen full geometry has mount/tire interference and unresolved enclosure clearances. Its poor motion is not a mass-only result. A separate isolated control disables payload contacts to study mass, CG and drivetrain effects; that control is nonphysical.</div>'
    body+='<div class="engineering-cards">'
    for filename,title,text in [
        ('solar-cad.html','Inspect the complete payload','Four native-panel CAD cases, printed solids, component masses and retained fit failures.'),
        ('solar-power.html','Keep control powered','Functional power-path, independent pack protection and capacitor-backed shutdown scenarios.'),
        ('solar-energy.html','Balance a day of operation','Solar, actuation, sleep and Pi duty schedules under explicit weather and charging assumptions.'),
        ('solar-dynamics.html','Read corrected motion results','Full geometry and a contact-disabled control, classified by the independent adjudication.')]:
        body+=f'<article><h2><a href="{filename}">{title}</a></h2><p>{text}</p></article>'
    body+='</div><h2>Payload size and mass</h2>'
    body+=table(['Frozen case','Nominal payload g','High-sensitivity g','Hard envelope','Declared keepouts'],
                [[escape(r['case_id']),cell(r['mass_properties']['nominal_mass_g']),
                  cell(r['mass_properties']['conservative_mass_g']),
                  'met' if r['hard_envelope_pass'] else 'not met',
                  'met' if r['represented_keepouts_pass']else'not met']for r in cases])
    body+='<p>The payload excludes the base glider and includes the battery once. Printed mass comes from native material volume × declared density once. Mass ranges are assumptions, not measured tolerances or a vehicle payload rating. Supplier leads retain their native pose and unresolved routing.</p>'
    body+='<h2>Every component, source and mass allocation</h2>'+inventory_table(s)
    body+=f'<p>{local("configs/solar/inventory.csv","Download component table CSV")} · {local("configs/solar/inventory.json","Structured inventory and sources")} · {local("configs/solar/source-inventory.json","Manufacturer research and design assumptions")}</p>'
    body+='<h2>What the vehicle still needs</h2><p>The provisional Redcat Ascent18 HS baseline is 218 × 130 × 114 mm, with a 155 mm wheelbase and 60 mm tires. Actual glider mass, track, mounting coordinates and CG are unmeasured. A larger enclosure does not establish suspension clearance, structural strength, RF performance, cooling, weather protection or safe battery charging.</p>'
    return body+notebooks('solar-hardware-014','solar-powerpath-015','solar-energy-016','solar-assembly-017',
                         'solar-loaded-018','solar-feasibility-019','solar-isolated-load-020',
                         'solar-trace-adjudication-021','solar-feasibility-022')


def cad(s,adjudicated):
    body='<p class="lede">Rotate, explode and inspect the executed solar/battery/electronics assembly. Four cases compare the old-box constraint with an expanded custom box and two unscaled supplier panel models.</p>'
    body+='<div class="scope-note">Electronics are installed-envelope proxies. Supplier panel STEP is native geometry, including straight leads and connectors. All represented fit failures are retained; full installation acceptance remains false. Compound-native boolean artifacts are documented separately from genuine service and P105 antenna conflicts.</div>'
    body+=iframe('web/solar/cad.html','Four-case native solar CAD viewer')
    body+=recorded_figure(s,'results/solar-packaging/expanded-solar-custom-P126/dimensions-top.svg','Frozen P126 top projection; component envelopes and service zones are separate from physical installation acceptance.')
    cases=s.json('results/solar-packaging/summary.json',{}).get('cases',[])
    body+='<h2>Frozen cases and downloads</h2>'+table(['Case','Nominal / high g','CG in CAD mm','STEP / GLB','Detailed handoff'],[
        [escape(r['case_id']),cell(r['mass_properties']['nominal_mass_g'])+' / '+cell(r['mass_properties']['conservative_mass_g']),
         cell(r['mass_properties']['nominal_com_mm']),local(f'results/solar-packaging/{r["case_id"]}/assembly.step','STEP')+' · '+local(f'results/solar-packaging/{r["case_id"]}/assembly.glb','GLB'),
         local(f'results/solar-packaging/{r["case_id"]}/report.json','Fit report')+' · '+local(f'results/solar-packaging/{r["case_id"]}/payload-for-physics.json','Mass / CG / inertia / collisions')]
        for r in cases])
    body+='<h2>Model boundaries</h2><p>Printed parts use native solid volume and declared density. Per-row high masses produce a separate weighted CG and inertia; higher total mass does not automatically raise CG. Group cuboid inertia and separated conservative collision boxes are approximations. Individual native panel solid boxes retain the unresolved cable and connector pose.</p>'
    body+=f'<p>{local("notes/solar-packaging.md","Detailed CAD audit, numeric results and boolean limitations")} · <a href="solar.html#solar-components">Every component mass and source</a></p>'
    return body+source_block(s,'solar-packaging')+notebooks('solar-assembly-017')


def power(s,adjudicated):
    data=s.json('results/solar-power/results.json',{})
    body='<p class="lede">The model separates solar charging, protected pack power, always-on control and a reserve-backed compute shutdown. These are functional state and energy envelopes, not switching-device SPICE or qualified hardware.</p>'
    body+='<div class="scope-note">The BQ25798 power path, independent BQ28Z610-R1 protection, TPS2121/TPS63070 reserve path and BQ24640/BQ33100 capacitor management are proposed design allocations. Capacitor readiness, cell balance, current limits, watchdog behavior and cold-start bias remain bench requirements. No modeled charging result authorizes charging the actual battery.</div>'
    body+=iframe('results/solar-power/viewer.html','Functional solar power and shutdown reserve scenarios')
    body+=recorded_figure(s,'results/solar-power/reserve.svg','Recorded functional shutdown-reserve cases; capacitance and loads are model assumptions.')
    body+='<h2>Every retained reserve scenario</h2>'+table(['Case','Capacitance F','Load W','Requested s','Completed criterion','Held s','Reason'],[
        [escape(r['id']),cell(r.get('inputs',{}).get('capacitance_f')),cell(r.get('inputs',{}).get('load_w')),
         cell(r.get('inputs',{}).get('duration_s')),cell(r.get('completed')),cell(r.get('hold_s')),escape(human(r.get('reason','')))]
        for r in data.get('reserve',[])],'solar-reserve',True)
    body+='<h2>Charging states and failure controls</h2>'+table(['Case','Recorded state','Charging enabled','Default charge A','Hardware authorization'],[
        [escape(r['id']),cell(r.get('state')),cell(r.get('charging_enabled')),cell(r.get('watchdog_default_charge_a')),
         cell(r.get('actual_hardware_charge_authorized'))]for r in data.get('charging',[])],'solar-charging',True)
    body+='<h2>Limits</h2><ul>'+''.join('<li>'+escape(str(x))+'</li>'for x in data.get('limitations',[]))+'</ul>'
    body+=f'<p>{local("notes/solar-feasibility.md","Power and integrated feasibility notes")} · {local("results/solar-power/results.json","All recorded values and traces")}</p>'
    return body+source_block(s,'solar-power')+notebooks('solar-hardware-014','solar-powerpath-015')


def energy(s,adjudicated):
    data=s.json('results/solar-energy/summary.json',{});rows=data.get('cases',[])
    successful=sum(bool(r.get('energy_available_for_full_schedule'))for r in rows)
    body=f'<p class="lede">The model completes the requested 24-hour load schedule in <strong>{successful} of {len(rows)} frozen energy cases</strong>. This is schedule availability under the stated starting battery and weather assumptions, not perpetual operation or a field range guarantee.</p>'
    body+='<div class="scope-note">Solar input, temperature, orientation, battery capacity, converter losses, motor duty and Pi duty are assumptions. The energy ledger separates requested load, served load and unserved energy. Final stored energy matters; a one-day completed schedule does not establish a repeatable daily balance.</div>'
    body+=iframe('results/solar-energy/index.html','Frozen solar energy schedules and ledger')
    body+=recorded_figure(s,'results/solar-energy/energy-comparison.png','Frozen daily energy schedules, including unserved-load failures; one completed day does not establish perpetual operation.')
    body+='<h2>Every energy schedule</h2>'+table(['Case','Panel','Sun scale','Controller / motion / Pi','Requested Wh','Served Wh','Unserved Wh','Final battery Wh','Schedule criterion'],[
        [escape(r['case']['id']),escape(r['case'].get('panel','')),cell(r['case'].get('sun_scale')),
         escape(str(r['case'].get('controller','')))+' / '+cell(r['case'].get('motion_duty'))+' / '+escape(str(r['case'].get('pi',''))),
         cell(r.get('requested_load_wh')),cell(r.get('served_load_wh')),cell(r.get('unserved_wh')),cell(r.get('final_battery_wh')),
         'met'if r.get('energy_available_for_full_schedule')else'not met']for r in rows],'solar-energy-cases',True)
    body+=f'<p>{local("notes/solar-energy.md","Energy model assumptions and interpretation")} · {local("results/solar-energy/summary.json","All energy ledger fields")}</p>'
    return body+source_block(s,'solar-energy')+notebooks('solar-energy-016')


def dynamics(s,adjudicated):
    body='<p class="lede">Motion conclusions use the independently adjudicated criteria. Historical raw labels remain preserved for reproducibility and are not the public classification.</p>'
    body+='<div class="scope-note"><strong>Full geometry:</strong> mount/tire interference confounds loaded motion; this is not a mass-only result. <strong>Isolated control:</strong> payload contacts disabled, which is nonphysical and cannot establish actual ground clearance or installation feasibility. It separates mass/CG/drivetrain effects from payload collision.</div>'
    grouped=defaultdict(list)
    for r in adjudicated:grouped[r['study']].append(r)
    body+='<h2>Adjudicated modeled criterion</h2>'
    for study,rows in sorted(grouped.items()):
        met=sum(r['corrected_modeled_gate_met']for r in rows)
        changed=sum(r.get('original_modeled_gate_met')!=r['corrected_modeled_gate_met']for r in rows)
        body+=f'<p><strong>{escape(human(study))}: {met} of {len(rows)}</strong> met the corrected modeled criterion; {changed} historical labels changed. This is evidence about the declared simulation only.</p>'
    body+='<h2>Full geometry replay</h2>'+iframe('web/solar/dynamics.html','Full geometry crawler motion with mount/tire interference')
    body+=recorded_figure(s,'results/solar-dynamics/dynamics.svg','Full geometry results retain mount/tire interference and cannot isolate a mass effect.')
    body+='<h2>Isolated mass / CG control</h2><p>This replay uses payload contacts disabled. Inspect it alongside the full geometry; do not treat it as a physical installation.</p>'+iframe('web/solar/dynamics.html?study=isolated','Nonphysical isolated mass and CG control')
    body+=recorded_figure(s,'results/solar-dynamics-isolated/dynamics.svg','Isolated control with payload collisions disabled; a nonphysical comparison of mass, CG and drivetrain behavior.')
    body+=recorded_figure(s,'results/solar-adjudication/comparison.svg','Independent adjudication of recorded traces; historical raw fields remain preserved.')
    body+='<h2>Every adjudicated case</h2>'+table(['Study','Case','Panel / profile','Total kg','Grade / friction / obstacle m','Adjudicated modeled criterion','Historical label','Progress m','Coast rollback m','Overturned','Scope'],[
        [escape(human(r['study'])),f'<code>{escape(r["name"])}</code>',
         escape(str(r.get('config',{}).get('panel','')))+' / '+escape(str(r.get('config',{}).get('profile',''))),
         cell(r.get('total_mass_kg')),cell(r.get('config',{}).get('slope_deg'))+' / '+cell(r.get('config',{}).get('friction'))+' / '+cell(r.get('config',{}).get('obstacle_m')),
         'met'if r['corrected_modeled_gate_met']else'not met',
         'met (historical)'if r.get('original_modeled_gate_met')else'not met (historical)',
         cell(r.get('distance_m')),cell(r.get('coast_rollback_m')),cell(r.get('overturned')),escape(r.get('scope',''))]
        for r in adjudicated],'solar-adjudicated-cases',True)
    body+='<p>Adjudication corrects the ground-contact XY drift and obstacle-clearance criteria. Original labels from the full-geometry and isolated runs remain in their raw artifacts. The corrected decision uses the explicitly recorded adjudicated fields; it does not alter the saved simulation traces.</p>'
    body+=f'<p>{local(ADJUDICATION,"Independent adjudicated summary")} · {local("notes/solar-dynamics-review.md","Full geometry, isolated control and criterion review")} · {local("notes/solar-feasibility.md","Integrated feasibility limits")}</p>'
    return body+source_block(s,'solar-adjudication')+source_block(s,'solar-dynamics')+source_block(s,'solar-dynamics-isolated')+notebooks('solar-loaded-018','solar-isolated-load-020','solar-trace-adjudication-021','solar-feasibility-022')


_baseline_overview=overview
_baseline_cad=cad
_baseline_energy=energy
_baseline_dynamics=dynamics
REVISION_CAPTURE_PREFIX='results/visual-captures-solar-revision-20261202/'


def completed_summary(s,folder):
    """A committed summary alone must not promote an incomplete run."""
    if f'results/{folder}/summary.json'not in s.paths:return None
    if not any(f'results/{folder}/{name}'in s.paths for name in ['run-manifest.json','manifest.json']):return None
    return s.json(f'results/{folder}/summary.json')


def current_cad(s):
    for revision,folder in [('028','solar-routed-clearance'),('023','solar-service-revision')]:
        data=completed_summary(s,folder)
        if data is not None:
            if not isinstance(data,dict)or not isinstance(data.get('cases'),list):
                raise ValueError('Revision CAD summary must contain cases')
            return revision,folder,data['cases']
    return None


def available_iframe(s,path,title):
    return iframe(path,title)if path.split('?',1)[0]in s.paths else'<p class="pending">The recorded viewer is not committed in this snapshot.</p>'


def history(title,body):
    return '<details class="retained-history"><summary>'+escape(title)+'</summary><p>Retained historical model evidence below describes its own frozen inputs, not the current design.</p>'+body+'</details>'


def revision_notebooks(s,*ids):
    present=[ident for ident in ids if f'research/notebooks/{ident}.md'in s.paths]
    return notebooks(*present)if present else''


def mass_table(s,folder,cases,table_id):
    rows=[]
    for r in cases:
        prefix=f'results/{folder}/{r["case_id"]}/';downloads=[]
        for filename,label in [('assembly.step.gz','STEP (gzip)'),('assembly.step','STEP'),('assembly.glb.gz','GLB (gzip)'),('assembly.glb','GLB'),('report.json','Fit report'),
                               ('payload-for-physics.json','Mass/CG/inertia'),('component-ledger.csv','Every component + native part')]:
            if prefix+filename in s.paths and selected(prefix+filename):downloads.append(local(prefix+filename,label))
        m=r['mass_properties']
        rows.append([f'<code>{escape(r["case_id"])}</code>',cell(m['nominal_mass_g']),cell(m['conservative_mass_g']),
                     cell(m.get('nominal_com_mm')),'met'if r['hard_envelope_pass']else'not met',
                     'met'if r['represented_keepouts_pass']else'not met',cell(r.get('printed_mass_removed_g')),
                     ' · '.join(downloads)])
    return table(['Case','Nominal g','High g','CAD CG mm','Hard geometry','Keepouts','Printed g removed','Exact artifacts'],rows,table_id,True)


def derived_material_table(s,folder,cases):
    if not cases:return''
    path=f'results/{folder}/{cases[0]["case_id"]}/component-ledger.json'
    if path not in s.paths:return''
    derived=[r for r in s.json(path)if r.get('origin')=='native_material_volume']
    return '<h2>Native printed and carbon material in the reference case</h2><p>These derived parts add to the input inventory once; other camera poses have their own complete ledgers.</p>'+table(
        ['Native part','Material','Volume mm³','Nominal g','Low g','High g'],
        [[f'<code>{escape(r["id"])}</code>',escape(r.get('group','')),cell(r.get('volume_mm3')),
          cell(r['mass_nominal_g']),cell(r['mass_low_g']),cell(r['mass_high_g'])]for r in derived],
        'solar-native-materials',True)


def overview(s,adjudicated):
    current=current_cad(s)
    if current is None:return _baseline_overview(s,adjudicated)
    revision,folder,cases=current;met=sum(r['hard_envelope_pass']and r['represented_keepouts_pass']for r in cases)
    body=f'<p class="lede">The current solar assembly has a cell-face-up panel, explicitly routed PV leads, a compact GPS stalk and a central folding camera. <strong>{met} of {len(cases)} current CAD cases</strong> meet both represented hard-geometry and keepout checks. Physical installation remains unvalidated.</p>'
    motion=completed_summary(s,'solar-routed-dynamics');daily=completed_summary(s,'solar-revised-energy')
    if isinstance(motion,list):
        qualified=sum(r.get('modeled_gate_met')is True and r.get('modeled_geometry_gate_met')is True and r.get('motion_criteria_met')is True for r in motion)
        body+=f'<p>The coupled full-contact model criteria are met in <strong>{qualified} of {len(motion)} motion cases</strong>, including unladen controls. This is an uncalibrated simulation result.</p>'
    if daily is not None:
        schedules=daily['cases'];completed=sum(r.get('energy_available_for_full_schedule')is True for r in schedules)
        body+=f'<p><strong>{completed} of {len(schedules)} revised energy schedules</strong> avoid unmet load for the modeled day. Starting battery charge, weather and hypothetical charging assumptions remain explicit; this is not perpetual operation.</p>'
    body+='<div class="scope-note">The 100 mm camera, lower 50 mm control and folded pose trade visibility height against branch clearance and stability. The empty rear bracket carries no second camera. A modeled clearance pass does not qualify mounting strength, sealing, cable fatigue, camera field of view, RF behavior or the real vehicle.</div>'
    body+='<div class="engineering-cards">'
    cards=[('solar-cad.html','Routed assembly and folding camera','Inspect native panel-body geometry, cable passages and the retained failed stage023 revision.'),
           ('solar-dynamics.html','Geometry-qualified full-contact motion','Read current mass/CG/inertia and wheel-clearance checks alongside motion, overturn and obstacle outcomes.'),
           ('solar-energy.html','Compact-antenna daily energy','Updated antenna load sensitivities preserve initial charge, unmet-load and charging assumptions.'),
           ('solar-power.html','Protected power and shutdown reserve','Functional charging/protection/reserve evidence remains separate from physical circuit qualification.')]
    for filename,title,text in cards:body+=f'<article><h2><a href="{filename}">{title}</a></h2><p>{text}</p></article>'
    body+='</div><h2>Current complete payload mass</h2>'+mass_table(s,folder,cases,'solar-current-masses')
    body+='<p>Mass includes the selected battery and panel once; it excludes the modeled base glider. Native PETG/CF masses derive from material volume once. Cable mass allocations remain fixed when routes change. High values are sensitivities, not measured tolerances or a payload rating.</p>'
    inventory='configs/solar/revision-inventory.json'if'configs/solar/revision-inventory.json'in s.paths else'configs/solar/inventory.json'
    body+='<h2>Every current component and source</h2>'+inventory_table(s,inventory)
    body+=derived_material_table(s,folder,cases)
    body+='<p>The provisional Redcat dimensions are a reference, not usable enclosure space. Actual body fit, track, mounting coordinates, glider mass and CG remain unmeasured. The raised 83 mm box-bottom pose and wheel sweep are explicit model assumptions.</p>'
    body+=source_block(s,folder)+revision_notebooks(s,'solar-service-revision-023','solar-revised-energy-026',
                   'solar-routed-clearance-028','solar-routed-dynamics-029','solar-revision-final-027')
    old=_baseline_overview(s,adjudicated).replace('solar-components','solar-components-c0')
    return body+history('Historical C0: original heavy, interference-limited design',old)


def cad(s,adjudicated):
    current=current_cad(s)
    if current is None:return _baseline_cad(s,adjudicated)
    revision,folder,cases=current
    body='<p class="lede">Inspect the current cell-face-up panels, coiled PV routes, compact GPS antenna and centered folding camera. Cable and electronics geometry remains an explicitly allocated model.</p>'
    if revision=='028':
        body+='<div class="scope-note">Stage028 repairs the retained stage023 cable interference with rerouting and declared printed passages applied last. The repair was engineered using known failures and pre-freeze regression tests. Only bounded connector volumes are excepted; no native PV, electronics or carbon tube was cut.</div>'
    else:body+='<div class="scope-note">This first service/camera revision retains cable interferences. It does not establish routable or physically installed hardware.</div>'
    body+=available_iframe(s,f'web/solar/revision-cad.html?revision={revision}','Current folding-camera and routed-cable CAD')
    body+=mass_table(s,folder,cases,'solar-revision-cad-cases')
    if cases:body+=recorded_figure(s,f'results/{folder}/{cases[0]["case_id"]}/dimensions-top.svg','Executed current CAD top projection; different heights overlap in this projection.')
    body+='<p>The nominal camera faces forward in upright poses. The folded camera is parked and points down. Adjustable slots and a tethered hinge are concepts; field of view, branch impact/release, flex fatigue, retention, weather sealing and structural load paths remain unqualified. Removed printed material changes both mass and strength.</p>'
    body+='<p><a href="solar.html#solar-components">Current component/source inventory and native material masses</a></p>'
    body+=source_block(s,folder)+revision_notebooks(s,'solar-service-revision-023','solar-routed-clearance-028')
    previous=completed_summary(s,'solar-service-revision')
    if revision=='028'and previous is not None:
        retained=available_iframe(s,'web/solar/revision-cad.html?revision=023','Retained failed stage023 cable routing')
        retained+=mass_table(s,'solar-service-revision',previous['cases'],'solar-failed-023')
        body+=history('Retained failed stage023: cable/part interferences',retained)
    old=_baseline_cad(s,adjudicated).replace('solar.html#solar-components','solar.html#solar-components-c0')
    return body+history('Historical C0: original panel envelopes and native-lead pose',old)


def energy(s,adjudicated):
    data=completed_summary(s,'solar-revised-energy')
    if data is None:
        if current_cad(s)is None:return _baseline_energy(s,adjudicated)
        return '<p class="pending">Revised antenna energy results are not committed in this snapshot.</p>'+history('Historical stage016 daily energy',_baseline_energy(s,adjudicated))
    rows=data['cases'];success=sum(r.get('energy_available_for_full_schedule')is True for r in rows)
    nondepleting=sum(r.get('energy_available_for_full_schedule')is True and r.get('final_battery_wh',-1)>=r.get('initial_battery_wh',math.inf)-1e-9 for r in rows)
    body=f'<p class="lede">With the revised antenna loads, <strong>{success} of {len(rows)}</strong> synthetic daily schedules avoid unmet load; {nondepleting} also finish without depleting the initial battery store. These are modeled schedules, not perpetual operation or observed weather.</p>'
    body+='<div class="scope-note">Stage026 reuses the unchanged energy model with 0.033/0.066/0.100 W antenna increments when GNSS is on. Antenna bias/gain and current remain unverified. Motion loads are assumed rather than derived from stage029 shaft energy; charging remains hypothetical and the OEM-unknown baseline is inhibited.</div>'
    body+=available_iframe(s,'results/solar-revised-energy/index.html','Revised active-antenna energy schedules')
    body+=recorded_figure(s,'results/solar-revised-energy/energy-comparison.png','Revised antenna energy and unserved-load sensitivity; starting and final stored energy remain explicit.')
    body+=table(['Case','Panel','Antenna increment W','Sun scale','Requested Wh','Unserved Wh','Initial battery Wh','Final battery Wh','Schedule criterion'],[
        [escape(r['case']['id']),escape(r['case'].get('panel','')),cell(r['case'].get('antenna_increment_w',.066)),
         cell(r['case'].get('sun_scale')),cell(r.get('requested_load_wh')),cell(r.get('unserved_wh')),
         cell(r.get('initial_battery_wh')),cell(r.get('final_battery_wh')),'met'if r.get('energy_available_for_full_schedule')else'not met']for r in rows],
        'solar-revised-energy-cases',True)
    body+=source_block(s,'solar-revised-energy')+revision_notebooks(s,'solar-revised-energy-026')
    return body+history('Historical stage016 daily energy',_baseline_energy(s,adjudicated))


def dynamics(s,adjudicated):
    rows=completed_summary(s,'solar-routed-dynamics')
    if rows is None:
        if current_cad(s)is None:return _baseline_dynamics(s,adjudicated)
        return '<p class="pending">Current routed full-contact dynamics are not committed in this snapshot. Earlier interference-confounded motion does not classify the current design.</p>'+history('Historical C0 motion and independent adjudication',_baseline_dynamics(s,adjudicated))
    if not isinstance(rows,list):raise ValueError('Stage029 summary must be the runner list of case records')
    manifest=s.json('results/solar-routed-dynamics/run-manifest.json',{})
    if manifest.get('case_count',len(rows))!=len(rows):raise ValueError('Stage029 case count differs from its completed manifest')
    if any(r.get('modeled_gate_met')is True and not(r.get('modeled_geometry_gate_met')is True and r.get('motion_criteria_met')is True)for r in rows):
        raise ValueError('Stage029 qualified gate contradicts geometry/motion flags')
    qualified=sum(r.get('modeled_gate_met')is True for r in rows);invalid=sum(r.get('modeled_geometry_gate_met')is not True for r in rows)
    body=f'<p class="lede"><strong>Geometry-qualified model criteria: {qualified} of {len(rows)}</strong> current full-contact cases. {invalid} cases have failed or unknown represented geometry gates. Conditional motion in such cases cannot count as a qualified model outcome.</p>'
    body+='<div class="scope-note">Current stage029 couples native CAD mass/CG/inertia, conservative collision boxes and wheel-stroke preflight. Recorded chassis, suspension, wheels and illustrative lens-follow poses come directly from the simulation. No browser physics runs. Even a qualified modeled outcome is not physical installation, camera coverage, terrain capability or a load rating.</div>'
    unladen=sum(r['config'].get('profile')=='unladen'for r in rows)
    body+=f'<p>The matrix includes {unladen} unladen controls. Their payload CAD gates are not applicable; loaded cases require both CAD and wheel-stroke gates before motion can qualify.</p>'
    body+=available_iframe(s,'web/solar/revision-dynamics.html','Current full-contact recorded native-CAD replay')
    body+=recorded_figure(s,'results/solar-routed-dynamics/revision-dynamics.svg','Current full-contact grade and obstacle sensitivity, with modeled geometry gates kept separate from motion.')
    groups=defaultdict(list)
    for r in rows:
        c=r['config'];groups[(c.get('panel','none'),c.get('mast_state',''),c.get('profile',''))].append(r)
    body+='<h2>Panel, camera-height and folded controls</h2>'+table(['Panel','Camera state','Mass profile','Cases','Geometry gate met','Motion diagnostic met','Qualified gate met'],[
        [escape(str(k[0])),escape(human(k[1])),escape(k[2]),str(len(values)),str(sum(r.get('modeled_geometry_gate_met')is True for r in values)),
         str(sum(r.get('motion_criteria_met')is True for r in values)),str(sum(r.get('modeled_gate_met')is True for r in values))]
        for k,values in sorted(groups.items())])
    body+='<h2>Every current motion case</h2>'+table(['Case','Group / CAD pose','Geometry gate','Motion diagnostic','Qualified gate','Progress m','Coast rollback m','Peak ground tilt °','All wheel bounds beyond block','Scope / error'],[
        [f'<code>{escape(r["config"]["name"])}</code>',escape(str(r['config'].get('group','')))+' / '+escape(str(r['config'].get('cad_case_id','unladen'))),
         cell(r.get('modeled_geometry_gate_met')),cell(r.get('motion_criteria_met')),cell(r.get('modeled_gate_met')),
         cell(r.get('distance_m')),cell(r.get('coast_rollback_m')),cell(r.get('peak_ground_relative_tilt_deg')),
         cell(r.get('all_wheel_bounds_beyond_block')),escape(r.get('execution_error')or r.get('motion_criteria_scope',r.get('interpretation_boundary','')))]for r in rows],
        'solar-current-motion-cases',True)
    body+='<p>Numerical warnings, finite state, travel/rollback, static XY drift, overturn and complete wheel-bound obstacle clearance contribute to the runner’s declared decision. Execution errors are retained. The earlier nonphysical isolated control and erroneous historical labels remain below, separately scoped.</p>'
    body+=source_block(s,'solar-routed-dynamics')+revision_notebooks(s,'solar-routed-clearance-028','solar-routed-dynamics-029')
    return body+history('Historical C0 motion and independent adjudication',_baseline_dynamics(s,adjudicated))


def solar_frame(title,body,current,commit):
    nav='<a href="index.html">Engineering overview</a>'+''.join(
        f'<a href="{name}"'+(' aria-current="page"'if name==current else'')+f'>{label}</a>'for name,label in SECTIONS)
    page=frame(title,body,current,commit)
    page=re.sub(r'<nav class="engineering-nav" aria-label="Engineering studies">.*?</nav>',
                '<nav class="engineering-nav" aria-label="Solar engineering studies">'+nav+'</nav>',page,count=1)
    return page.replace('Integrated engineering studies · ESP32 primary · optional switched Pi',
                        'Solar integration studies · ESP32 primary · protected switched Pi')


def build(root,lab,revision='HEAD'):
    """Append solar publication to a matching integrated-builder snapshot."""
    root=Path(root);snapshot=Snapshot(lab,revision)
    adjudicated=snapshot.json(ADJUDICATION)
    if not isinstance(adjudicated,list)or not adjudicated or any(
            not isinstance(r.get('corrected_modeled_gate_met'),bool)for r in adjudicated):
        raise ValueError('Committed adjudication with corrected decisions is required before solar publication')
    assets=root/'engineering/assets';publication_path=assets/'publication-manifest.json'
    if not publication_path.exists():
        raise ValueError('Run integrated builder for the same snapshot before solar builder')
    publication=json.loads(publication_path.read_text())
    if publication.get('source_commit')!=snapshot.commit:
        raise ValueError('Integrated publication snapshot differs from requested solar snapshot')
    names=sorted(name for name in snapshot.paths if selected(name))
    mirror=assets/'lab';copied=[]
    for old in mirror.rglob('*')if mirror.exists()else[]:
        if old.is_file()and mirror_owned(str(old.relative_to(mirror)))and str(old.relative_to(mirror))not in names:
            old.unlink()
    for name in names:
        content=snapshot.read(name);target=mirror/name;target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(content)
        if target.read_bytes()!=content:raise RuntimeError(f'Exact-byte solar copy failed: {name}')
        copied.append({'source_path':name,'public_path':MIRROR+name,
                       'sha256':hashlib.sha256(content).hexdigest(),'bytes':len(content)})
    renderers=[overview,cad,power,energy,dynamics]
    for (filename,title),renderer in zip(SECTIONS,renderers):
        (root/'engineering'/filename).write_text(solar_frame(title,renderer(snapshot,adjudicated),filename,snapshot.commit))
    raw_routes=[MIRROR+name for name in names if name.endswith('.html')]
    routes=['engineering/'+name for name,_ in SECTIONS]+raw_routes
    classification='results/solar-routed-dynamics/summary.json'if completed_summary(snapshot,'solar-routed-dynamics')is not None else ADJUDICATION
    manifest={'source_repository':'https://github.com/pwdel/autonomous-crawler-lab',
              'source_commit':snapshot.commit,'classification_source':classification,
              'historical_classification_source':ADJUDICATION,
              'copied_files':copied,'routes':routes,'raw_html_routes':raw_routes,
              'renderer':{'python':platform.python_version(),
                          'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
              'scope':'Exact committed bytes; historical018/020 labels use021adjudication; current029 uses geometry-qualified runner decisions; no physical installation acceptance'}
    (assets/'solar-publication-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    publication['copied_files']=[r for r in publication.get('copied_files',[])if not mirror_owned(r['source_path'])]+copied
    publication['routes']=sorted(set(publication.get('routes',[]))|set(routes))
    publication['solar']={'source_commit':snapshot.commit,'manifest':'engineering/assets/solar-publication-manifest.json',
                          'classification_source':classification,'historical_classification_source':ADJUDICATION}
    publication_path.write_text(json.dumps(publication,indent=2)+'\n')
    return manifest


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lab',type=Path,default=ROOT.parent/'autonomous-crawler-lab')
    parser.add_argument('--revision',default='HEAD')
    args=parser.parse_args();result=build(ROOT,args.lab,args.revision)
    print(json.dumps({'source_commit':result['source_commit'],'copied_files':len(result['copied_files']),
                      'routes':result['routes']},indent=2))
