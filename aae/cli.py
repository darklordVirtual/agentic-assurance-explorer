import argparse
import sys
from pathlib import Path
from .core import normalize, ADAPTERS
from .render import write_report

def main(argv=None):
    ap=argparse.ArgumentParser(description="Read-only assurance visualization")
    ap.add_argument("input",type=Path)
    ap.add_argument("--adapter",choices=ADAPTERS,required=True)
    ap.add_argument("--source",required=True,help="Public or approved source locator")
    ap.add_argument("--revision",required=True)
    ap.add_argument("--classification",choices=["private","restricted","public"],default="private")
    ap.add_argument("--synthetic",action="store_true")
    ap.add_argument("--out",type=Path,required=True)
    args=ap.parse_args(argv)
    try:
        bundle=normalize(args.input,args.adapter,args.source,args.revision,args.classification,args.synthetic)
        write_report(bundle,args.out)
    except (ValueError, OSError, KeyError, TypeError, RecursionError) as exc:
        ap.exit(2,"Invalid or unsupported input: "+str(exc)+"\n")
    print(args.out/"report.md")
    return 0
if __name__=="__main__":
    sys.exit(main())
