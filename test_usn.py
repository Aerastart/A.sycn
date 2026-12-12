import struct
import unittest
from usn import Cursor, JournalGap, parse_page, validate

class UsnTests(unittest.TestCase):
    def test_cursor(self):
        validate(Cursor(7,20),7,10,30,12)
        for cursor in (Cursor(8,20),Cursor(7,11),Cursor(7,31)):
            with self.assertRaises(JournalGap):
                validate(cursor,7,10,30,12)
    def test_page(self):
        name="测试.txt".encode("utf-16-le")
        length=(60+len(name)+7)//8*8
        record=bytearray(length)
        struct.pack_into("<IHHQQq",record,0,length,2,0,11,12,20)
        struct.pack_into("<I",record,40,0x100)
        struct.pack_into("<HH",record,56,len(name),60)
        record[60:60+len(name)]=name
        next_usn,rows=parse_page(struct.pack("<q",30)+record)
        self.assertEqual(next_usn,30)
        self.assertEqual((rows[0].file_id,rows[0].parent_id,rows[0].name),(11,12,"测试.txt"))
        with self.assertRaises(JournalGap):
            parse_page(struct.pack("<q",30)+record[:-1])
    def test_empty(self):
        self.assertEqual(parse_page(struct.pack("<q",20)),(20,[]))

if __name__=="__main__":
    unittest.main()
