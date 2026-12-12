"""Verify every GUI preset maps to the intended engine policy without opening a window."""
import unittest
from app import App
from policy import Policy,decide

class Variable:
    def __init__(self):self.value=None
    def set(self,value):self.value=value
    def get(self):return self.value

class GuiPresetTests(unittest.TestCase):
    def test_six_presets(self):
        gui=App.__new__(App)
        gui.mode=Variable()
        gui.policy=Variable()
        gui.local_only=Variable()
        gui.remote_only=Variable()
        gui.status=Variable()
        expected={
            "cloud":("pull","remote_wins","keep","download"),
            "local":("push","local_wins","upload","keep"),
            "pull_unique":("pull","local_wins","keep","download"),
            "push_unique":("push","remote_wins","upload","keep"),
            "safe_both":("both","safe","upload","download"),
            "keep_both":("both","safe","keep","keep"),
        }
        for name,values in expected.items():
            with self.subTest(preset=name):
                gui.preset(name)
                actual=(gui.mode.get(),gui.policy.get(),
                        gui.local_only.get(),gui.remote_only.get())
                self.assertEqual(actual,values)

    def test_only_unique_presets_do_not_replace_shared_files(self):
        local={"same":("local",1),"local-only":("local",1)}
        remote={"same":("cloud",1),"cloud-only":("cloud",1)}
        pull=decide(local,remote,{},"pull",Policy("local_wins","keep","download"))
        push=decide(local,remote,{},"push",Policy("remote_wins","upload","keep"))
        self.assertEqual(pull["same"],"KEEP")
        self.assertEqual(pull["cloud-only"],"DOWNLOAD")
        self.assertEqual(push["same"],"KEEP")
        self.assertEqual(push["local-only"],"UPLOAD")

if __name__=="__main__":
    unittest.main()
