"""Live local inventory. On startup/gaps it reconciles; never trusts a stale snapshot."""
import threading
from pathlib import Path
from watcher import ChangeBuffer,start_watcher
from engine import allowed,digest,local_files,safe_file

class LocalMonitor:
    def __init__(self,root):
        self.root=Path(root).resolve(strict=True)
        self.buffer=ChangeBuffer(self.root)
        self.observer=start_watcher(self.buffer)
        self.files=None
        self.lock=threading.Lock()
        self.cycles=0

    def snapshot_files(self):
        with self.lock:
            epoch,invalid,paths=self.buffer.snapshot()
            # Periodic full reconciliation; watchdog alone cannot guarantee
            # detection of all overflow/lost events on every platform.
            if self.files is None or invalid or self.cycles>=10:
                result=local_files(self.root)
                if self.buffer.acknowledge(epoch,reconciled=True):
                    self.files=result
                    self.cycles=0
                else:
                    self.files=None  # next call reconciles again
                return result
            result=dict(self.files)
            for name in paths:
                if not allowed(name):continue
                p=safe_file(self.root,name)
                if p.is_file():
                    data=p.read_bytes()
                    stat=p.stat()
                    if (stat.st_size,stat.st_mtime_ns)!=(len(data),p.stat().st_mtime_ns):
                        self.buffer.invalidate()
                        raise RuntimeError("File changed during monitoring: "+name)
                    result[name]=(digest(data),stat.st_mtime_ns)
                else:
                    result.pop(name,None)
            if self.buffer.acknowledge(epoch):
                self.files=result
                self.cycles+=1
            else:
                self.files=None
            return result

    def close(self):
        self.observer.stop()
        self.observer.join(timeout=5)
