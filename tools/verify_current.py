"""Verify the authoritative selected authoring source, separate from legacy data."""
import argparse,json
from pathlib import Path
import current_authoring

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--report-new',type=Path);a=p.parse_args()
    try:
        result=current_authoring.verify(a.root)
        if a.report_new:
            if a.report_new.exists():raise ValueError('Fresh report path required')
            a.report_new.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
        print(json.dumps(result,sort_keys=True));return 0
    except (ValueError,OSError,KeyError,TypeError) as e:
        print(json.dumps({'status':'FAIL_CURRENT_AUTHORING_SOURCE','reason':str(e),'native_qualified':False}));return 1

if __name__=='__main__':raise SystemExit(main())
