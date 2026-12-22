import argparse, json, sys, tempfile
from pathlib import Path
from .core import verify, verify_receipt, loads, Invalid, Missing, MAX_BYTES

def read_json(path):
    with open(path, "rb") as f: raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES: raise Invalid("INPUT_LIMIT")
    return loads(raw)

def main(argv=None):
    p=argparse.ArgumentParser(description="Verify AI work evidence against an independent policy.")
    q=p.add_subparsers(dest='operation',required=True)
    for name in ('verify','verify-receipt'):
        s=q.add_parser(name); s.add_argument('--policy',required=True); s.add_argument('--claim',required=True); s.add_argument('--evidence',required=True)
        if name=='verify-receipt': s.add_argument('--receipt',required=True)
    q.add_parser('demo')
    args=p.parse_args(argv)
    try:
        if args.operation=='demo':
            from .demo import demo
            result=demo()
        else:
            policy=read_json(args.policy); claim=read_json(args.claim)
            if args.operation=='verify-receipt':
                ok=verify_receipt(read_json(args.receipt),policy,claim,args.evidence)
                print(json.dumps({"receipt_matches":ok})); return 0 if ok else 1
            result=verify(policy,claim,args.evidence)
        print(json.dumps(result,indent=2))
        return {"PASS":0,"FAIL":1,"PARTIAL":2,"UNVERIFIED":3}[result["verdict"]]
    except (Invalid,Missing,ValueError,OSError) as e:
        print(json.dumps({"verdict":"UNVERIFIED","error":str(e)}),file=sys.stderr);return 3

if __name__=="__main__": raise SystemExit(main())
