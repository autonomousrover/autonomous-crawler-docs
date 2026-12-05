"""Run real-snapshot tests with INTERCONNECT_LAB pointing to a clean lab checkout."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from build_interconnect import build, validate, record_site_derivatives, PREFIX, ROUTES


class PublicPaths(unittest.TestCase):
    def test_reject_escaping_and_noncanonical_paths(self):
        for path in ('../x','/x','a/../b','./foo','a\\b','x//z','x?y','x%2fy'):
            with self.assertRaises(ValueError):
                validate(path)


@unittest.skipUnless(os.environ.get('INTERCONNECT_LAB'),'Set INTERCONNECT_LAB for real snapshot test')
class PublicSnapshot(unittest.TestCase):
    def test_byte_fidelity_and_repeatability(self):
        with TemporaryDirectory() as temp:
            root=Path(temp)
            first=build(root,os.environ['INTERCONNECT_LAB'])
            self.assertEqual(first,build(root,os.environ['INTERCONNECT_LAB'],first['source_commit']))
            self.assertEqual(first['routes'],ROUTES)
            viewer=root/PREFIX
            assets=json.loads((viewer/'display.json').read_bytes())['assets']
            sheets=0
            for key,row in assets.items():
                if row['url'].startswith('https:'):
                    self.assertIn('/'+row['commit']+'/',row['url'])
                    continue
                path=viewer/row['url']
                raw=path.read_bytes()
                if '/svg/' in key:
                    sheets+=1
                    raw=gzip.decompress(raw)
                if key=='fixture/review.html':
                    self.assertIn(b'raw.githubusercontent.com',raw)
                else:
                    self.assertEqual(hashlib.sha256(raw).hexdigest(),row['sha256'],key)
            self.assertEqual(sheets,40)
            for name in ROUTES:
                file=root/name
                file.write_bytes(file.read_bytes().replace(b'</main>',
                    b'\n<!-- research-stage-facts:start -->Site facts<!-- research-stage-facts:end -->\n</main>'))
            record_site_derivatives(root)
            record_site_derivatives(root,check=True)
            page=root/ROUTES[0]
            saved=page.read_bytes()
            page.write_bytes(saved.replace(b'Wiring the solar rover',b'Unreviewed study'))
            with self.assertRaisesRegex(ValueError,'content'):
                record_site_derivatives(root)
            page.write_bytes(saved)
            (viewer/'system-schematics.zip').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'dependency'):
                record_site_derivatives(root)
