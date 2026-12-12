"""Headless preview and explicit sync entrypoint."""
import argparse
import os
from pathlib import Path
from engine import Config,run

def main():
    p=argparse.ArgumentParser(description="Aera Sync Next")
    p.add_argument("--root",required=True)
    p.add_argument("--remote",required=True)
    p.add_argument("--branch",default="main")
    p.add_argument("--mode",choices=("pull","push","both"),default="both")
    p.add_argument("--execute",action="store_true",help="Actually transfer; default preview")
    args=p.parse_args()
    db=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"AeraSyncNext"/"state.sqlite"
    result=run(Config(args.root,args.remote,args.branch,args.mode),db,preview=not args.execute)
    if any(a=="CONFLICT" for a in result.values()):return 2
    return 0

if __name__=="__main__":
    raise SystemExit(main())
