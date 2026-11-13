"""Resolve the single selected authoring profile; never fall back to root data."""
from pathlib import Path,PurePosixPath
import hashlib,json,re,shutil,subprocess,sys,tempfile

ID='dlva-authoring-source36-sync-20261113'
PROFILE='authoring/current-source36'
MANIFEST='reports/source36-sync/AUTHORING-INPUTS.json'
SCENE='data/world/maps/campaign/imperial_campaign/descr_strat.txt'

def require(ok,why):
    if not ok:raise ValueError(why)
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def path(root,name):
    p=PurePosixPath(name);require(not p.is_absolute() and '..' not in p.parts and '\\' not in name,'Unsafe source path')
    target=root/str(p)
    for parent in [target,*target.parents]:
        require(not parent.is_symlink(),'Source symlink refused')
        if parent==root:break
    return target

def load(root):
    root=Path(root).resolve();metadata=json.loads((root/'CURRENT-SOURCE-BASELINE.json').read_bytes())
    require(metadata['schema']=='dlva-canonical-authoring-source/1' and metadata['checkpoint_id']==ID,'Wrong current source checkpoint')
    require(metadata['active_native_authoring_root']==PROFILE,'Wrong or missing selected source profile')
    require(metadata['native_qualified'] is False and metadata['full_native_input_tree'] is False,'Source qualification broadened')
    manifest=json.loads((root/MANIFEST).read_bytes());require(manifest['checkpoint_id']==ID,'Mixed source manifest')
    for n in ['CURRENT-BUILD.json','repository-manifest.json','manifest-standalone.json']:
        other=json.loads((root/n).read_bytes());require(other==metadata,'Current metadata disagreement: '+n)
    coord=json.loads((root/'config/dlva-coordination.json').read_bytes())
    require(coord['checkpoint_id']==ID and coord['source_of_truth']=='CURRENT-SOURCE-BASELINE.json','Wrong current source entrypoint')
    return root,metadata,manifest

def resolve(root,logical,record):
    wanted=PROFILE+'/'+logical if logical.startswith('data/') else logical
    require(record['repository_path']==wanted,'Mixed profile/root source mapping: '+logical)
    raw=path(root,wanted).read_bytes()
    require(not raw.startswith(b'version https://git-lfs.github.com/spec/v1\n'),'Required source body is an unresolved LFS pointer: '+wanted)
    require(pin(raw)=={k:record[k] for k in ['bytes','sha256']},'Current source body mismatch: '+logical)
    return raw

def inspect(root):
    root,metadata,manifest=load(root);files=manifest['files'];logical=set(files)
    require(len({n.casefold() for n in logical})==len(logical),'Casefold logical source collision')
    data_names={n for n in files if n.startswith('data/')}
    expected=metadata['active_authoring_data'];require(data_names==set(expected) and len(data_names)==412,'Selected authoring data path set differs')
    actual=set()
    for p in path(root,PROFILE+'/data').rglob('*'):
        require(not p.is_symlink(),'Symlink in selected profile')
        if p.is_file():actual.add(p.relative_to(root/PROFILE).as_posix())
    require(actual==data_names,'Extra/missing/mixed file in selected source profile')
    payload={}
    for n,record in files.items():
        raw=resolve(root,n,record)
        if n in data_names:require(pin(raw)==expected[n],'Native manifest disagreement: '+n)
        payload[n]=raw
    scene=payload[SCENE]
    counts={'character_headers':len(re.findall(rb'(?m)^character[\t ]+',scene)),
        'unit_records':len(re.findall(rb'(?m)^[\t ]*unit[\t ]+',scene)),
        'settlements':len(re.findall(rb'(?m)^[\t ]*region[\t ]+',scene))}
    require(counts=={'character_headers':1616,'unit_records':1628,'settlements':1613},'Wrong selected scene counts')
    require(b'Manouil Komnenos' not in scene,'Unselected source38 scene mixed into source36')
    target_map=json.loads(payload['reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json'])
    require(len(target_map['targets'])==38 and target_map['new_full_runtime_assembled'] is False,'Wrong runtime target-map scope')
    for row in target_map['targets']:
        logical=row['runtime_target_path']
        require(manifest['files'][logical]['repository_path']==row['canonical_authoring_path'] and pin(payload[logical])==row['after'],'Current build target/profile disagreement: '+logical)
    return metadata,manifest,payload,counts

def materialize_view(root,destination):
    """A temporary logical view for existing pure-source consumers, never runtime."""
    metadata,manifest,payload,counts=inspect(root);destination=Path(destination)
    require(not destination.exists(),'Fresh logical source view required')
    destination.mkdir(parents=True)
    for n,raw in payload.items():
        target=destination/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
    return destination

def verify(root,owner=True):
    root=Path(root).resolve();metadata,manifest,payload,counts=inspect(root)
    expected=json.loads((root/'PACKAGE-CONTENTS.json').read_bytes())
    require(expected['schema']=='dlva-selected-authoring-package/1' and expected['checkpoint_id']==ID,'Wrong source package manifest')
    require(expected['files']=={n:pin(b) for n,b in payload.items()},'Authoring package inventory differs')
    gate=None
    if owner:
        with tempfile.TemporaryDirectory(prefix='dlva-current-source-') as temp:
            view=materialize_view(root,Path(temp)/'view')
            argv=[sys.executable,'-B',str(view/'tools/review_1180_faction_acceptance.py'),'--root',str(view),
                '--baseline-commit',metadata['evidence_reference_commit'],'--prague-source-epoch',metadata['prague_source_epoch'],
                '--prague-evidence-directory',str(root/metadata['prague_owner_evidence'])]
            run=subprocess.run(argv,capture_output=True,text=True)
            require(run.returncode==2,'Selected owner consumer failed: '+run.stderr)
            gate=json.loads(run.stdout);require(gate['result']=='SOURCE_AND_PLACEMENT_CONTEXT_VALID_BETA_HELD','Owner/source admission broadened')
    head=None
    if (root/'.git').exists():
        try:head=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True,stderr=subprocess.DEVNULL).strip()
        except subprocess.CalledProcessError:pass
    return {'status':'PASS_SELECTED_AUTHORING_SOURCE_ONLY','checkpoint_id':ID,'actual_git_head':head,
        'evidence_reference_commit':metadata['evidence_reference_commit'],'logical_source_files':len(payload),
        'logical_source_bytes':sum(len(b) for b in payload.values()),'input_manifest_sha256':pin((root/MANIFEST).read_bytes())['sha256'],
        'logical_body_binding_sha256':hashlib.sha256(canonical({n:pin(b) for n,b in payload.items()})).hexdigest(),
        'active_native_authoring_root':PROFILE,'active_data_files':412,'legacy_root_data_used':False,
        'counts':counts,'owner_gate':gate,'full_runtime_verified':False,'native_qualified':False,'publication_ready':False}
