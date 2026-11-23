"""Resolve the single selected authoring profile; never fall back to root data."""
from pathlib import Path,PurePosixPath
import hashlib,importlib.util,json,os,re,shutil,subprocess,sys,tempfile

ID='dlva-authoring-source36-sync-20261113'
PROFILE='authoring/current-source36'
MANIFEST='reports/source36-sync/AUTHORING-INPUTS.json'
SCENE='data/world/maps/campaign/imperial_campaign/descr_strat.txt'
OWNER60={'schema':'dlva-current-public-owner-context-dispatch/1',
    'baseline':'5f8056a797512476a7f3072f6a153f4356fb8b42',
    'source_epoch':'standard_1180_v2_three_owner_mail_prague_tunis622_kairouan620_context_v1',
    'evidence_directory':'validation/current-source36/owner-context-public-v1'}
OWNER60_RESULT='SOURCE_AND_OWNER_PLACEMENT_CONTEXT_VALID_BETA_HELD'

PROJECTION={'schema':'dlva-current-reserved-native-owner-dispatch/2',
    'source_epoch':'standard_1180_v2_reserved_slave_tunis622_kairouan620_v1',
    'baseline':'f21dd08c6cd26425c4db1f2045b8294295611ea6',
    'contract':'config/1180-reserved-native-current-owner-v2.json'}
PROJECTION_RESULT='RESERVED_NATIVE_OWNER_CONTEXT_VALID_BETA_HELD'

ALPHA06={'baseline': '7a50fc21cf8b380b25a79ffa12e784ce2d4e4ad1', 'contract': 'CURRENT-ITERATION.json', 'label': 'Alpha 0.6', 'schema': 'dlva-alpha06-source-dispatch/1'}
REVIEW07={'schema': 'dlva-source-review-iteration/1', 'label': 'Alpha 0.7', 'base': '104282c23f50d43f35bf9962264fcb2863e9383c', 'base_tree': '2cf638b429b7390dd2faadab6bb19cd1cb6bbaac', 'index': 'CURRENT-REVIEW-ITERATION.json', 'source_only': True, 'selected_native_epoch': 'Alpha 0.6'}
def review07_dispatch(metadata):
    value=metadata.get('review_iteration')
    require(value is None or value==REVIEW07,'Wrong source review iteration dispatch')
    return value

REVIEW08={'schema': 'dlva-source-review-iteration/2', 'label': 'Alpha 0.8', 'base': '72db2b1d42fb2113d8364f89bd89389d7325e8aa', 'base_tree': '4a6d801637bd3961323cbef44b5e2d145d9fe51c', 'index': 'CURRENT-REVIEW-ITERATION.json', 'source_only': True, 'selected_native_epoch': 'Alpha 0.6'}
REVIEW09={'schema': 'dlva-source-review-iteration/3', 'label': 'Alpha 0.9', 'base': 'e96e82b0108e099df3657edbe6884262c062cf0a', 'base_tree': 'a49255f28b92663b9fbf606d27cf36aa2b9becbb', 'index': 'CURRENT-REVIEW-ITERATION.json', 'source_only': True, 'selected_native_epoch': 'Alpha 0.6'}
REVIEW10={'schema': 'dlva-source-review-iteration/4', 'label': 'Alpha 1.0 candidate', 'base': '2d20676e20f20d507ce82625e42cc7b79613b60a', 'base_tree': '213e8d80dbca9ca111170e2c86c791e9b7d77b31', 'index': 'CURRENT-REVIEW-ITERATION.json', 'source_only': True, 'selected_native_epoch': 'Alpha 0.6'}
def review_iteration_dispatch(metadata):
    value=metadata.get('review_iteration')
    if value is None or value==REVIEW07:return review07_dispatch(metadata)
    require(value in (REVIEW08,REVIEW09,REVIEW10),'Wrong source review iteration successor dispatch')
    return value

def alpha06_dispatch(metadata):
    value=metadata.get('alpha06_integration')
    if value is None:
        require(metadata.get('iteration_label')!='Alpha 0.6','Missing Alpha06 dispatch');return False
    require(value==ALPHA06 and metadata.get('iteration_label')=='Alpha 0.6','Wrong Alpha06 dispatch');return True
def reserved_dispatch(metadata):
    value=metadata.get('reserved_native_projection')
    if value is None:
        require(metadata.get('native_source_result')!=PROJECTION_RESULT,'Missing explicit reserved-native dispatch')
    else:
        require(value==PROJECTION and metadata.get('owner_context60')==OWNER60 and metadata.get('native_source_result')==PROJECTION_RESULT,'Wrong reserved-native dispatch/result')
    return value

def owner_dispatch(metadata):
    value=metadata.get('owner_context60')
    if metadata.get('reserved_native_projection') is not None:
        require(value is not None,'Missing explicit successor owner dispatch');reserved_dispatch(metadata);return value
    reserved_dispatch(metadata)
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
    alpha06=alpha06_dispatch(metadata)
    review07=review_iteration_dispatch(metadata)
    require((root/'CURRENT-REVIEW-ITERATION.json').is_file()==bool(review07),'Missing/mixed review iteration index')
    require((root/'CURRENT-ITERATION.json').is_file()==alpha06,'Missing/mixed current iteration contract')
    manifest=json.loads((root/MANIFEST).read_bytes());require(manifest['checkpoint_id']==ID,'Mixed source manifest')
    for n in ['CURRENT-BUILD.json','repository-manifest.json','manifest-standalone.json']:
        other=json.loads((root/n).read_bytes());require(other==metadata,'Current metadata disagreement: '+n)
    coord=json.loads((root/'config/dlva-coordination.json').read_bytes())
    require(coord['checkpoint_id']==ID and coord['source_of_truth']=='CURRENT-SOURCE-BASELINE.json','Wrong current source entrypoint')
    require(coord.get('alpha06_iteration_source')==('CURRENT-ITERATION.json' if alpha06 else None),'Mixed iteration/source coordination')
    return root,metadata,manifest

def resolve(root,logical,record):
    wanted=PROFILE+'/'+logical if logical.startswith('data/') else logical
    require(record['repository_path']==wanted,'Mixed profile/root source mapping: '+logical)
    raw=path(root,wanted).read_bytes()
    require(not raw.startswith(b'version https://git-lfs.github.com/spec/v1\n'),'Required source body is an unresolved LFS pointer: '+wanted)
    require(pin(raw)=={k:record[k] for k in ['bytes','sha256']},'Current source body mismatch: '+logical)
    return raw

ARTWORK_DESCRIPTOR = 'data/descr_cultures.txt'

# Exact private-source artwork from 4a09d73d0552e8aa9d9a30ae890748247baa4d33.
ARTWORK_DESCRIPTOR_POST = {'bytes': 21842, 'sha256': '63a4e3a1538b1a39d907a0952be3b0eb72ef383cc0690c840ea59f8cef922d84'}
ARTWORK_SIDECARS = {
    'data/ui/mesoamerican/cities/dlva_maya_village.tga': {'bytes': 17348, 'sha256': '9a57dd3bfe1490792c7f43ea481a1fbe7e3bef9c2b84a00e0f701e0e7a7e4a84'},
    'data/ui/middle_eastern/cities/dlva_middle_eastern_large_town.tga': {'bytes': 15906, 'sha256': '3a757ea407595cc1197878318610fba0c2c116826616c91aeee5fa6106989ec0'},
    'data/ui/middle_eastern/cities/dlva_middle_eastern_town.tga': {'bytes': 15371, 'sha256': 'fec7e2479bfc2d0276e44c74e21367240d1f82b2dfbb780308632a6ec49702a8'},
    'data/ui/middle_eastern/cities/dlva_nile_village.tga': {'bytes': 15296, 'sha256': '431acdd583902545dcafe1c350db190c99a6321d97bab7e99f609a2b042e127b'},
    'data/ui/northern_european/cities/dlva_northern_european_city.tga': {'bytes': 15022, 'sha256': 'd785e7c2d102f2e87a7d5d62c2776386c3c58216d9c63e1d3e0b7559a7c6d13d'},
    'data/ui/southern_european/cities/dlva_southern_european_city.tga': {'bytes': 14466, 'sha256': '84da928dd67a15961620eb56dc8c2a68e119cc8505fc4fe353e41d1d628a167e'},
    'data/ui/southern_european/cities/graeco-roman_large_town.tga': {'bytes': 14973, 'sha256': 'c967f80a7e66f2e0e68f6e9d3df7f97352ea1ced694a6d71533653add1ae060c'},
    'data/ui/southern_european/cities/graeco-roman_town.tga': {'bytes': 14547, 'sha256': 'cf96028597637722fcd68cb4242f15ef36627ac2e7c97b52d3d86e61ae9d2ddf'},
    'data/ui/southern_european/cities/graeco-roman_village.tga': {'bytes': 14212, 'sha256': '7ee61bc4197b06f5effd7486d69b1e261b0baf7e457a049d746986b54907a026'},
    'data/ui/unit_info/brittany/ne_bodyguard_info.tga': {'bytes': 213964, 'sha256': '77522683adbb7f2dd34d3b99e12cbe82e2823a2144ccbdfea4669a9592a53bed'},
}
ARTWORK_DESCRIPTOR_ROWS = (
    (44, b'\tcard\t\t\t\tdata/ui/southern_european/cities/graeco-roman_city.tga\r\n', b'\tcard\t\t\t\tdata/ui/southern_european/cities/dlva_southern_european_city.tga\r\n'),
    (124, b'\tcard\t\t\t\tdata/ui/southern_european/cities/graeco-roman_city.tga\r\n', b'\tcard\t\t\t\tdata/ui/northern_european/cities/dlva_northern_european_city.tga\r\n'),
    (174, b'\tcard\t\t\t\tdata/ui/middle_eastern/cities/middle_eastern-egyptian_village.tga\r\n', b'\tcard\t\t\t\tdata/ui/mesoamerican/cities/dlva_maya_village.tga\r\n'),
    (379, b'\tcard\t\t\t\tdata/ui/middle_eastern/cities/middle_eastern-egyptian_village.tga\r\n', b'\tcard\t\t\t\tdata/ui/middle_eastern/cities/dlva_nile_village.tga\r\n'),
    (384, b'\tcard\t\t\t\tdata/ui/middle_eastern/cities/middle_eastern-egyptian_village.tga\r\n', b'\tcard\t\t\t\tdata/ui/middle_eastern/cities/dlva_nile_village.tga\r\n'),
    (389, b'\tcard\t\t\t\tdata/ui/middle_eastern/cities/middle_eastern-egyptian_town.tga\r\n', b'\tcard\t\t\t\tdata/ui/middle_eastern/cities/dlva_middle_eastern_town.tga\r\n'),
    (399, b'\tcard\t\t\t\tdata/ui/middle_eastern/cities/middle_eastern-egyptian_large_town.tga\r\n', b'\tcard\t\t\t\tdata/ui/middle_eastern/cities/dlva_middle_eastern_large_town.tga\r\n'),
)


def historical_culture_descriptor(root, record=None):
    """Validate the exact checkout sidecars and return only the frozen descriptor."""
    if record is None:
        root, _, manifest = load(root)
        record = manifest['files'][ARTWORK_DESCRIPTOR]
    sidecar_paths = [path(root, f'{PROFILE}/{name}') for name in ARTWORK_SIDECARS]
    checkout_sidecars = any(p.exists() for p in sidecar_paths)
    if not checkout_sidecars and (root / '.git').exists():
        tracked = subprocess.run(
            ['git', '-C', str(root), 'ls-tree', '-r', '-z', 'HEAD', '--',
             *(str(p.relative_to(root)) for p in sidecar_paths)],
            capture_output=True, env={**os.environ, 'GIT_NO_LAZY_FETCH': '1'})
        require(tracked.returncode == 0, 'Cannot verify checkout artwork inventory')
        require(not tracked.stdout, 'Missing tracked artwork sidecars')
    if not checkout_sidecars:
        return resolve(root, ARTWORK_DESCRIPTOR, record)

    for name, expected in ARTWORK_SIDECARS.items():
        provider = path(root, f'{PROFILE}/{name}')
        require(provider.is_file(), 'Missing tracked artwork sidecar: ' + name)
        resolve(root, name, {'repository_path': f'{PROFILE}/{name}', **expected})
    after = resolve(root, ARTWORK_DESCRIPTOR, {
        'repository_path': record['repository_path'], **ARTWORK_DESCRIPTOR_POST})
    rows = after.splitlines(keepends=True)
    for number, before_row, after_row in ARTWORK_DESCRIPTOR_ROWS:
        index = number - 1
        require(index < len(rows) and rows[index] == after_row, 'Artwork descriptor row differs')
        rows[index] = before_row
    before = b''.join(rows)
    require(pin(before) == {field: record[field] for field in ('bytes', 'sha256')},
            'Historical artwork descriptor inverse differs')
    return before


def inspect(root):
    root,metadata,manifest=load(root);files=manifest['files'];logical=set(files)
    require(len({n.casefold() for n in logical})==len(logical),'Casefold logical source collision')
    data_names={n for n in files if n.startswith('data/')}
    expected=metadata['active_authoring_data'];require(data_names==set(expected) and len(data_names)==(414 if alpha06_dispatch(metadata) else 412),'Selected authoring data path set differs')
    actual=set()
    for p in path(root,PROFILE+'/data').rglob('*'):
        require(not p.is_symlink(),'Symlink in selected profile')
        if p.is_file():actual.add(p.relative_to(root/PROFILE).as_posix())
    require(actual in (data_names, data_names | ARTWORK_SIDECARS.keys()),
            'Extra/missing/mixed file in selected source profile')
    payload={}
    for n,record in files.items():
        if n == ARTWORK_DESCRIPTOR:
            raw = historical_culture_descriptor(root, record)
        else:
            raw = resolve(root,n,record)
        if n in data_names:require(pin(raw)==expected[n],'Native manifest disagreement: '+n)
        payload[n]=raw
    scene=payload[SCENE]
    counts={'character_headers':len(re.findall(rb'(?m)^character[\t ]+',scene)),
        'unit_records':len(re.findall(rb'(?m)^[\t ]*unit[\t ]+',scene)),
        'settlements':len(re.findall(rb'(?m)^[\t ]*region[\t ]+',scene))}
    require(counts=={'character_headers':1616,'unit_records':1628,'settlements':1613},'Wrong selected scene counts')
    require(b'Manouil Komnenos' not in scene,'Unselected source38 scene mixed into source36')
    target_map=json.loads(payload['reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json'])
    require(len(target_map['targets'])==(40 if alpha06_dispatch(metadata) else 38) and target_map['new_full_runtime_assembled'] is False,'Wrong runtime target-map scope')
    for row in target_map['targets']:
        logical=row['runtime_target_path']
        require(manifest['files'][logical]['repository_path']==row['canonical_authoring_path'] and pin(payload[logical])==row['after'],'Current build target/profile disagreement: '+logical)
    if alpha06_dispatch(metadata):
        spec=importlib.util.spec_from_file_location('selected_alpha06_extension',root/'tools/alpha06_iteration.py');extension=importlib.util.module_from_spec(spec);spec.loader.exec_module(extension)
        extension.review(metadata,manifest,payload,target_map)
    if metadata.get('review_iteration')==REVIEW07:
        review=json.loads(payload['CURRENT-REVIEW-ITERATION.json'])
        require(review['schema']=='dlva-alpha07-combined-evidence-review/1'and review['iteration']=='Alpha 0.7'and review['base_commit']==REVIEW07['base']and review['base_tree']==REVIEW07['base_tree'],'Wrong review index context')
        require(review['source_only']is True and review['selected_native_epoch']=='Alpha 0.6'and review['outcome']=='SOURCE_PREFLIGHT_AND_FIVE_EVIDENCE_RECEIPTS_ONLY'and review['runtime_change_selected']is False and review['publication_authorized']is False and review['alpha08_open']is False,'Review authority broadened')
        require(review['native_binding']==hashlib.sha256(canonical(expected)).hexdigest()and review['provider_map_pin']==pin(payload['reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json']),'Review changed native/provider binding')
        require(set(review['lane_receipts'])=={'Map','Assets','Factions','Campaigns','Systems'},'Incomplete five-lane receipt set')
        for lane,row in review['lane_receipts'].items():
            require(pin(payload[row['path']])==row['pin'],'Review receipt pin differs')
            receipt=json.loads(payload[row['path']])
            require(receipt['lane']==lane and receipt['base_commit']==REVIEW07['base']and receipt['base_tree']==REVIEW07['base_tree']and receipt['selected_outcome']=='EVIDENCE_ONLY_HOLDS_RETAINED'and receipt['source_paths_changed']==[]and receipt['runtime_change_selected']is False and receipt['native_tests']=='NOT_RUN_BY_THIS_ITEM','Review receipt scope/context differs')
    if metadata.get('review_iteration')==REVIEW08:
        spec=importlib.util.spec_from_file_location('selected_alpha08_review',root/'tools/alpha08_review.py')
        extension=importlib.util.module_from_spec(spec);spec.loader.exec_module(extension)
        extension.review(metadata,payload)
    if metadata.get('review_iteration')==REVIEW09:
        spec=importlib.util.spec_from_file_location('selected_alpha09_review',root/'tools/alpha09_review.py')
        extension=importlib.util.module_from_spec(spec);spec.loader.exec_module(extension)
        extension.review(metadata,payload)
    if metadata.get('review_iteration')==REVIEW10:
        spec=importlib.util.spec_from_file_location('selected_alpha10_review',root/'tools/alpha10_review.py')
        extension=importlib.util.module_from_spec(spec);spec.loader.exec_module(extension)
        extension.review(metadata,payload)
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

def reserved_api(root):
    p=path(Path(root).resolve(),'tools/reserved_native_current_owner_v2.py')
    spec=importlib.util.spec_from_file_location('selected_reserved_owner_api',p)
    api=importlib.util.module_from_spec(spec);spec.loader.exec_module(api);return api

def reserved_before_body(root,logical,raw):
    api=reserved_api(root);c=api.contract(root)
    for t in api.component(root,c)['targets']:
        if t['path']==logical:return api.transform(raw,t,True)
    return raw

def reserved_owner_canonical_control(root,view,destination):
    # Finite inverse proof fixture only; never selected source or build input.
    root=Path(root).resolve();view=Path(view).resolve();destination=Path(destination).resolve()
    require(not destination.exists()and root not in destination.parents and destination not in root.parents,'Fresh disjoint owner control required')
    api=reserved_api(root)
    with tempfile.TemporaryDirectory(prefix='dlva-owner-control-')as tmp:
        logical=api.before_projection(view,Path(tmp)/'logical')
        destination.mkdir(parents=True)
        for p in logical.rglob('*'):
            require(not p.is_symlink(),'Owner control symlink refused')
            if p.is_file():
                n=p.relative_to(logical).as_posix();physical=PROFILE+'/'+n if n.startswith('data/')else n
                q=destination/physical;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes())
    return destination

def owner60_fixture(root,view,destination):
    """Build temporary proof views only; frozen old contracts are never repinned."""
    root,metadata,_=load(root);require(owner_dispatch(metadata)==OWNER60,'Successor mode required')
    view=Path(view);destination=Path(destination);require(not destination.exists(),'Fresh owner proof views required')
    if reserved_dispatch(metadata):view=reserved_api(root).before_projection(view,destination.with_name(destination.name+'-namespace-before'))
    c=json.loads((view/'config/1180-owner-context-public-v1.json').read_bytes())
    component=json.loads((view/c['coupled_component']['path']).read_bytes())
    require(pin((view/c['coupled_component']['path']).read_bytes())==c['coupled_component']['pin'],'Owner component proof pin differs')
    require(len(component['targets'])==2 and {t['path'] for t in component['targets']}=={SCENE,'RUNTIME-REGION-CROSSWALK.json'},'Owner inverse target scope differs')
    destination.mkdir();before=destination/'before';shutil.copytree(view,before)
    for t in component['targets']:
        p=before/t['path'];p.write_bytes(restore_owner60_before(p.read_bytes(),t))
    # Preserve the old helper/contract files for explicit refusal tests on this postimage.
    shutil.copytree(view,destination/'after')
    for name in c['protected_main']:
        p=destination/'main'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((root/name).read_bytes())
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
            if reserved_dispatch(metadata):
                gate=reserved_api(root).review(view)
                require(gate['result']==PROJECTION_RESULT and gate['beta_qualified']is False,'Reserved owner source admission broadened')
                argv=None
            elif owner_dispatch(metadata):
                fixtures=owner60_fixture(root,view,Path(temp)/'owner-proof')
                argv=[sys.executable,'-B',str(view/'tools/review_1180_owner_context60.py'),'--root',str(view),
                    '--predecessor-root',str(fixtures/'before'),'--protected-main-root',str(root),
                    '--owner-evidence-directory',str(root/OWNER60['evidence_directory']),
                    '--baseline-commit',OWNER60['baseline'],'--owner-source-epoch',OWNER60['source_epoch']]
                expected_result=OWNER60_RESULT
            else:
                argv=[sys.executable,'-B',str(view/'tools/review_1180_faction_acceptance.py'),'--root',str(view),
                    '--baseline-commit',metadata['evidence_reference_commit'],'--prague-source-epoch',metadata['prague_source_epoch'],
                    '--prague-evidence-directory',str(root/metadata['prague_owner_evidence'])]
                expected_result='SOURCE_AND_PLACEMENT_CONTEXT_VALID_BETA_HELD'
            if argv is not None:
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
        'active_native_authoring_root':PROFILE,'active_data_files':len(metadata['active_authoring_data']),'iteration_label':metadata.get('iteration_label',metadata['checkpoint_id']),'review_iteration_label':(metadata.get('review_iteration')or{}).get('label'),'legacy_root_data_used':False,
        'counts':counts,'owner_gate':gate,'full_runtime_verified':False,'native_qualified':False,'publication_ready':False}
