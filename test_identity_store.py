import unittest
from identity_store import IdentityStore

class IdentityTests(unittest.TestCase):
    def test_scope_and_links(self):
        s=IdentityStore(":memory:")
        s.replace_baseline("r","v","j",1,[(2,"a",False),(2,"b",False)])
        self.assertEqual(s.lookup("r","v","j",2),[("a",0),("b",0)])
        with self.assertRaises(ValueError):
            s.lookup("r","v","other",2)
        with self.assertRaises(ValueError):
            s.replace_baseline("r","v","j",1,[(3,"../bad",False)])
        self.assertEqual(s.lookup("r","v","j",2),[("a",0),("b",0)])
        s.close()

if __name__=="__main__":
    unittest.main()
