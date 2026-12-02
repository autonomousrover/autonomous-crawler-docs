import hashlib,tempfile,unittest
from pathlib import Path
from scripts.check_research import verify_publication_mirrors
class MirrorTests(unittest.TestCase):
 def test_exact_git_and_public_bytes_are_both_required(self):
  with tempfile.TemporaryDirectory()as t:
   root=Path(t);(root/'view.html').write_bytes(b'raw\r\n');m=dict(source_repository='https://example.org/repo',source_commit='a'*40,copied_files=[dict(source_path='source.html',public_path='view.html',sha256=hashlib.sha256(b'raw\r\n').hexdigest(),bytes=5)])
   self.assertEqual(verify_publication_mirrors(root,m,lambda *args:b'raw\r\n'),1)
   (root/'view.html').write_bytes(b'raw\n')
   with self.assertRaises(ValueError):verify_publication_mirrors(root,m,lambda *args:b'raw\r\n')
