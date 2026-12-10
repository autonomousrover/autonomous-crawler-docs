import copy
import importlib.util
from pathlib import Path
import unittest

HERE=Path(__file__).parent

class CatalogMigrationTest(unittest.TestCase):
    def module(self):
        path=HERE/'export.py'
        self.assertTrue(path.is_file(),'Catalog migration exporter is missing')
        spec=importlib.util.spec_from_file_location('catalog_export',path)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        return module

    def project(self):
        return {'id':'crawler','catalog_source':'docs','sources':{
            'docs':{'repository':'https://github.com/pwdel/autonomous-crawler-docs','ref':'origin/main','role':'documentation'},
            'lab':{'repository':'https://github.com/pwdel/autonomous-crawler-lab','ref':'published','role':'lab'},
            'workflow':{'repository':'https://github.com/pwdel/vehicle-research-plugins','ref':'origin/main','role':'workflow'}},
            'include':[{'source':'lab','path':'results/actual/summary.json','kind':'results'}],
            'max_inline_bytes':2097152}

    def test_preserves_legacy_evidence_and_import_pin_with_new_transport(self):
        module=self.module();original=self.project();before=copy.deepcopy(original)
        imported={'repository':original['sources']['lab']['repository'],'commit':'a'*40}
        value=module.migration_project(original,imported)
        self.assertEqual(original,before)
        self.assertEqual(value['sources']['docs']['repository'],before['sources']['docs']['repository'])
        self.assertEqual(value['sources']['lab']['repository'],imported['repository'])
        self.assertEqual(value['sources']['lab']['ref'],'published')
        self.assertEqual(value['sources']['workflow']['repository'],'https://github.com/autonomousrover/vehicle-research-plugins')
        self.assertEqual(value['include'],before['include'])
        self.assertEqual(value['transport_repositories']['lab'],'https://github.com/autonomousrover/autonomous-crawler-lab')

    def test_refuses_an_unexpected_lab_identity(self):
        module=self.module()
        with self.assertRaisesRegex(ValueError,'Lab import identity'):
            module.migration_project(self.project(),{'repository':'https://example.invalid/lab','commit':'a'*40})

    def test_refuses_non_full_commit(self):
        module=self.module()
        with self.assertRaisesRegex(ValueError,'full Git commit'):
            module.require_sha('main')

if __name__=='__main__':unittest.main()
