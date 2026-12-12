"""Live Windows change hints via watchdog; never proves offline continuity."""
import threading
from pathlib import Path
from incremental import valid_path

class ChangeBuffer:
    def __init__(self, root, limit=100000):
        self.root = Path(root).resolve()
        self.limit = limit
        self.lock = threading.Lock()
        self.paths = set()
        self.invalid = True  # startup requires reconciliation
        self.epoch = 0

    def invalidate(self):
        with self.lock:
            self.invalid = True
            self.epoch += 1

    def record(self, path, directory=False):
        if directory:
            self.invalidate()
            return
        try:
            relative = Path(path).relative_to(self.root).as_posix()
            if ".git" in (p.casefold() for p in relative.split("/")):
                return
            relative = valid_path(relative)
        except ValueError:
            self.invalidate()
            return
        with self.lock:
            self.epoch += 1
            self.paths.add(relative)
            if len(self.paths) > self.limit:
                self.invalid = True
                self.paths.clear()

    def snapshot(self):
        with self.lock:
            return self.epoch, self.invalid, sorted(self.paths)

    def acknowledge(self, epoch, *, reconciled=False):
        # Do not discard events arriving during database ingestion.
        with self.lock:
            if epoch != self.epoch:
                return False
            if self.invalid and not reconciled:
                return False
            self.paths.clear()
            self.invalid = False
            return True

def start_watcher(buffer):
    from watchdog.events import FileSystemEventHandler
    from watchdog.observers import Observer

    class Handler(FileSystemEventHandler):
        def on_any_event(self, event):
            if event.event_type not in ("created", "modified", "deleted", "moved"):
                return
            # Directory modified notifications are routine; directory topology
            # changes require reconciliation, not a guessed file list.
            if event.is_directory and event.event_type == "modified":
                return
            buffer.record(event.src_path, event.is_directory)
            if event.event_type == "moved":
                buffer.record(event.dest_path, event.is_directory)

    observer = Observer()
    observer.schedule(Handler(), str(buffer.root), recursive=True)
    observer.start()
    return observer
