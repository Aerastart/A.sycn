"""Read-only remote commit and tree inspection via authenticated gh CLI."""
import json
import subprocess
import re

def api(endpoint):
    result=subprocess.run(["gh","api",endpoint],capture_output=True,text=True,encoding="utf-8",check=True,timeout=120)
    return json.loads(result.stdout)

def snapshot(repo, branch="main"):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",repo):
        raise ValueError("Invalid repository")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+",branch):
        raise ValueError("Invalid branch")
    commit=api(f"repos/{repo}/commits/{branch}")
    sha=commit["sha"]
    tree=api(f"repos/{repo}/git/trees/{commit['commit']['tree']['sha']}?recursive=1")
    if tree.get("truncated"):
        raise RuntimeError("Incomplete remote tree; refusing to use snapshot")
    return sha,{item["path"]:item["sha"] for item in tree["tree"] if item["type"]=="blob" and item["mode"] in ("100644","100755")}

def diff(previous,current):
    return {p:("NEW" if p not in previous else "MISSING" if p not in current else "CHANGED") for p in previous.keys()|current.keys() if previous.get(p)!=current.get(p)}
