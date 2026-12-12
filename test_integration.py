"""Isolated bare Git remote integration tests; no network or production writes."""
import subprocess
import tempfile
import unittest
from pathlib import Path
from engine import Config,run

def git(*args,cwd=None):
    return subprocess.run(["git",*args],cwd=cwd,check=True,capture_output=True)

class IntegrationTests(unittest.TestCase):
    def test_explicit_cloud_and_local_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            d=Path(temp)
            remote=d/"remote.git"
            seed=d/"seed"
            local=d/"local"
            db=d/"state.sqlite"
            git("init","--bare",str(remote))
            git("init","-b","main",str(seed))
            (seed/"shared.txt").write_text("cloud-original",encoding="utf-8")
            (seed/"cloud-only.txt").write_text("cloud-only",encoding="utf-8")
            git("add","-A",cwd=seed)
            git("-c","user.name=Test","-c","user.email=test@localhost",
                "commit","-m","initial",cwd=seed)
            git("remote","add","origin",str(remote),cwd=seed)
            git("push","origin","main",cwd=seed)
            local.mkdir()
            (local/"shared.txt").write_text("local-original",encoding="utf-8")
            (local/"local-only.txt").write_text("local-only",encoding="utf-8")
            cloud=Config(str(local),str(remote),policy="remote_wins",local_only="keep")
            preview=run(cloud,db,preview=True)
            self.assertEqual(preview["shared.txt"],"DOWNLOAD")
            self.assertEqual(preview["cloud-only.txt"],"DOWNLOAD")
            self.assertEqual(preview["local-only.txt"],"KEEP")
            run(cloud,db,preview=False)
            self.assertEqual((local/"shared.txt").read_text(),"cloud-original")
            self.assertEqual((local/"cloud-only.txt").read_text(),"cloud-only")
            self.assertEqual((local/"local-only.txt").read_text(),"local-only")
            (local/"shared.txt").write_text("local-new",encoding="utf-8")
            local_wins=Config(str(local),str(remote),mode="push",policy="local_wins",
                              remote_only="keep")
            self.assertEqual(run(local_wins,db,preview=True)["shared.txt"],"UPLOAD")
            run(local_wins,db,preview=False)
            self.assertEqual(git("--git-dir",str(remote),"show","main:shared.txt").stdout,
                             b"local-new")
            # Cache cursor must reflect our own push; next preview must not repeat it.
            self.assertEqual(run(local_wins,db,preview=True)["shared.txt"],"SKIP")

    def test_large_upload_path_list(self):
        with tempfile.TemporaryDirectory() as temp:
            d=Path(temp)
            remote,seed,local=d/"remote.git",d/"seed",d/"local"
            git("init","--bare",str(remote))
            git("init","-b","main",str(seed))
            (seed/"base.txt").write_text("base")
            git("add","--","base.txt",cwd=seed)
            git("-c","user.name=Test","-c","user.email=test@localhost","commit","-m","init",cwd=seed)
            git("remote","add","origin",str(remote),cwd=seed)
            git("push","origin","main",cwd=seed)
            local.mkdir()
            names=["upload-%04d-%s.txt"%(i,"x"*80) for i in range(500)]
            names += ["测试 文件.txt","literal[1].txt","-leading.txt"]
            for name in names:
                (local/name).write_text("payload",encoding="utf-8")
            config=Config(str(local),str(remote),mode="push",policy="local_wins",remote_only="keep")
            run(config,d/"state.sqlite",preview=False,emit=lambda _:None)
            actual=git("--git-dir",str(remote),"ls-tree","-rz","--name-only","main").stdout
            self.assertEqual(set(actual.decode("utf-8").split("\0"))- {""},set(names)|{"base.txt"})

    def test_ignore_rules_without_local_git(self):
        with tempfile.TemporaryDirectory() as temp:
            d=Path(temp)
            remote,seed,local=d/"remote.git",d/"seed",d/"local"
            git("init","--bare",str(remote))
            git("init","-b","main",str(seed))
            (seed/".gitignore").write_text("remote.tmp\n",encoding="utf-8")
            git("add","--",".gitignore",cwd=seed)
            git("-c","user.name=Test","-c","user.email=test@localhost","commit","-m","init",cwd=seed)
            git("remote","add","origin",str(remote),cwd=seed)
            git("push","origin","main",cwd=seed)
            local.mkdir()
            (local/".gitignore").write_text("remote.tmp\nlocal.tmp\n",encoding="utf-8")
            for name in ("remote.tmp","local.tmp","good.txt","instance.lock"):
                (local/name).write_text("test")
            for name in (".alink-test-run",".alink-builds","dist"):
                (local/name).mkdir()
                (local/name/"data.txt").write_text("test")
            cfg=Config(str(local),str(remote),mode="push",policy="local_wins",remote_only="keep")
            run(cfg,d/"state.sqlite",preview=False,emit=lambda _:None)
            actual=git("--git-dir",str(remote),"ls-tree","-rz","--name-only","main").stdout
            self.assertEqual(set(actual.decode("utf-8").split("\0"))-{""},{".gitignore","good.txt"})

    def test_round_trip_and_conflict(self):
        with tempfile.TemporaryDirectory() as temp:
            d=Path(temp)
            remote=d/"remote.git"
            work=d/"seed"
            local=d/"local"
            db=d/"state.sqlite"
            git("init","--bare",str(remote))
            git("init","-b","main",str(work))
            (work/"same.txt").write_text("same",encoding="utf-8")
            git("add","same.txt",cwd=work)
            git("-c","user.name=Test","-c","user.email=test@localhost","commit","-m","init",cwd=work)
            git("remote","add","origin",str(remote),cwd=work)
            git("push","-u","origin","main",cwd=work)
            git("clone","-b","main",str(remote),str(local))
            config=Config(str(local),str(remote))
            self.assertEqual(run(config,db,preview=True)["same.txt"],"SKIP")
            run(config,db,preview=False)
            (local/"new.txt").write_text("local only",encoding="utf-8")
            self.assertEqual(run(config,db,preview=True)["new.txt"],"UPLOAD")
            run(config,db,preview=False)
            check=git("--git-dir",str(remote),"show","main:new.txt")
            self.assertEqual(check.stdout,b"local only")
            # Independent remote change and local change => conflict, no overwrite.
            (local/"same.txt").write_text("local edit",encoding="utf-8")
            (work/"same.txt").write_text("remote edit",encoding="utf-8")
            git("add","same.txt",cwd=work)
            git("-c","user.name=Test","-c","user.email=test@localhost","commit","-m","remote edit",cwd=work)
            git("pull","--rebase","origin","main",cwd=work)
            git("push","origin","main",cwd=work)
            result=run(config,db,preview=True)
            self.assertEqual(result["same.txt"],"CONFLICT")
            self.assertEqual((local/"same.txt").read_text(encoding="utf-8"),"local edit")

if __name__=="__main__":
    unittest.main()
