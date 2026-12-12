"""Execute generated policy JSON; preview by default, --execute transfers."""
import argparse
import json
import os
from pathlib import Path
from engine import Config,run

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--config",required=True)
    parser.add_argument("--execute",action="store_true")
    args=parser.parse_args()
    settings=json.loads(Path(args.config).read_text(encoding="utf-8"))
    configs=settings.get("repositories",[settings])
    db=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"AeraSyncNext"/"state.sqlite"
    failures=0
    for data in configs:
        try:
            cfg=Config(**{key:data[key] for key in
                ("root","remote","branch","mode","policy","local_only","remote_only") if key in data})
            print("REPOSITORY",cfg.root,flush=True)
            result=run(cfg,db,preview=not args.execute)
            if "CONFLICT" in result.values():failures+=1
        except Exception as error:
            print("ERROR",str(error),flush=True)
            failures+=1
    return 2 if failures else 0

if __name__=="__main__":
    raise SystemExit(main())
