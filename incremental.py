"""Read-only planning core. Observations are not synchronization receipts."""
import sqlite3
from dataclasses import dataclass
from pathlib import PurePosixPath

@dataclass(frozen=True)
class Version:
    digest: str
    mtime_ns: int

def decide(local, remote, baseline=None, mode="both"):
    if mode not in ("pull", "push", "both"):
        raise ValueError("Invalid mode")
    if local is None and remote is None:
        return "SKIP"
    if local is None:
        return "DOWNLOAD" if mode != "push" else "KEEP"
    if remote is None:
        return "UPLOAD" if mode != "pull" else "KEEP"
    if local.digest == remote.digest:
        return "SKIP"
    if baseline is not None and local.digest != baseline and remote.digest != baseline:
        return "CONFLICT"
    if local.mtime_ns == remote.mtime_ns:
        return "CONFLICT"
    if local.mtime_ns > remote.mtime_ns:
        return "UPLOAD" if mode != "pull" else "KEEP"
    return "DOWNLOAD" if mode != "push" else "KEEP"

def valid_path(path):
    p = PurePosixPath(path)
    if not path or p.is_absolute() or ".." in p.parts or "\\" in path or ":" in path or ".git" in (x.casefold() for x in p.parts):
        raise ValueError("Invalid repository path")
    if p.as_posix() != path or path == ".":
        raise ValueError("Noncanonical path")
    return path

class Journal:
    """Atomic cursor and dirty-path ingestion; no file transfer or deletion."""
    def __init__(self, database):
        self.db = sqlite3.connect(database)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS cursors(repo TEXT, side TEXT, token TEXT,
            PRIMARY KEY(repo,side));
        CREATE TABLE IF NOT EXISTS dirty(repo TEXT, path TEXT, generation INTEGER NOT NULL,
            PRIMARY KEY(repo,path));
        """)
    def ingest(self, repo, side, expected, token, paths):
        if side not in ("local", "remote") or not token:
            raise ValueError("Invalid cursor")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute("SELECT token FROM cursors WHERE repo=? AND side=?", (repo,side)).fetchone()
            if (row[0] if row else None) != expected:
                raise ValueError("Cursor mismatch: reconciliation required")
            for path in set(paths):
                self.db.execute("""INSERT INTO dirty VALUES(?,?,1)
                    ON CONFLICT(repo,path) DO UPDATE SET generation=generation+1""",
                    (repo,valid_path(path)))
            self.db.execute("""INSERT INTO cursors VALUES(?,?,?)
                ON CONFLICT(repo,side) DO UPDATE SET token=excluded.token""",(repo,side,token))
    def pending(self, repo):
        return self.db.execute("SELECT path,generation FROM dirty WHERE repo=? ORDER BY path",(repo,)).fetchall()
    def close(self):
        self.db.close()
