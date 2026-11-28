"""Rebuild portable source facts from pinned public Git bodies and current source.

Run from a resolved authoring checkout with the pinned baseline in Git history.
Only a fresh external proof directory is written. No source/runtime is modified.
"""
from pathlib import Path, PurePosixPath
import argparse, hashlib, importlib.util, json, re, subprocess, sys

ROOT=Path(__file__).resolve().parents[1]
API='tools/owner_context_public_v1.py'
EVIDENCE='validation/current-source36/owner-context-public-v1'

def need(ok,message):
    if not ok:raise ValueError(message)
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def encode(value):return (json.dumps(value,indent=2,ensure_ascii=False)+'\n').encode()
def path(root,name):
    n=PurePosixPath(name)
    need(bool(name) and not n.is_absolute() and '..' not in n.parts and '\\' not in name and ':' not in name,'unsafe repository-relative path')
    target=root/name
    for p in [target,*target.parents]:
        need(not p.is_symlink(),'source symlink refused')
        if p==root:break
    need(target.resolve().is_relative_to(root),'source path escape');return target
def git(root,*args):
    result=subprocess.run(['git',*args],cwd=root,capture_output=True)
    need(result.returncode==0,'pinned public baseline Git object unavailable')
    return result.stdout
def load_api(root):
    spec=importlib.util.spec_from_file_location('public_owner_proof_api',path(root,API))
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def baseline_body(root,baseline,name,expected,blob):
    path(root,name)
    need(git(root,'rev-parse',baseline+':'+name).decode().strip()==blob,'baseline Git blob differs')
    raw=git(root,'show',baseline+':'+name)
    if raw.startswith(b'version https://git-lfs.github.com/spec/v1\n'):
        match=re.fullmatch(rb'version https://git-lfs.github.com/spec/v1\noid sha256:([0-9a-f]{64})\nsize ([0-9]+)\n',raw)
        need(match is not None and expected=={'bytes':int(match[2]),'sha256':match[1].decode()},'baseline LFS pointer/body contract differs')
        raw=path(root,name).read_bytes()
    need(pin(raw)==expected,'pinned public baseline body differs');return raw
def build_files(root):
    root=Path(root).resolve();api=load_api(root);c=api.contract()
    need(c['schema']=='dlva-public-owner-proof-inputs/1','public input schema required')
    need(git(root,'rev-parse',c['baseline']+'^{tree}').decode().strip()==c['tree'],'public baseline tree differs')
    spec=importlib.util.spec_from_file_location('public_owner_current_authoring',path(root,'tools/current_authoring.py'))
    current=importlib.util.module_from_spec(spec);spec.loader.exec_module(current)
    data={}
    for role in ('before','after','protected_main'):
        need(set(c['repository_inputs'][role])==set(c[role]),'public repository input set mismatch')
        values={}
        for n,row in c['repository_inputs'][role].items():
            need(row['body']==c[role][n],'public input pin relationship mismatch')
            # A successor row's Git blob is the *before* witness, not its new body.
            expected=c['before'][n] if role=='after' else row['body']
            original=baseline_body(root,c['baseline'],row['repository_path'],expected,row['baseline_git_blob'])
            raw=path(root,row['repository_path']).read_bytes() if role=='after'else original
            need(pin(raw)==row['body'],'current public source body differs')
            if role=='protected_main':
                # Keep the sealed proof on its original bytes after the exact registry-link change.
                need(current.owner60_protected_body(root,row['repository_path'],row['body'])==original,
                     'protected current main body changed')
            values[n]=raw
        data[role]=values
    for row in c['references'].values():
        original=git(root,'show',c['baseline']+':'+row['path'])
        need(pin(original)==row['pin'] and original==path(root,row['path']).read_bytes(),'published strict predecessor differs')
    component_raw=path(root,c['component']['path']).read_bytes()
    need(pin(component_raw)==c['component']['pin'],'public two-target component differs')
    component=api.unique_json(component_raw)
    need(component['schema']=='dlva-byte-component/1' and [t['path']for t in component['targets']]==['RUNTIME-REGION-CROSSWALK.json',api.SCENE],'exact public two-target component required')
    # The unchanged published transform verifies exact pins and before/after spans.
    spec=importlib.util.spec_from_file_location('public_old_transform',path(root,'tools/receiver_prague_contract_v3.py'))
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    for t in component['targets']:
        need(old.transform(data['before'][t['path']],t)==data['after'][t['path']],'public component forward mismatch')
        need(old.transform(data['after'][t['path']],t,True)==data['before'][t['path']],'public component inverse mismatch')
    report=api.build(data['before'],data['after'],data['protected_main']);report_raw=encode(report)
    interface={'schema':'dlva-public-owner-context-interface/1','baseline':c['baseline'],'baseline_tree':c['tree'],
        'source_epoch':api.SOURCE_EPOCH,'native_faction_epoch':api.NATIVE_EPOCH,
        'reader':dict(path=API,**pin(path(root,API).read_bytes())),
        'report':dict(path='OWNER-CONTEXT.json',**pin(report_raw)),
        'receiving_readset':c['after'],'protected_main_readset':c['protected_main'],
        'reviewed_source_placements':[{'actor_ref':p['actor_ref'],'region':p['region'],'unit':p['unit'],
            'commander_header_sha256':p['commander_ref']['pin']['sha256'],'record_ref':p['record_ref']}for p in report['placements']],
        'provenance':'Recomputed from the pinned public repository and current bodies; no private producer envelope, field parser, prior review or native approval is imported.'}
    files={'INPUTS.json':path(root,EVIDENCE+'/INPUTS.json').read_bytes(),'OWNER-CONTEXT.json':report_raw,'INTERFACE.json':encode(interface)}
    seal={'schema':'dlva-public-owner-proof-seal/1','files':{n:pin(b)for n,b in files.items()},
        'rebuild_entrypoint':'python -B tools/rebuild_public_owner_proof.py --root . --output-new ABSENT_EXTERNAL_DIRECTORY',
        'source_only':True,'native_qualified':False,'publication_approved':False}
    files['SOURCE-SEAL.json']=encode(seal)
    return files
def write_new(root,output):
    root=Path(root).resolve();output=Path(output).resolve()
    need(not output.exists(),'fresh proof output required')
    need(root not in output.parents and output not in root.parents and root!=output,'proof output must be outside source tree')
    files=build_files(root);output.mkdir(parents=True)
    for n,raw in files.items():
        with (output/n).open('xb')as f:f.write(raw)
        need((output/n).read_bytes()==raw,'public proof readback mismatch')
    return {n:pin(b)for n,b in files.items()}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--output-new',type=Path,required=True);a=p.parse_args()
    try:
        files=write_new(a.root,a.output_new);print(json.dumps({'status':'PASS_PUBLIC_SOURCE_PROOF_ONLY','files':files,'native_tests':'NOT_RUN'}));return 0
    except (ValueError,KeyError,OSError,TypeError)as e:
        print(json.dumps({'status':'REFUSED_PUBLIC_SOURCE_PROOF','reason':str(e),'native_tests':'NOT_RUN'}));return 2
if __name__=='__main__':raise SystemExit(main())
