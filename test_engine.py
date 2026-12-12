import tempfile
import unittest
from pathlib import Path
from engine import allowed,plan,State,acquire_process_lock,release_process_lock

class EngineTests(unittest.TestCase):
    def test_direction_and_conflicts(self):
        a={"a":("a",1),"b":("b",1)}
        b={"a":("a",2),"c":("c",2)}
        self.assertEqual(plan(a,b,{},"both"),{"a":"SKIP","b":"UPLOAD","c":"DOWNLOAD"})
        self.assertEqual(plan(a,b,{},"pull")["b"],"KEEP")
        self.assertEqual(plan({"x":("new",1)},{"x":("old",1)},{},"both")["x"],"CONFLICT")
        self.assertEqual(plan({"x":("new",1)},{"x":("old",1)},{"x":("old","old")},"both")["x"],"UPLOAD")
        self.assertEqual(plan({"x":("new",1)},{"x":("other",1)},{"x":("old","old")},"both")["x"],"CONFLICT")
    def test_protected(self):
        self.assertFalse(allowed(".git/config"))
        self.assertFalse(allowed("folder/.env"))
        self.assertFalse(allowed("data/a.sqlite"))
        with self.assertRaises(ValueError):allowed("../outside")
    def test_process_lock(self):
        with tempfile.TemporaryDirectory() as d:
            first=acquire_process_lock(d,Path(d)/"state.sqlite")
            try:
                with self.assertRaises(RuntimeError):
                    acquire_process_lock(d,Path(d)/"state.sqlite")
            finally:release_process_lock(first)
            second=acquire_process_lock(d,Path(d)/"state.sqlite")
            release_process_lock(second)
    def test_baseline(self):
        with tempfile.TemporaryDirectory() as d:
            s=State(Path(d)/"state.sqlite")
            s.save("repo","both",{"a":("1","2")},[("a","KEEP")])
            self.assertEqual(s.baselines("repo"),{"a":("1","2")})
            s.close()

if __name__=="__main__":
    unittest.main()
