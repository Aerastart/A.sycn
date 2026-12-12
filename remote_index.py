"""Incremental remote inventory keyed by verified Git commit and cache scope."""
import sqlite3
from pathlib import Path

def snapshot(cache,database,scope,allowed,local_files,git):
    cache=Path(cache).resolve(strict=True)
    database=Path(database).resolve()
    if database.is_relative_to(cache):raise ValueError("Index inside Git cache")
    database.parent.mkdir(parents=True,exist_ok=True)
    current_commit=git("rev-parse","HEAD",cwd=cache).decode("ascii").strip()
    db=sqlite3.connect(database)
    try:
        db.execute("CREATE TABLE IF NOT EXISTS remote_cursor(scope TEXT PRIMARY KEY,commit_id TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS remote_files(scope TEXT,path TEXT,digest TEXT,mtime INTEGER,PRIMARY KEY(scope,path))")
        row=db.execute("SELECT commit_id FROM remote_cursor WHERE scope=?",(scope,)).fetchone()
        old_commit=row[0] if row else None
        previous={p:(h,t) for p,h,t in db.execute(
            "SELECT path,digest,mtime FROM remote_files WHERE scope=?",(scope,))}
        if old_commit==current_commit:
            return previous
        if old_commit is None:
            result=local_files(cache)
        else:
            try:
                raw=git("diff","--no-ext-diff","--no-renames","--name-only","-z",
                        old_commit,current_commit,"--",cwd=cache)
                names={p.decode("utf-8") for p in raw.split(b"\0") if p}
                result=dict(previous)
                from engine import safe_file,digest
                for name in names:
                    if not allowed(name):
                        result.pop(name,None)
                        continue
                    path=safe_file(cache,name)
                    if path.is_file():
                        result[name]=(digest(path.read_bytes()),path.stat().st_mtime_ns)
                    else:
                        result.pop(name,None)
            except (RuntimeError,ValueError,UnicodeError):
                # Missing old commit, incompatible tree, etc. => full reconciliation.
                result=local_files(cache)
        with db:
            db.execute("DELETE FROM remote_files WHERE scope=?",(scope,))
            db.executemany("INSERT INTO remote_files VALUES(?,?,?,?)",
                           ((scope,p,h,t) for p,(h,t) in result.items()))
            db.execute("INSERT OR REPLACE INTO remote_cursor VALUES(?,?)",(scope,current_commit))
        return result
    finally:db.close()


def invalidate(database,scope):
    """After local Git commits the prior cursor cannot describe current HEAD."""
    db=sqlite3.connect(database)
    try:
        with db:
            db.execute("DELETE FROM remote_cursor WHERE scope=?",(scope,))
    finally:db.close()
