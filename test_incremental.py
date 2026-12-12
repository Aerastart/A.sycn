import unittest
import sqlite3
from incremental import Version, decide, Journal

class Tests(unittest.TestCase):
    def test_newer(self):
        a,b=Version("a",2),Version("b",1)
        self.assertEqual(decide(a,b,mode="pull"),"KEEP")
        self.assertEqual(decide(a,b,mode="push"),"UPLOAD")
        self.assertEqual(decide(b,a,mode="both"),"DOWNLOAD")
        self.assertEqual(decide(b,a,mode="push"),"KEEP")
    def test_conflicts(self):
        self.assertEqual(decide(Version("a",2),Version("b",2)),"CONFLICT")
        self.assertEqual(decide(Version("a",2),Version("b",1),"c"),"CONFLICT")
    def test_unique(self):
        a=Version("a",1)
        self.assertEqual(decide(a,None,mode="pull"),"KEEP")
        self.assertEqual(decide(a,None),"UPLOAD")
        self.assertEqual(decide(None,a),"DOWNLOAD")
        self.assertEqual(decide(None,a,mode="push"),"KEEP")
    def test_queue(self):
        j=Journal(":memory:")
        j.ingest("r","local",None,"1",["a"])
        j.ingest("r","remote",None,"x",["a","b"])
        self.assertEqual(j.pending("r"),[("a",2),("b",1)])
        with self.assertRaises(ValueError):
            j.ingest("r","local","wrong","2",["c"])
        with self.assertRaises(ValueError):
            j.ingest("r","local","1","2",["../bad"])
        j.ingest("r","local","1","2",[])
        self.assertEqual(j.pending("r"),[("a",2),("b",1)])
        j.close()

if __name__ == "__main__":
    unittest.main()
