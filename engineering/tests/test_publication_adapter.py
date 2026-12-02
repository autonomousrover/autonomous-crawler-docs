"""Interface and snapshot-integrity checks; no numerical model is rerun."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('engineering_adapter',ROOT/'scripts/build_integrated_engineering.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)


class PublicationTests(unittest.TestCase):
    def test_overview_distinguishes_latest_geometry_from_original_failed_design(self):
        class Source:
            def json(self,name,default=None):
                if name=='results/packaging/summary.json':
                    return {'cases':[{'case_id':'custom-two-level-125','hard_envelope_pass':True,'represented_keepouts_pass':False},{'case_id':'compact'},{'case_id':'large'}]}
                if name=='results/packaging-service-v2/summary.json':return {'cases':[{'case_id':'v2'}]}
                if name=='results/packaging-complete-openings/summary.json':
                    return {'cases':[{'case_id':'custom-two-level-service-v3','hard_envelope_pass':True,'represented_keepouts_pass':True}]}
                return default
        text=a.overview(Source())
        self.assertIn('5 retained geometry cases',text)
        self.assertIn('Latest EXP-013',text)
        self.assertIn('Original EXP-010',text)
        self.assertIn('case-custom-two-level-service-v3',text)

    def test_tables_keep_full_rows_and_escape_source_text(self):
        text=a.table(['Part'],[['&lt;literal&gt;'],['second']], 'sample',True)
        self.assertIn('data-search="sample"',text)
        self.assertIn('second',text)
        self.assertIn('2 rows',text)
        self.assertEqual(a.link('javascript:bad','unsafe'),'unsafe')
        self.assertEqual(a.number(True),'yes')
        self.assertEqual(a.number(None),'unknown')

    def test_snapshot_reads_git_objects_and_ignores_dirty_working_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            subprocess.run(['git','init','-q',tmp],check=True)
            (root/'result.json').write_text('{"value":"committed"}')
            subprocess.run(['git','-C',tmp,'add','result.json'],check=True)
            subprocess.run(['git','-C',tmp,'-c','user.name=Test','-c','user.email=test@example.invalid',
                            'commit','-qm','Synthetic publication fixture'],check=True)
            (root/'result.json').write_text('{"value":"dirty"}')
            snapshot=a.Snapshot(root)
            self.assertEqual(snapshot.json('result.json')['value'],'committed')
            self.assertIsNone(snapshot.read('absent.json'))

    def test_pending_stage_does_not_claim_result(self):
        class Empty:
            paths=set()
            def json(self,name,default=None):return default
        self.assertIn('No executed result is claimed',a.packaging(Empty()))
        self.assertIn('No executed result is claimed',a.loaded(Empty()))

    def test_loaded_renderer_retains_failed_and_successful_rows(self):
        class Source:
            paths=set()
            def json(self,name,default=None):
                if name.endswith('summary.json'):
                    return [{'name':'case_ok','outcome':'positive_progress','payload_kg':.4},
                            {'name':'case_failed','outcome':'rollback_or_reverse','signed_progress_m':-.5}]
                return default
            def url(self,name):return 'https://example.invalid/'+name
        text=a.loaded(Source())
        self.assertIn('case_failed',text)
        self.assertIn('-0.5',text)
        self.assertIn('rollback or reverse',text)
        self.assertIn('positive progress',text)
        self.assertIn('not rerun',text)

    def test_native_viewer_uses_tessellation_and_separate_case_directory(self):
        self.assertIn("prefix='assets/lab/'+id+'/'",a.VIEWER_JS)
        self.assertIn("assembly-meshes.json",a.VIEWER_JS)
        self.assertIn('obj.vertices.flat()',a.VIEWER_JS)
        self.assertIn('keepout_boxes_mm',a.VIEWER_JS)
        self.assertNotIn('https://',a.VIEWER_JS)


class RawPreviewPublicationTests(unittest.TestCase):
    def test_recorded_preview_loader_fetches_text_into_srcdoc(self):
        self.assertIn('data-recorded-src',a.TABLE_JS)
        self.assertIn('.srcdoc',a.TABLE_JS)

    def test_build_keeps_exact_raw_html_as_text_without_extra_html_routes(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp);lab=tmp/'lab';docs=tmp/'docs';lab.mkdir();docs.mkdir()
            subprocess.run(['git','init','-q',str(lab)],check=True)
            source=lab/'results/loaded-crawler/preview.html';source.parent.mkdir(parents=True)
            original=b'<!doctype html><title>Exact recorded fixture</title><p>preserved bytes</p>\n'
            source.write_bytes(original)
            subprocess.run(['git','-C',str(lab),'add','.'],check=True)
            subprocess.run(['git','-C',str(lab),'-c','user.name=Test','-c','user.email=test@example.invalid',
                            'commit','-qm','Synthetic recorded viewer'],check=True)
            payloads={name:(ROOT/'engineering/assets/vendor'/name).read_bytes() for name in a.VENDOR_FILES}
            a.write_verified_vendor(docs/'engineering/assets/vendor',payloads)
            manifest=a.build(docs,lab)
            routes={str(p.relative_to(docs)) for p in (docs/'engineering').rglob('*.html')}
            self.assertEqual(routes,{'engineering/'+name for name,_ in a.SECTIONS})
            target=docs/'engineering/assets/lab/results/loaded-crawler/preview.html.txt'
            self.assertEqual(target.read_bytes(),original)
            record=next(r for r in manifest['copied_files'] if r['source_path'].endswith('preview.html'))
            self.assertTrue(record['public_path'].endswith('preview.html.txt'))


class VendorIntegrityTests(unittest.TestCase):
    def test_published_core_is_nonempty_and_exports_match_its_module(self):
        core=ROOT/'engineering/assets/vendor/three.core.js'
        self.assertGreater(core.stat().st_size,1_000_000,'browser import fails with empty core payload')
        script="""const m=await import(process.argv[1]);
        for(const key of ['ACESFilmicToneMapping','BufferGeometry','WebGLRenderer','MeshStandardMaterial']){
          if(!(key in m))throw Error('Missing export: '+key);
        }
        if(m.REVISION!=='187')throw Error('Wrong Three.js revision');"""
        subprocess.run(['node','--input-type=module','-e',script,
                        (ROOT/'engineering/assets/vendor/three.module.js').as_uri()],check=True,capture_output=True)

    def test_strict_payload_validation_rejects_empty_and_mismatched_core(self):
        validator=getattr(a,'validate_vendor_payloads',None)
        self.assertIsNotNone(validator,'verified vendor payload validator is missing')
        vendor=ROOT/'engineering/assets/vendor'
        payloads={name:(vendor/name).read_bytes() for name in a.VENDOR_FILES}
        validator(payloads)
        for bad in [b'',b'export const REVISION="186";']:
            corrupted=dict(payloads);corrupted['three.core.js']=bad
            with self.assertRaises(ValueError):validator(corrupted)

    def test_verified_vendor_write_reads_back_exact_payload_bytes(self):
        writer=getattr(a,'write_verified_vendor',None)
        self.assertIsNotNone(writer,'verified byte writer is missing')
        vendor=ROOT/'engineering/assets/vendor'
        payloads={name:(vendor/name).read_bytes() for name in a.VENDOR_FILES}
        with tempfile.TemporaryDirectory() as tmp:
            records=writer(Path(tmp),payloads)
            self.assertEqual(len(records),4)
            for record in records:
                self.assertEqual((Path(tmp)/record['name']).read_bytes(),payloads[record['name']])


if __name__=='__main__':unittest.main()
