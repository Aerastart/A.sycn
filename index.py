import os
import sqlite3
import sys
from pathlib import Path

EXCLUDED = {'.git', '.venv', 'node_modules', '__pycache__'}

def scan(root, db):
    root = Path(root).resolve(strict=True)
    db = Path(db).resolve()
    if not root.is_dir() or db.is_relative_to(root):
        raise ValueError('Database must be outside repository')
    db.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS files(root TEXT, path TEXT, size INTEGER, mtime INTEGER, PRIMARY KEY(root,path))')
        previous = {p:(s,m) for p,s,m in conn.execute('SELECT path,size,mtime FROM files WHERE root=?',(str(root),))}
        current = {}
        def fail(error):
            raise error
        for directory, dirs, files in os.walk(root, onerror=fail, followlinks=False):
            dirs[:] = [d for d in dirs if d not in EXCLUDED and not (Path(directory)/d).is_symlink() and not (Path(directory)/d).is_junction()]
            for name in files:
                path = Path(directory)/name
                if path.is_symlink():
                    continue
                stat = path.stat()
                current[path.relative_to(root).as_posix()] = (stat.st_size,stat.st_mtime_ns)
        for path in sorted(current.keys() | previous.keys()):
            if path not in current:
                print('MISSING',path)
            elif path not in previous:
                print('NEW',path)
            elif current[path] != previous[path]:
                print('CHANGED',path)
        conn.execute('DELETE FROM files WHERE root=?',(str(root),))
        conn.executemany('INSERT INTO files VALUES(?,?,?,?)',((str(root),p,s,m) for p,(s,m) in current.items()))

if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('Usage: python index.py ROOT DATABASE')
    scan(sys.argv[1],sys.argv[2])
