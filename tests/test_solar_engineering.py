"""Synthetic Git snapshots prove exact-byte publication and scoped claims."""
import hashlib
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


if __name__=='__main__':unittest.main()
