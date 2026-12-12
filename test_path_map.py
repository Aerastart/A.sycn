import unittest
from path_map import PathMap, collect_paths
from usn import Record, JournalGap

class MappingTests(unittest.TestCase):
    def setUp(self):
        self.mapping=PathMap(1,{2:"docs"},{3:"old.txt"})
    def test_move(self):
        self.assertEqual(collect_paths(self.mapping,[Record(3,2,10,0,"new.txt")]),["docs/new.txt","old.txt"])
    def test_unknown(self):
        with self.assertRaises(JournalGap):
            self.mapping.resolve(Record(4,99,10,0,"a"))
    def test_directory(self):
        with self.assertRaises(JournalGap):
            self.mapping.resolve(Record(2,1,10,0,"docs"))
    def test_root_file(self):
        self.assertEqual(self.mapping.resolve(Record(4,1,10,0,"a")),["a"])

if __name__=="__main__":
    unittest.main()
