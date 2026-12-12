"""Remote commit inventory must be reused only for the same Git commit."""
import subprocess
import tempfile
import unittest
from pathlib import Path
from engine import allowed,git,local_files
from remote_index import snapshot

class RemoteIndexTests(unittest.TestCase):
    def test_commit_change_and_reuse(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"repo"
            root.mkdir()
            git("init","-b","main",cwd=root)
            file=root/"one.txt"
            file.write_text("first")
            git("add","one.txt",cwd=root)
            git("-c","user.name=Test","-c","user.email=test@localhost",
                "commit","-m","first",cwd=root)
            db=Path(d)/"remote.sqlite"
            first=snapshot(root,db,"scope",allowed,local_files,git)
            self.assertEqual(first["one.txt"][0],local_files(root)["one.txt"][0])
            self.assertEqual(snapshot(root,db,"scope",allowed,local_files,git),first)
            file.write_text("second")
            git("add","one.txt",cwd=root)
            git("-c","user.name=Test","-c","user.email=test@localhost",
                "commit","-m","second",cwd=root)
            second=snapshot(root,db,"scope",allowed,local_files,git)
            self.assertNotEqual(first["one.txt"][0],second["one.txt"][0])

if __name__=="__main__":
    unittest.main()
