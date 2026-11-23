"""Rebuild source-only reserved-key evidence from published main and current bytes."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,subprocess,tempfile
import current_authoring

ROOT=Path(__file__).resolve().parents[1]
def need(ok,msg):
    if not ok:raise ValueError(msg)
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def git(root,*args):
    p=subprocess.run(['git',*args],cwd=root,capture_output=True);need(p.returncode==0,'published Git input unavailable');return p.stdout
def build(root):
    root=Path(root).resolve()
    s=importlib.util.spec_from_file_location('rebuild_reserved_source',root/'tools/reserved_native_current_owner_v2.py');api=importlib.util.module_from_spec(s);s.loader.exec_module(api)
    c=api.contract(root);comp=api.component(root,c)
    need(git(root,'rev-parse',api.BASELINE+'^{tree}').decode().strip()==api.TREE,'published baseline/tree differs')
    target_proofs=[]
    for t in comp['targets']:
        name='authoring/current-source36/'+t['path'];before=git(root,'show',api.BASELINE+':'+name);need(pin(before)==t['before'],'published target preimage differs')
        after=api.checked(root,name,t['after']);need(api.transform(before,t)==after and api.transform(after,t,True)==before,'public target replay/inverse differs')
        target_proofs.append({'path':t['path'],'before':pin(before),'after':pin(after),'baseline_git_blob':git(root,'rev-parse',api.BASELINE+':'+name).decode().strip(),'atoms':len(t['spans'])})
    legacy={}
    for n,row in c['public_legacy_references'].items():
        raw=git(root,'show',api.BASELINE+':'+row['path']);need(pin(raw)==row['pin'],'published legacy body differs')
        need(git(root,'rev-parse',api.BASELINE+':'+row['path']).decode().strip()==row['git_blob'],'published legacy Git blob differs')
        need((root/row['path']).read_bytes()==raw,'retained historical root was modified')
        legacy[n]=api.blocks(raw)
    stable=[]
    for row in c['collision_witnesses']:
        loc=row['locator'];key=tuple(loc[2:]);hits=[line for _,line in legacy[row['path']][key]if line==row['legacy_line']]
        need(len(hits)==1,'published stable collision field is not unique')
        stable.append({'path':row['path'],'locator':loc,'public_actor':row['public_actor'],'line_pin':pin(hits[0].encode('latin1'))})
    protected={}
    for n,p in c['protected_main'].items():
        raw=git(root,'show',api.BASELINE+':'+n);need(pin(raw)==p and (root/n).read_bytes()==raw,'PR26 protected source differs');protected[n]=p
    # The frozen old consumers need a logical source view, not the engine tree.
    main=json.loads(git(root,'show',api.BASELINE+':reports/source36-sync/AUTHORING-INPUTS.json'))
    with tempfile.TemporaryDirectory(prefix='dlva-rebuild-reserved-')as tmp:
        view=Path(tmp)/'logical';view.mkdir()
        for n,row in main['files'].items():
            if n == current_authoring.ARTWORK_DESCRIPTOR:
                raw = current_authoring.historical_culture_descriptor(root)
            else:
                raw = (root / row['repository_path']).read_bytes()
            need(not raw.startswith(b'version https://git-lfs'), 'resolved public source required')
            dest=view/n;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
        for n in ['tools/reserved_native_current_owner_v2.py',api.CONTRACT,c['component']['path']]:
            dest=view/n;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((root/n).read_bytes())
        result=api.review(view)
    need(len(stable)==37 and result['native_projection']['typed_repairs']['typed_fields']==193,'public proof scope')
    return {'schema':'dlva-public-current-owner-reserved-native-proof/2','baseline':api.BASELINE,'tree':api.TREE,'source_epoch':api.EPOCH,
        'contract':api.CONTRACT_PIN,'source_review':result,'targets':target_proofs,'published_unique_collision_fields':stable,
        'public_legacy_references':c['public_legacy_references'],'protected_PR26':protected,
        'no_private_envelope_parser_asset_or_native_receipt_input':True,'native_tests':'NOT_RUN','publication_or_beta_approval':False}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--output-new',type=Path,required=True);a=p.parse_args()
    root=a.root.resolve();out=a.output_new.resolve()
    try:
        need(not out.exists(),'fresh proof output required');need(root not in out.parents and out not in root.parents and root!=out,'proof output must be outside input source')
        report=build(root);raw=(json.dumps(report,indent=2,sort_keys=True)+'\n').encode()
        with out.open('xb')as f:f.write(raw)
        print(json.dumps({'status':'PASS_REBUILT_RESERVED_NATIVE_SOURCE_ONLY','proof':pin(raw),'native_tests':'NOT_RUN'}));return 0
    except (ValueError,OSError,KeyError,TypeError)as e:
        print(json.dumps({'status':'REFUSED_RESERVED_NATIVE_PROOF','reason':str(e),'native_tests':'NOT_RUN'}));return 2
if __name__=='__main__':raise SystemExit(main())
