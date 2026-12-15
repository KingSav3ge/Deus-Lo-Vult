"""Resolve the single selected authoring profile; never fall back to root data."""
from pathlib import Path,PurePosixPath
import hashlib,json,re,shutil,subprocess,sys,tempfile

ID='dlva-authoring-source36-sync-20261113'
PROFILE='authoring/current-source36'
MANIFEST='reports/source36-sync/AUTHORING-INPUTS.json'
SCENE='data/world/maps/campaign/imperial_campaign/descr_strat.txt'
OWNER60={'schema':'dlva-current-public-owner-context-dispatch/1',
    'baseline':'5f8056a797512476a7f3072f6a153f4356fb8b42',
    'source_epoch':'standard_1180_v2_three_owner_mail_prague_tunis622_kairouan620_context_v1',
    'evidence_directory':'validation/current-source36/owner-context-public-v1'}
OWNER60_RESULT='SOURCE_AND_OWNER_PLACEMENT_CONTEXT_VALID_BETA_HELD'
# Loose root records may live one level down in these folders; their logical name stays the root name.
RELOCATED_ROOT_FOLDERS=('docs/','archive/root-records/')
REGISTRY_LINK_INVERSE='reports/source36-sync/REGISTRY-LINK-IMPORT-INVERSE.json'
REGISTRY_LINK_INVERSE_PIN={'bytes': 7588, 'sha256': 'c3871322beffba7a52add0d1b3d0ae7b7cb7ee1c716f33407131293ca75aab0a'}
REGISTRY_LINK_PROTECTED={'tests/test_registry_import.py','tools/import_registry.py'}

def owner_dispatch(metadata):
    value=metadata.get('owner_context60')
    if value is None:
        require(metadata['native_source_result']=='SOURCE_AND_PLACEMENT_CONTEXT_VALID_BETA_HELD','Missing explicit successor owner dispatch')
    else:
        require(value==OWNER60 and metadata['native_source_result']==OWNER60_RESULT,'Wrong successor owner dispatch/result')
    return value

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
    owner_dispatch(metadata)
    manifest=json.loads((root/MANIFEST).read_bytes());require(manifest['checkpoint_id']==ID,'Mixed source manifest')
    for n in ['CURRENT-BUILD.json','repository-manifest.json','manifest-standalone.json']:
        other=json.loads((root/n).read_bytes());require(other==metadata,'Current metadata disagreement: '+n)
    coord=json.loads((root/'config/dlva-coordination.json').read_bytes())
    require(coord['checkpoint_id']==ID and coord['source_of_truth']=='CURRENT-SOURCE-BASELINE.json','Wrong current source entrypoint')
    return root,metadata,manifest

def resolve(root,logical,record):
    wanted=PROFILE+'/'+logical if logical.startswith('data/') else logical
    stored=record['repository_path']
    moved=('/' not in logical and stored.startswith(RELOCATED_ROOT_FOLDERS)
        and stored.count('/')==stored.startswith('archive/')+1 and PurePosixPath(stored).name==logical)
    require(stored==wanted or moved,'Mixed profile/root source mapping: '+logical)
    raw=path(root,stored).read_bytes()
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

def restore_owner60_before(raw,target):
    """Exact inverse for a labelled temporary predecessor; never an original provider."""
    require(pin(raw)==target['after'],'Wrong successor postimage for predecessor proof')
    delta=0;inverse=[]
    for row in sorted(target['spans'],key=lambda r:r['offset']):
        old,new=bytes.fromhex(row['old_hex']),bytes.fromhex(row['new_hex'])
        at=row['offset']+delta
        require(raw[at:at+len(new)]==new,'Successor inverse atom differs')
        inverse.append((at,new,old));delta+=len(new)-len(old)
    for at,old,new in reversed(inverse):raw=raw[:at]+new+raw[at+len(old):]
    require(pin(raw)==target['before'],'Temporary predecessor inverse differs')
    return raw

def owner60_protected_body(root,name,expected):
    """Return historical proof bytes, accepting only the exact registry-link successor."""
    raw=path(root,name).read_bytes()
    if pin(raw)==expected:return raw
    require(name in REGISTRY_LINK_PROTECTED,'protected current main body changed: '+name)
    receipt=path(root,REGISTRY_LINK_INVERSE).read_bytes()
    require(pin(receipt)==REGISTRY_LINK_INVERSE_PIN,'Registry-link inverse receipt differs')
    record=json.loads(receipt)
    require(record['schema']=='dlva-registry-link-import-owner-proof-inverse/1'
        and set(record['targets'])==REGISTRY_LINK_PROTECTED,'Registry-link inverse scope differs')
    target=record['targets'][name]
    require(target['before']==expected and pin(raw)==target['after'],'Protected registry-link successor differs: '+name)
    return restore_owner60_before(raw,target)

def owner60_fixture(root,view,destination):
    """Build temporary proof views only; frozen old contracts are never repinned."""
    root,metadata,_=load(root);require(owner_dispatch(metadata)==OWNER60,'Successor mode required')
    view=Path(view);destination=Path(destination);require(not destination.exists(),'Fresh owner proof views required')
    c=json.loads((view/'config/1180-owner-context-public-v1.json').read_bytes())
    component=json.loads((view/c['coupled_component']['path']).read_bytes())
    require(pin((view/c['coupled_component']['path']).read_bytes())==c['coupled_component']['pin'],'Owner component proof pin differs')
    require(len(component['targets'])==2 and {t['path'] for t in component['targets']}=={SCENE,'RUNTIME-REGION-CROSSWALK.json'},'Owner inverse target scope differs')
    destination.mkdir();before=destination/'before';shutil.copytree(view,before)
    for t in component['targets']:
        p=before/t['path'];p.write_bytes(restore_owner60_before(p.read_bytes(),t))
    # Preserve the old helper/contract files for explicit refusal tests on this postimage.
    shutil.copytree(view,destination/'after')
    for name,expected in c['protected_main'].items():
        p=destination/'main'/name;p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(owner60_protected_body(root,name,expected))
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
            if owner_dispatch(metadata):
                fixtures=owner60_fixture(root,view,Path(temp)/'owner-proof')
                argv=[sys.executable,'-B',str(view/'tools/review_1180_owner_context60.py'),'--root',str(view),
                    '--predecessor-root',str(fixtures/'before'),'--protected-main-root',str(fixtures/'main'),
                    '--owner-evidence-directory',str(root/OWNER60['evidence_directory']),
                    '--baseline-commit',OWNER60['baseline'],'--owner-source-epoch',OWNER60['source_epoch']]
                expected_result=OWNER60_RESULT
            else:
                argv=[sys.executable,'-B',str(view/'tools/review_1180_faction_acceptance.py'),'--root',str(view),
                    '--baseline-commit',metadata['evidence_reference_commit'],'--prague-source-epoch',metadata['prague_source_epoch'],
                    '--prague-evidence-directory',str(root/metadata['prague_owner_evidence'])]
                expected_result='SOURCE_AND_PLACEMENT_CONTEXT_VALID_BETA_HELD'
            run=subprocess.run(argv,capture_output=True,text=True)
            require(run.returncode==2,'Selected owner consumer failed: '+run.stderr)
            gate=json.loads(run.stdout);require(gate['result']==expected_result,'Owner/source admission broadened')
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
