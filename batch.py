"""Global multi-repository preview / sync. Each repo has an independent state scope."""
import argparse
import json
import os
from pathlib import Path
from engine import Config,run

def main():
    p=argparse.ArgumentParser()
    p.add_argument("config",help="JSON file with repositories list")
    p.add_argument("--execute",action="store_true",help="Explicitly enable transfers")
    args=p.parse_args()
    data=json.loads(Path(args.config).read_text(encoding="utf-8"))
    repositories=data.get("repositories")
    if not isinstance(repositories,list) or not repositories:
        raise ValueError("Expected nonempty repositories list")
    db=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"AeraSyncNext"/"state.sqlite"
    failures=0
    for entry in repositories:
        try:
            config=Config(**entry)
            print("REPOSITORY",config.root,flush=True)
            actions=run(config,db,preview=not args.execute)
            if "CONFLICT" in actions.values():failures+=1
        except Exception as error:
            failures+=1
            print("ERROR",entry.get("root","?"),str(error),flush=True)
    return 2 if failures else 0

if __name__=="__main__":
    raise SystemExit(main())
