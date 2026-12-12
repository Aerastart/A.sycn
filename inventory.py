"""Stat-first persistent inventory. Still walks directories; avoids rehashing unchanged files."""
import os
import sqlite3
from pathlib import Path

def inventory(root,database,scope,allowed):
    root=Path(root).resolve(strict=True)
    database=Path(database).resolve()
    if database.is_relative_to(root):raise ValueError("Inventory database inside scanned tree")
    database.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(database)
    try:
        db.execute("""CREATE TABLE IF NOT EXISTS inventory(
            scope TEXT,path TEXT,size INTEGER,mtime INTEGER,digest TEXT,
            PRIMARY KEY(scope,path))""")
        old={p:(s,t,h) for p,s,t,h in db.execute(
            "SELECT path,size,mtime,digest FROM inventory WHERE scope=?",(scope,))}
        current={}
        from engine import SKIP_DIRS,digest
        def fail(error):raise error
        for directory,dirs,files in os.walk(root,onerror=fail,followlinks=False):
            dirs[:]=[d for d in dirs if d.casefold() not in SKIP_DIRS
                     and not (Path(directory)/d).is_symlink()
                     and not (Path(directory)/d).is_junction()]
            for name in files:
                p=Path(directory)/name
                rel=p.relative_to(root).as_posix()
                if not allowed(rel) or p.is_symlink():continue
                st=p.stat()
                previous=old.get(rel)
                if previous and previous[:2]==(st.st_size,st.st_mtime_ns):
                    h=previous[2]
                else:
                    h=digest(p.read_bytes())
                    # Do not accept a file modified while being hashed.
                    st2=p.stat()
                    if (st2.st_size,st2.st_mtime_ns)!=(st.st_size,st.st_mtime_ns):
                        raise RuntimeError("File changed during inventory: "+rel)
                current[rel]=(st.st_size,st.st_mtime_ns,h)
        with db:
            db.execute("DELETE FROM inventory WHERE scope=?",(scope,))
            db.executemany("INSERT INTO inventory VALUES(?,?,?,?,?)",
                ((scope,p,s,t,h) for p,(s,t,h) in current.items()))
        return {p:(h,t) for p,(s,t,h) in current.items()}
    finally:
        db.close()
