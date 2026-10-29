"""Copy an exact V8 baseline into a NEW folder and apply a checked review overlay."""
from pathlib import Path
import argparse, hashlib, json, shutil

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()

def run(source,out,bundle):
    source=source.resolve();out=out.resolve();bundle=bundle.resolve()
    if out.exists():raise SystemExit('Output must be a NEW folder. Existing or installed maps are never overwritten.')
    if source==out or source in out.parents or out in source.parents:raise SystemExit('Source and output folders must be independent.')
    audit=json.loads((bundle/'reports/source-audit.json').read_text(encoding='utf-8'))
    manifest=json.loads((bundle/'overlay-manifest.json').read_text(encoding='utf-8'))
    expected=audit['source_active_data_sha256']
    actual={p.relative_to(source/'data').as_posix():sha(p) for p in (source/'data').rglob('*') if p.is_file()}
    if actual!=expected:raise SystemExit('Source differs from the pinned clean V8 baseline. Use the original V8 archive; preserve local edits separately.')
    for name,row in manifest['files'].items():
        rel=Path(name)
        if rel.is_absolute() or '..' in rel.parts:raise SystemExit('Unsafe overlay path')
        p=source/rel;q=bundle/'overlay'/rel
        if sha(p)!=row['expected_v8_sha256'] or sha(q)!=row['candidate_sha256']:raise SystemExit('Overlay/source checksum mismatch: '+name)
    if len(manifest['files'])!=len([p for p in (bundle/'overlay').rglob('*') if p.is_file()]):raise SystemExit('Unexpected extra overlay files')
    # All checks precede the first write. copytree refuses a preexisting target.
    shutil.copytree(source,out)
    for name in manifest['files']:shutil.copyfile(bundle/'overlay'/name,out/name)
    # The old baseline inventory no longer describes this separate review copy.
    # Keep the evidence explicit instead of fabricating a replacement release manifest.
    receipt={'status':'Materialized review candidate; source baseline unchanged','baseline':manifest['baseline'],'overlay_files':manifest['files'],'candidate_active_data_sha256':{p.relative_to(out/'data').as_posix():sha(p) for p in (out/'data').rglob('*') if p.is_file()},'baseline_manifest_still_historical':True,'runtime_tested':False}
    (out/'REGION-REVIEW-OVERLAY.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    (out/'REGION-REVIEW-README.txt').write_text('This is a separate map review copy, not a repacked V8 release.\nRead REGION-REVIEW-OVERLAY.json for current data hashes.\nThe original manifest-standalone.json and PACKAGE-CONTENTS.json remain baseline evidence and will intentionally fail the baseline-only verifier after this overlay.\nRepack the project and update its release counts/manifests only when integrating the reviewed regions. Engine runtime testing is still required.\n',encoding='utf-8')
    assert all(sha(source/'data'/name)==digest for name,digest in expected.items())
    print(json.dumps({'status':receipt['status'],'output':str(out),'overlay_files':len(manifest['files']),'active_data_files':len(receipt['candidate_active_data_sha256']),'source_unchanged':True},indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--bundle',type=Path,default=Path(__file__).resolve().parent.parent);a=p.parse_args();run(a.source,a.out,a.bundle)
