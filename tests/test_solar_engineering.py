"""Synthetic Git snapshots prove exact-byte publication and scoped claims."""
import hashlib
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import build_solar_engineering as solar


class SolarPublicationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)/'docs';self.lab=Path(self.temp.name)/'lab'
        self.root.mkdir();self.lab.mkdir()
        self.put('configs/solar/inventory.json',{'components':[
            {'id':'one','scope':'payload','group':'battery','part':'Battery <prototype>',
             'quantity':1,'mass_nominal_g':60,'mass_low_g':40,'mass_high_g':80,
             'mass_basis':'allocated','product_url':'https://example.org/battery'},
            {'id':'two','scope':'excluded','group':'pv-panel','part':'Alternative',
             'quantity':2,'mass_nominal_g':188,'mass_low_g':169.2,'mass_high_g':206.8},
            {'id':'three','scope':'base','group':'glider','quantity':1,'mass_nominal_g':600,
             'mass_low_g':350,'mass_high_g':840}]})
        self.put('results/solar-packaging/summary.json',{'cases':[]})
        self.put('results/solar-power/results.json',{'reserve':[],'charging':[],'limitations':[]})
        self.put('results/solar-energy/summary.json',{'cases':[]})
        self.put('results/solar-adjudication/adjudicated-summary.json',[
            {'study':'solar-dynamics','name':'wrong-historical-label','config':{'panel':'P126','profile':'nominal'},
             'original_modeled_gate_met':True,'corrected_modeled_gate_met':False,'overturned':False,
             'scope':'Full geometry includes mount/tire interference; motion not attributable to massalone'}])
        self.raw=b'<!doctype html>\r\n<script src="../../web/solar/cad.js"></script>\r\n'
        self.put('results/solar-power/viewer.html',self.raw)
        self.put('web/solar/cad.js',b'export const exactBytes="unchanged";\n')
        self.put('notes/solar-packaging.md',b'# Frozen note\n')
        subprocess.run(['git','init','-q',str(self.lab)],check=True)
        self.commit()

    def put(self,name,value):
        path=self.lab/name;path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(value if isinstance(value,bytes)else json.dumps(value).encode())

    def commit(self):
        subprocess.run(['git','-C',str(self.lab),'add','.'],check=True)
        subprocess.run(['git','-C',str(self.lab),'-c','user.name=Fixture','-c',
                        'user.email=fixture@example.invalid','commit','-qm','Frozen fixture'],check=True)
        self.sha=subprocess.check_output(['git','-C',str(self.lab),'rev-parse','HEAD'],text=True).strip()
        target=self.root/'engineering/assets/publication-manifest.json'
        target.parent.mkdir(parents=True,exist_ok=True)
        self.retained={'source_path':'configs/old/input.json','public_path':'engineering/assets/lab/configs/old/input.json','sha256':'a'*64,'bytes':2}
        target.write_text(json.dumps({'source_commit':self.sha,'copied_files':[self.retained],'routes':['engineering/index.html']}))

    def test_exact_git_bytes_and_paths_survive_dirty_worktree_and_repeat_build(self):
        self.put('results/solar-power/viewer.html',b'UNCOMMITTED REPLACEMENT')
        manifest=solar.build(self.root,self.lab,self.sha)
        target=self.root/'engineering/assets/lab/results/solar-power/viewer.html'
        self.assertEqual(target.read_bytes(),self.raw)
        row=next(r for r in manifest['copied_files']if r['source_path']=='results/solar-power/viewer.html')
        self.assertEqual(row['sha256'],hashlib.sha256(self.raw).hexdigest())
        self.assertFalse(target.with_suffix('.html.txt').exists())
        solar.build(self.root,self.lab,self.sha)
        combined=json.loads((self.root/'engineering/assets/publication-manifest.json').read_text())
        paths=[r['public_path']for r in combined['copied_files']]
        self.assertEqual(len(paths),len(set(paths)))
        self.assertIn(self.retained,combined['copied_files'])
        self.assertEqual((self.root/'engineering/assets/lab/web/solar/cad.js').read_bytes(),b'export const exactBytes="unchanged";\n')

    def test_public_classification_uses_only_adjudicated_gate_and_scopes_failures(self):
        solar.build(self.root,self.lab,self.sha)
        dynamics=(self.root/'engineering/solar-dynamics.html').read_text()
        self.assertIn('Adjudicated modeled criterion',dynamics)
        self.assertIn('mount/tire interference',dynamics)
        self.assertIn('not a mass-only result',dynamics)
        self.assertIn('payload contacts disabled',dynamics)
        self.assertIn('0 of 1',dynamics)
        self.assertIn('Historical label',dynamics)
        self.assertIn('study=isolated',dynamics)
        overview=(self.root/'engineering/solar.html').read_text()
        for ident in ['one','two','three']:self.assertIn('<code>'+ident+'</code>',overview)
        self.assertIn('Battery &lt;prototype&gt;',overview)

    def test_missing_adjudication_fails_before_publication(self):
        (self.lab/'results/solar-adjudication/adjudicated-summary.json').unlink();self.commit()
        with self.assertRaisesRegex(ValueError,'adjudicat'):
            solar.build(self.root,self.lab,self.sha)
        self.assertFalse((self.root/'engineering/solar.html').exists())

    def test_integrated_builder_snapshot_must_match(self):
        path=self.root/'engineering/assets/publication-manifest.json'
        data=json.loads(path.read_text());data['source_commit']='0'*40;path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,'snapshot|snapshot'):
            solar.build(self.root,self.lab,self.sha)

    def test_actual_energy_schema_manifest_figure_and_capture_bytes(self):
        self.put('results/solar-energy/manifest.json',{'tools':{'numpy':'2.4.6'},'registered_commit':'f'*40})
        self.put('results/solar-energy/summary.json',{'experiment_id':'solar-energy-016','case_count':2,
            'cases':[{'case':{'id':'actual-schedule','panel':'P126','sun_scale':.4,'controller':'sleep','motion_duty':.02,'pi':'off'},
                      'requested_load_wh':5,'served_load_wh':5,'unserved_wh':0,'final_battery_wh':3,
                      'energy_available_for_full_schedule':True},
                     {'case':{'id':'shortfall','panel':'P105'},'energy_available_for_full_schedule':False}],
            'successful_schedules':1,'interpretation':'one-day schedule only'})
        self.put('results/solar-energy/energy-comparison.png',b'PNG-FIXTURE')
        self.put('results/visual-captures-solar-20261202/daily-energy.jpg',b'JPEG-EXACT\x00\xff')
        self.commit();solar.build(self.root,self.lab,self.sha)
        page=(self.root/'engineering/solar-energy.html').read_text()
        self.assertIn('1 of 2',page)
        self.assertIn('actual-schedule',page)
        self.assertIn('results/solar-energy/manifest.json',page)
        self.assertNotIn('results/solar-energy/run-manifest.json',page)
        self.assertIn('energy-comparison.png',page)
        self.assertIn('../history/stages/solar-energy-016.html',page)
        self.assertEqual((self.root/'engineering/assets/lab/results/visual-captures-solar-20261202/daily-energy.jpg').read_bytes(),b'JPEG-EXACT\x00\xff')

    def test_repair_revision_energy_and_geometry_qualified_motion_become_current(self):
        revision_rows=[{'id':f'rev-{i}','part':f'Revised component {i}','scope':'payload','group':'carrier',
                        'quantity':1,'mass_nominal_g':1,'mass_low_g':.5,'mass_high_g':1.5}for i in range(151)]
        self.put('configs/solar/revision-inventory.json',{'components':revision_rows})
        case={'case_id':'revision-P126-camera100-upright','hard_envelope_pass':True,'represented_keepouts_pass':True,
              'printed_mass_removed_g':2,'mass_properties':{'nominal_mass_g':800,'conservative_mass_g':950,
                                                           'nominal_com_mm':[95,65,70]}}
        for folder,hard in [('solar-service-revision',False),('solar-routed-clearance',True)]:
            current=json.loads(json.dumps(case));current['hard_envelope_pass']=hard
            self.put(f'results/{folder}/summary.json',{'cases':[current]})
            self.put(f'results/{folder}/run-manifest.json',{'tools':{'build123d':'0.13.0'}})
        self.put('web/solar/revision-cad.html',b'<h1>Revision viewer</h1>')
        self.put('web/solar/revision-dynamics.html',b'<h1>Recorded revision poses</h1>')
        self.put('results/solar-revised-energy/summary.json',{'cases':[
            {'case':{'id':'revised-energy','panel':'P126','antenna_increment_w':.066},
             'energy_available_for_full_schedule':True,'initial_battery_wh':4,'final_battery_wh':3}]})
        self.put('results/solar-revised-energy/manifest.json',{'tools':{'numpy':'2.4.6'}})
        self.put('results/solar-revised-energy/index.html',b'<h1>Revised load</h1>')
        self.put('results/solar-revised-energy/energy-comparison.png',b'ENERGY')
        motion={'config':{'name':'qualified','panel':'P126','mast_state':'100-upright','profile':'nominal','group':'grade'},
                'modeled_geometry_gate_met':True,'motion_criteria_met':True,'modeled_gate_met':True,
                'distance_m':.7,'wheel_clearance_valid':True,'physical_installation_status':'unvalidated_real_vehicle'}
        invalid=json.loads(json.dumps(motion));invalid.update(modeled_geometry_gate_met=False,modeled_gate_met=False,
            motion_criteria_scope='conditional diagnostic only');invalid['config']['name']='geometry-invalid'
        self.put('results/solar-routed-dynamics/summary.json',[motion,invalid])
        self.put('results/solar-routed-dynamics/run-manifest.json',{'runtime':{'mujoco':'synthetic-pin'},'case_count':2})
        self.put('results/visual-captures-solar-revision-20261202/folded-camera.jpg',b'NEW-JPEG\x00\xff')
        self.commit();manifest=solar.build(self.root,self.lab,self.sha)
        overview=(self.root/'engineering/solar.html').read_text();cad=(self.root/'engineering/solar-cad.html').read_text()
        dynamics=(self.root/'engineering/solar-dynamics.html').read_text();energy=(self.root/'engineering/solar-energy.html').read_text()
        self.assertIn('151 component rows',overview)
        self.assertIn('<code>rev-150</code>',overview)
        self.assertIn('revision=028',cad);self.assertIn('revision=023',cad)
        self.assertIn('Historical C0',overview)
        self.assertIn('Geometry-qualified model criteria',dynamics)
        self.assertIn('1 of 2',dynamics)
        self.assertIn('conditional diagnostic',dynamics)
        self.assertIn('synthetic-pin',dynamics)
        self.assertIn('revision-dynamics.html',dynamics)
        self.assertIn('solar-revised-energy/index.html',energy)
        self.assertIn('0.066',energy)
        self.assertIn('Historical stage016',energy)
        self.assertEqual(manifest['classification_source'],'results/solar-routed-dynamics/summary.json')
        self.assertEqual((self.root/'engineering/assets/lab/results/visual-captures-solar-revision-20261202/folded-camera.jpg').read_bytes(),b'NEW-JPEG\x00\xff')

    def test_incomplete_revision_output_cannot_replace_completed_history(self):
        self.put('results/solar-routed-clearance/summary.json',{'cases':[]})
        self.commit();solar.build(self.root,self.lab,self.sha)
        page=(self.root/'engineering/solar-cad.html').read_text()
        self.assertNotIn('revision=028',page)
        self.assertIn('web/solar/cad.html',page)

    def test_only_new_revision_transport_originals_are_omitted(self):
        raw=b'glTF-new-native-transport\x00\xff'
        packed=gzip.compress(raw,mtime=0)
        case={'case_id':'revision-P126-camera100-upright','hard_envelope_pass':True,
              'represented_keepouts_pass':True,'mass_properties':{'nominal_mass_g':800,
              'conservative_mass_g':950,'nominal_com_mm':[95,65,70]}}
        for folder in ['solar-service-revision','solar-routed-clearance']:
            prefix=f'results/{folder}/{case["case_id"]}/'
            self.put(prefix+'assembly.glb',raw);self.put(prefix+'assembly.glb.gz',packed)
            self.put(prefix+'assembly-meshes.json',{'units':'mm','objects':[]})
            self.put(prefix+'assembly-meshes.json.gz',gzip.compress(b'{"units":"mm","objects":[]}',mtime=0))
            for name in ['assembly.step','camera-frame-left.step']:
                self.put(prefix+name,raw);self.put(prefix+name+'.gz',packed)
            for name in ['base.stl','component-ledger.csv','report.json','detail.glb','assembly-meshes.detail.json']:
                self.put(prefix+name,b'UNCHANGED-NATIVE-ARTIFACT')
            self.put(f'results/{folder}/summary.json',{'cases':[case]})
            self.put(f'results/{folder}/run-manifest.json',{'tools':{'build123d':'0.13.0'}})
        old='results/solar-packaging/old-case/'
        self.put(old+'assembly.glb',raw);self.put(old+'assembly-meshes.json',{'objects':[]})
        self.put(old+'assembly.step',raw)
        self.put('results/solar-web-transport/manifest.json',{'encoding':'lossless gzip'})
        self.commit()
        publication=self.root/'engineering/assets/publication-manifest.json'
        previous=json.loads(publication.read_text())
        for folder in ['solar-service-revision','solar-routed-clearance']:
            for filename in ['assembly.glb','assembly.step','camera-frame-left.step']:
                source=f'results/{folder}/{case["case_id"]}/'+filename
                target=self.root/'engineering/assets/lab'/source;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
                previous['copied_files'].append({'source_path':source,'public_path':'engineering/assets/lab/'+source,
                                                'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)})
        publication.write_text(json.dumps(previous))
        manifest=solar.build(self.root,self.lab,self.sha)
        copied={row['source_path']for row in manifest['copied_files']}
        for folder in ['solar-service-revision','solar-routed-clearance']:
            prefix=f'results/{folder}/{case["case_id"]}/'
            self.assertNotIn(prefix+'assembly.glb',copied)
            self.assertNotIn(prefix+'assembly-meshes.json',copied)
            self.assertFalse((self.root/'engineering/assets/lab'/prefix/'assembly.glb').exists())
            for name in ['assembly.step','camera-frame-left.step']:
                self.assertNotIn(prefix+name,copied)
                self.assertFalse((self.root/'engineering/assets/lab'/prefix/name).exists())
            for name in ['assembly.glb.gz','assembly-meshes.json.gz','assembly.step.gz','camera-frame-left.step.gz','base.stl','component-ledger.csv','report.json','detail.glb','assembly-meshes.detail.json']:
                self.assertIn(prefix+name,copied)
            self.assertEqual((self.root/'engineering/assets/lab'/prefix/'assembly.glb.gz').read_bytes(),packed)
        self.assertIn(old+'assembly.glb',copied);self.assertIn(old+'assembly-meshes.json',copied)
        self.assertIn(old+'assembly.step',copied)
        self.assertIn('results/solar-web-transport/manifest.json',copied)
        page=(self.root/'engineering/solar-cad.html').read_text()
        self.assertIn('assembly.glb.gz',page)
        self.assertIn('GLB (gzip)',page)
        self.assertIn('STEP (gzip)',page)
        self.assertNotIn('solar-routed-clearance/'+case['case_id']+'/assembly.step"',page)
        self.assertNotIn('solar-routed-clearance/'+case['case_id']+'/assembly.glb"',page)


if __name__=='__main__':unittest.main()
