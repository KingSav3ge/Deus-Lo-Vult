"""Build a fresh source-only authoring export from the selected current profile.

No full mod, engine, installed tree, preference, save or runtime is assembled.
"""
from pathlib import Path
import argparse,hashlib,json
import current_authoring

def build(root,output):
    root=Path(root).resolve();output=Path(output).resolve()
    current_authoring.require(not output.exists(),'Fresh output directory required')
    current_authoring.require(root not in output.parents and output not in root.parents,'Output must be outside source input tree')
    result=current_authoring.verify(root);_,_,manifest=current_authoring.load(root)
    names={r['repository_path'] for r in manifest['files'].values()}|{current_authoring.MANIFEST,'PACKAGE-CONTENTS.json'}
    bodies={n:current_authoring.path(root,n).read_bytes() for n in names}
    output.mkdir(parents=True)
    for n,raw in bodies.items():
        target=output/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        current_authoring.require(target.read_bytes()==raw,'Source output readback mismatch')
    exported=current_authoring.verify(output)
    receipt={'schema':'dlva-current-authoring-source-export/1','checkpoint_id':current_authoring.ID,
        'source_git_head':result['actual_git_head'],'files':{n:current_authoring.pin(b) for n,b in bodies.items()},
        'source_verification':exported['status'],'full_mod_or_runtime':False,'native_qualified':False}
    (output/'SOURCE-EXPORT-RECEIPT.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
    return receipt

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--output-new',type=Path,required=True);a=p.parse_args()
    try:
        r=build(a.root,a.output_new);print(json.dumps({'status':'PASS_AUTHORING_SOURCE_EXPORT_ONLY','files':len(r['files']),'native_qualified':False}));return 0
    except (ValueError,KeyError,OSError,TypeError) as e:
        print(json.dumps({'status':'REFUSED_AUTHORING_SOURCE_EXPORT','reason':str(e),'native_qualified':False}));return 2

if __name__=='__main__':raise SystemExit(main())
