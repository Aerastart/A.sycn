"""Git-backed safe sync. Remote writes use an isolated temporary worktree, never local .git."""
import hashlib
from contextlib import contextmanager
import json
import os
import re
import shutil
import sqlite3
import subprocess
import tempfile
import threading
from urllib.parse import urlsplit
from dataclasses import dataclass
from pathlib import Path
from incremental import valid_path
from policy import Policy,decide

SKIP_DIRS={".git",".venv","node_modules","__pycache__",".alink-test-run",".alink-builds","dist","build",".pytest_cache",".mypy_cache",".ruff_cache"}
SKIP_NAMES={"instance.lock",".env","credentials.json","secrets.json","id_rsa","id_ed25519","token.json"}
LOCKS={}
LOCK_GUARD=threading.Lock()

def git(*args,cwd=None,input_data=None):
    # Windows GUI apps must not spawn a visible console for every Git command.
    flags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0
    p=subprocess.run(["git",*map(str,args)],cwd=cwd,capture_output=True,
                     timeout=180,creationflags=flags,input=input_data)
    if p.returncode:
        raise RuntimeError(p.stderr.decode("utf-8","replace").strip() or "Git failed")
    return p.stdout

def stage_uploads(paths, cwd):
    # NUL-delimited literal pathspecs avoid Windows CreateProcess command limits.
    payload = b"".join(p.encode("utf-8") + b"\x00" for p in paths)
    git("--literal-pathspecs", "add", "--pathspec-from-file=-",
        "--pathspec-file-nul", cwd=cwd, input_data=payload)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def allowed(path):
    parts=path.split("/")
    if any(p.casefold()==".git" for p in parts):return False
    valid_path(path)
    if any(p.casefold() in SKIP_DIRS for p in parts): return False
    if any(p.casefold() in SKIP_NAMES or p.casefold().startswith(".env.")
           or p.casefold().endswith((".key",".pem",".p12",".pfx",".sqlite",".db",".log"))
           or p.casefold() in {"backup","backups","logs","cache",".cache"}
           for p in parts): return False
    return True

def safe_file(root,name):
    valid_path(name)
    base=Path(root).resolve(strict=True)
    p=base.joinpath(*name.split("/"))
    if not p.resolve().is_relative_to(base): raise ValueError("Path escapes repository")
    for part in [base,*[base.joinpath(*name.split("/")[:i]) for i in range(1,len(name.split("/")))]]:
        if part.is_symlink() or (part.exists() and not part.is_dir()): raise ValueError("Unsafe parent")
    if p.is_symlink() or (p.exists() and not p.is_file()): raise ValueError("Unsafe target")
    return p

def ignored_paths(root, cache, names):
    if not names:
        return set()
    payload=b"".join(n.encode("utf-8")+b"\0" for n in names)
    flags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0
    p=subprocess.run(["git","--git-dir="+str(cache/".git"),
                      "--work-tree="+str(root),"check-ignore","-z","--stdin"],
                     cwd=root,input=payload,capture_output=True,timeout=180,
                     creationflags=flags)
    if p.returncode not in (0,1):
        raise RuntimeError("Git ignore check failed: "+p.stderr.decode("utf-8","replace"))
    return {n.decode("utf-8") for n in p.stdout.split(b"\0") if n}

def local_files(root, cache=None, failures=None, emit=None):
    result={}
    names=[]
    def walk_error(error):
        raise error
    for directory,dirs,files in os.walk(root,followlinks=False,onerror=walk_error):
        dirs[:]=[d for d in dirs if allowed((Path(directory)/d).relative_to(root).as_posix())
                 and not (Path(directory)/d).is_symlink() and not (Path(directory)/d).is_junction()]
        for filename in files:
            p=Path(directory)/filename
            rel=p.relative_to(root).as_posix()
            if not allowed(rel) or p.is_symlink(): continue
            names.append(rel)
    ignored=set()
    if cache is not None:
        ignored=ignored_paths(root,cache,names)|ignored_paths(cache,cache,names)
    for rel in names:
        if rel in ignored:
            if emit: emit("IGNORED "+rel)
            continue
        p=Path(root)/rel
        try:
            result[rel]=(digest(p.read_bytes()),p.stat().st_mtime_ns)
        except OSError as error:
            if failures is None: raise
            failures[rel]=str(error)
            if emit: emit("FILE_ERROR "+rel+": "+str(error))
    return result


@contextmanager
def remote_workspace(root, remote, branch, state_path):
    # Cache is private to this root and remote; never clean the user's repository.
    state_dir=Path(state_path).resolve().parent
    state_dir.mkdir(parents=True,exist_ok=True)
    key=digest((str(root)+"|"+remote+"|"+branch).encode("utf-8"))[:24]
    cache=state_dir/"git-cache"/key
    if cache.exists():
        if not (cache/".git").is_dir():
            raise RuntimeError("Remote cache is not a Git checkout")
        origin=git("remote","get-url","origin",cwd=cache).decode().strip()
        if origin!=remote:raise RuntimeError("Remote cache identity mismatch")
        git("fetch","--quiet","--no-tags","origin",branch,cwd=cache)
        git("reset","--hard","FETCH_HEAD",cwd=cache)
        git("clean","-fdx",cwd=cache)
    else:
        cache.parent.mkdir(parents=True,exist_ok=True)
        git("clone","--quiet","--single-branch","--branch",branch,"--",remote,cache)
    yield cache


def acquire_process_lock(root,state_path):
    directory=Path(state_path).resolve().parent/"locks"
    directory.mkdir(parents=True,exist_ok=True)
    name=digest(str(root).casefold().encode("utf-8"))[:24]+".lock"
    stream=open(directory/name,"a+b")
    try:
        stream.seek(0)
        stream.write(b"\0")
        stream.flush()
        stream.seek(0)
        if os.name=="nt":
            import msvcrt
            msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(stream.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        return stream
    except BaseException:
        stream.close()
        raise RuntimeError("Repository is locked by another process")

def release_process_lock(stream):
    stream.seek(0)
    if os.name=="nt":
        import msvcrt
        msvcrt.locking(stream.fileno(),msvcrt.LK_UNLCK,1)
    else:
        import fcntl
        fcntl.flock(stream.fileno(),fcntl.LOCK_UN)
    stream.close()

class State:
    def __init__(self,path):
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS baseline(repo TEXT,path TEXT,local_hash TEXT,remote_hash TEXT,PRIMARY KEY(repo,path))")
        self.db.execute("CREATE TABLE IF NOT EXISTS sync_runs(id INTEGER PRIMARY KEY,repo TEXT,mode TEXT,result TEXT,detail TEXT)")
    def baselines(self,repo):
        return {p:(l,r) for p,l,r in self.db.execute("SELECT path,local_hash,remote_hash FROM baseline WHERE repo=?",(repo,))}
    def save(self,repo,mode,rows,events,failures=None):
        with self.db:
            for path,(local,remote) in rows.items():
                self.db.execute("INSERT OR REPLACE INTO baseline VALUES(?,?,?,?)",(repo,path,local,remote))
            self.db.execute("INSERT INTO sync_runs(repo,mode,result,detail) VALUES(?,?,?,?)",
                            (repo,mode,"PARTIAL" if failures else "DONE",json.dumps({"actions":events,"failures":failures or {}},ensure_ascii=False)))
    def close(self):self.db.close()

@dataclass
class Config:
    root: str
    remote: str
    branch: str="main"
    mode: str="both"
    policy: str="safe"
    local_only: str="upload"
    remote_only: str="download"

def plan(local,remote,base,mode,policy=None):
    return decide(local,remote,base,mode,policy)

def run(config,state_path,emit=print,preview=True,monitor=None):
    if config.mode not in ("pull","push","both"):raise ValueError("Invalid direction")
    policy=Policy(config.policy,config.local_only,config.remote_only)
    policy.validate()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,180}",config.branch) or ".." in config.branch or config.branch.endswith(("/",".lock")):
        raise ValueError("Unsafe branch name")
    root=Path(config.root).resolve(strict=True)
    if not root.is_dir():raise ValueError("Missing repository")
    if Path(state_path).resolve().is_relative_to(root):
        raise ValueError("State and remote cache must be outside repository")
    remote=config.remote
    if not remote or remote.startswith("-"):raise ValueError("Invalid remote")
    if "://" in remote:
        parsed=urlsplit(remote)
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("Remote URL must not embed credentials or query parameters")
    key=str(root).casefold()
    with LOCK_GUARD:
        lock=LOCKS.setdefault(key,threading.Lock())
    if not lock.acquire(blocking=False):raise RuntimeError("Repository already syncing")
    guard=None
    try:
        guard=acquire_process_lock(root,state_path)
        with remote_workspace(root,remote,config.branch,state_path) as tmp:
            from remote_index import snapshot
            remote_scope=key+"|"+remote+"|"+config.branch+"|inventory-v105"
            remote_files=snapshot(tmp,Path(state_path).with_name("remote-index.sqlite"),
                                  remote_scope,allowed,local_files,git)
            failures={}
            local=local_files(root,tmp,failures,emit)
            remote_files={n:v for n,v in remote_files.items() if allowed(n) and n not in failures}
            state=State(state_path)
            try:
                base=state.baselines(key+"|"+remote+"|"+config.branch)
                actions=plan(local,remote_files,base,config.mode,policy)
                for name,action in actions.items():emit(f"{action} {name}")
                if preview:
                    if failures: raise RuntimeError(f"Preview incomplete: {len(failures)} unreadable files")
                    return actions
                updates={}
                uploads=[]
                for name,action in actions.items():
                    if action not in ("UPLOAD","DOWNLOAD"):continue
                    try:
                        source= safe_file(root if action=="UPLOAD" else tmp,name)
                        target= safe_file(tmp if action=="UPLOAD" else root,name)
                        # Recheck both sides immediately before transfer.
                        if not source.is_file():raise RuntimeError("Source changed: "+name)
                        expected=(local if action=="UPLOAD" else remote_files)[name][0]
                        data=source.read_bytes()
                        if digest(data)!=expected:raise RuntimeError("Source changed: "+name)
                        target_snapshot=(remote_files if action=="UPLOAD" else local).get(name)
                        if target.exists():
                            if target_snapshot is None or not target.is_file():
                                raise RuntimeError("Target appeared after planning: "+name)
                            if digest(target.read_bytes())!=target_snapshot[0]:
                                raise RuntimeError("Target changed: "+name)
                        elif target_snapshot is not None:
                            raise RuntimeError("Target disappeared after planning: "+name)
                        target.parent.mkdir(parents=True,exist_ok=True)
                        if action=="DOWNLOAD":
                            fd,stage=tempfile.mkstemp(dir=target.parent,prefix=".aera-stage-")
                            try:
                                with os.fdopen(fd,"wb") as stream:stream.write(data)
                                os.replace(stage,target)
                            finally:
                                if os.path.exists(stage):os.unlink(stage)
                        else:
                            fd,stage=tempfile.mkstemp(dir=target.parent,prefix=".aera-stage-")
                            try:
                                with os.fdopen(fd,"wb") as stream:stream.write(data)
                                os.replace(stage,target)
                            finally:
                                if os.path.exists(stage):os.unlink(stage)
                            uploads.append(name)
                        updates[name]=(digest(data),digest(data))
                    except (OSError,ValueError,RuntimeError) as error:
                        failures[name]=str(error)
                        emit("FILE_ERROR "+name+": "+str(error))
                if uploads:
                    stage_uploads(uploads, tmp)
                    git("-c","user.name=Aera Sync Next","-c","user.email=aera-sync@localhost",
                        "commit","-m","Aera Sync Next file synchronization",cwd=tmp)
                    git("push","origin","HEAD:"+config.branch,cwd=tmp)
                    # Invalidate remote delta cache after local commit/push; otherwise
                    # the next fetch sees an unchanged HEAD and returns stale hashes.
                    from remote_index import invalidate
                    invalidate(Path(state_path).with_name("remote-index.sqlite"),remote_scope)
                # Baseline only after successful transfers and push.
                for name,action in actions.items():
                    if action=="SKIP":
                        updates[name]=(local[name][0],remote_files[name][0])
                    elif action=="KEEP" and name in local and name in remote_files:
                        # Preserve both observed hashes as the new common observation;
                        # do not acknowledge a deletion or a conflict as synchronized.
                        pass
                state.save(key+"|"+remote+"|"+config.branch,config.mode,updates,list(actions.items()),failures)
                if monitor is not None and any(a=="DOWNLOAD" for a in actions.values()):
                    monitor.buffer.invalidate()  # reconcile own writes before next plan
                emit(f"SUMMARY uploaded={len(uploads)} downloaded={sum(a=='DOWNLOAD' and n in updates for n,a in actions.items())} skipped={sum(a=='SKIP' for a in actions.values())} failed={len(failures)}")
                if failures:
                    raise RuntimeError(f"PARTIAL: {len(failures)} files failed; successful transfers retained")
                return actions
            finally:state.close()
    finally:
        if guard is not None:release_process_lock(guard)
        lock.release()
