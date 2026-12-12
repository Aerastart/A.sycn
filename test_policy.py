import unittest
from policy import Policy,decide

class PolicyTests(unittest.TestCase):
    def test_overwrite_local(self):
        local={"x":("local",1)}
        remote={"x":("remote",1)}
        self.assertEqual(decide(local,remote,{},"both",Policy("local_wins"))["x"],"UPLOAD")
        self.assertEqual(decide(local,remote,{},"both",Policy("remote_wins"))["x"],"DOWNLOAD")
        self.assertEqual(decide(local,remote,{},"both",Policy("safe"))["x"],"CONFLICT")

    def test_unique_file_options(self):
        local={"a":("local",1)}
        remote={"b":("remote",1)}
        self.assertEqual(decide(local,remote,{},"both",Policy("safe","keep","keep")),
                         {"a":"KEEP","b":"KEEP"})
        self.assertEqual(decide(local,remote,{},"both",Policy("safe","upload","download")),
                         {"a":"UPLOAD","b":"DOWNLOAD"})

    def test_direction_limits(self):
        local={"x":("local",1)}
        remote={"x":("remote",1)}
        self.assertEqual(decide(local,remote,{},"pull",Policy("local_wins"))["x"],"KEEP")
        self.assertEqual(decide(local,remote,{},"push",Policy("remote_wins"))["x"],"KEEP")

if __name__=="__main__":
    unittest.main()
