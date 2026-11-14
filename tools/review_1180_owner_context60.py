"""Explicit separate owner-context dispatch; the existing CLI stays unchanged."""
import argparse,json,sys
from pathlib import Path
import receiver_owner_context_public_v1 as owner
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ('root','owner-evidence-directory','predecessor-root','protected-main-root'):
        p.add_argument('--'+flag,type=Path,required=True)
    p.add_argument('--baseline-commit',required=True);p.add_argument('--owner-source-epoch',required=True);p.add_argument('--report-new',type=Path)
    a=p.parse_args()
    try:
        if a.report_new:owner.need(not a.report_new.exists(),'report output already exists')
        r=owner.review_root(a.root,a.baseline_commit,a.owner_source_epoch,a.owner_evidence_directory,a.predecessor_root,a.protected_main_root)
        if a.report_new:
            with a.report_new.open('x',encoding='utf-8') as f:json.dump(r,f,indent=2,ensure_ascii=False);f.write('\n')
        print(json.dumps({'result':r['result'],'counts':r['counts'],'source_epoch':r['source_epoch'],'native_tests':'UNRUN'}));return 2
    except (ValueError,KeyError,OSError,TypeError) as e:p.exit(1,'REFUSED: '+str(e)+'\n')
if __name__=='__main__':sys.exit(main())
