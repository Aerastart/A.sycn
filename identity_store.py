"""Persistent identity index. Volume and journal identity scope every lookup."""
import sqlite3
from incremental import valid_path

class IdentityStore:
    def __init__(self, database):
        self.db=sqlite3.connect(database)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS identity_scope(
            repo TEXT PRIMARY KEY, volume TEXT NOT NULL, journal TEXT NOT NULL,
            root_id TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS identities(
            repo TEXT NOT NULL, file_id TEXT NOT NULL, path TEXT NOT NULL,
            directory INTEGER NOT NULL CHECK(directory IN (0,1)),
            PRIMARY KEY(repo,file_id,path));
        CREATE INDEX IF NOT EXISTS identity_path ON identities(repo,path);
        """)
    def replace_baseline(self, repo, volume, journal, root_id, entries):
        """Call only with a complete, independently reconciled baseline."""
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            self.db.execute("DELETE FROM identities WHERE repo=?",(repo,))
            self.db.execute("INSERT OR REPLACE INTO identity_scope VALUES(?,?,?,?)",
                            (repo,str(volume),str(journal),str(root_id)))
            self.db.executemany("INSERT INTO identities VALUES(?,?,?,?)",
                ((repo,str(fid),valid_path(path),int(directory))
                 for fid,path,directory in entries))
    def scope(self, repo):
        return self.db.execute("SELECT volume,journal,root_id FROM identity_scope WHERE repo=?",
                               (repo,)).fetchone()
    def lookup(self, repo, volume, journal, file_id):
        scope=self.scope(repo)
        if scope is None or scope[:2]!=(str(volume),str(journal)):
            raise ValueError("Identity baseline unavailable or stale")
        return self.db.execute("SELECT path,directory FROM identities WHERE repo=? AND file_id=? ORDER BY path",
                               (repo,str(file_id))).fetchall()
    def close(self):
        self.db.close()
