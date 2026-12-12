"""Read-only Git tree delta adapter. Caller supplies fetched commit IDs."""
import re
import subprocess
from incremental import valid_path

def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout

def commit_id(root, revision):
    if not re.fullmatch(r"[0-9a-fA-F]{40}|[0-9a-fA-F]{64}", revision):
        raise ValueError("Expected full commit ID")
    return git(root, "rev-parse", "--verify", revision + "^{commit}").decode("ascii").strip()

def changed_paths(root, old, new):
    old, new = commit_id(root, old), commit_id(root, new)
    if old == new:
        return []
    # Disable rename detection: old and new names both become dirty.
    raw = git(root, "diff", "--no-ext-diff", "--no-renames", "--name-only",
              "-z", old, new, "--")
    return sorted({valid_path(p.decode("utf-8", errors="strict"))
                   for p in raw.split(b"\0") if p})

def ingest_remote(journal, repo, root, old, new):
    if old is None:
        raise ValueError("Initial baseline required")
    paths = changed_paths(root, old, new)
    journal.ingest(repo, "remote", old, new, paths)
    return len(paths)
