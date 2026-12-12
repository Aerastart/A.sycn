import unittest
from pathlib import Path
from watcher import ChangeBuffer

class BufferTests(unittest.TestCase):
    def test_startup_and_race(self):
        b=ChangeBuffer(Path.cwd())
        epoch,invalid,paths=b.snapshot()
        self.assertTrue(invalid)
        self.assertTrue(b.acknowledge(epoch,reconciled=True))
        b.record(b.root/"a")
        epoch,invalid,paths=b.snapshot()
        self.assertEqual(paths,["a"])
        b.record(b.root/"b")
        self.assertFalse(b.acknowledge(epoch))
        self.assertEqual(b.snapshot()[2],["a","b"])
    def test_overflow(self):
        b=ChangeBuffer(Path.cwd(),limit=1)
        b.acknowledge(0,reconciled=True)
        b.record(b.root/"a")
        b.record(b.root/"b")
        self.assertTrue(b.snapshot()[1])
    def test_directory(self):
        b=ChangeBuffer(Path.cwd())
        b.acknowledge(0,reconciled=True)
        b.record(b.root/"folder",directory=True)
        self.assertTrue(b.snapshot()[1])

if __name__ == "__main__":
    unittest.main()
