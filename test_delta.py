import unittest
from unittest.mock import patch
from incremental import Journal
from git_delta import changed_paths, ingest_remote
from local_delta import ingest_local, ReconciliationRequired

class DeltaTests(unittest.TestCase):
    @patch("git_delta.git")
    def test_git_paths(self, git):
        a,b="a"*40,"b"*40
        git.side_effect=[a.encode()+b"\n",b.encode()+b"\n",b"old name\0new name\0"]
        self.assertEqual(changed_paths(".",a,b),["new name","old name"])
        self.assertIn("--no-renames",git.call_args.args)
    @patch("git_delta.changed_paths",return_value=["a"])
    def test_remote(self, delta):
        j=Journal(":memory:")
        j.ingest("r","remote",None,"old",[])
        self.assertEqual(ingest_remote(j,"r",".","old","new"),1)
        self.assertEqual(j.pending("r"),[("a",1)])
        j.close()
    def test_local_gap(self):
        j=Journal(":memory:")
        j.ingest("r","local",None,"1",[])
        with self.assertRaises(ReconciliationRequired):
            ingest_local(j,"r","1","2",["a"],continuous=False)
        self.assertEqual(j.pending("r"),[])
        ingest_local(j,"r","1","2",["a"],continuous=True)
        self.assertEqual(j.pending("r"),[("a",1)])
        j.close()

if __name__ == "__main__":
    unittest.main()
