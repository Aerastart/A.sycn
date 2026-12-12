"""Explicit per-file sync policy. No deletion propagation."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Policy:
    conflict: str="safe"
    local_only: str="upload"
    remote_only: str="download"

    def validate(self):
        if self.conflict not in ("safe","local_wins","remote_wins"):
            raise ValueError("Invalid conflict policy")
        if self.local_only not in ("upload","keep") or self.remote_only not in ("download","keep"):
            raise ValueError("Invalid unique-file policy")

def decide(local,remote,base,mode="both",policy=None):
    policy=policy or Policy()
    policy.validate()
    if mode not in ("pull","push","both"):raise ValueError("Invalid mode")
    actions={}
    for path in sorted(local.keys()|remote.keys()):
        l=local.get(path)
        r=remote.get(path)
        if l and r:
            if l[0]==r[0]:
                actions[path]="SKIP"
                continue
            if policy.conflict=="local_wins":
                actions[path]="UPLOAD" if mode in ("push","both") else "KEEP"
                continue
            if policy.conflict=="remote_wins":
                actions[path]="DOWNLOAD" if mode in ("pull","both") else "KEEP"
                continue
            previous=base.get(path)
            if previous is None:
                actions[path]="CONFLICT"
                continue
            local_changed=l[0]!=previous[0]
            remote_changed=r[0]!=previous[1]
            if local_changed and remote_changed:
                actions[path]="CONFLICT"
            elif local_changed:
                actions[path]="UPLOAD" if mode in ("push","both") else "KEEP"
            elif remote_changed:
                actions[path]="DOWNLOAD" if mode in ("pull","both") else "KEEP"
            else:
                actions[path]="CONFLICT"
        elif l:
            actions[path]="UPLOAD" if policy.local_only=="upload" and mode in ("push","both") else "KEEP"
        elif r:
            actions[path]="DOWNLOAD" if policy.remote_only=="download" and mode in ("pull","both") else "KEEP"
    return actions
