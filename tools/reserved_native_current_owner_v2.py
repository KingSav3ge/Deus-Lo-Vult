"""Exact public-to-engine reserved-key source projection; native acceptance held."""
from pathlib import Path
from collections import Counter
import hashlib,importlib.util,json,re,shutil,sys,tempfile

ROOT=Path(__file__).resolve().parents[1]
CONTRACT='config/1180-reserved-native-current-owner-v2.json'
CONTRACT_PIN={'bytes': 80095, 'sha256': 'd3ebde307e5f44cd1caeba4044029dff716f2a8330c9bdef79a9120fd44010aa'}
RESULT='RESERVED_NATIVE_OWNER_CONTEXT_VALID_BETA_HELD'
BASELINE='f21dd08c6cd26425c4db1f2045b8294295611ea6'
TREE='c8beeec52a0460f72e4936fc6be5c7717931750d'
EPOCH='standard_1180_v2_reserved_slave_tunis622_kairouan620_v1'
SCENE='data/world/maps/campaign/imperial_campaign/descr_strat.txt'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def encode(value):return(json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
def unique(raw):
    def pairs(rows):
        out={}
        for k,v in rows:need(k not in out,'duplicate JSON key');out[k]=v
        return out
    return json.loads(raw,object_pairs_hook=pairs)
def checked(root,n,expected):
    root=Path(root).resolve();p=Path(n)
    need(not p.is_absolute()and'..'not in p.parts and'\\'not in n and':'not in n,'unsafe relative source path')
    target=root/n
    for q in[target,*target.parents]:
        need(not q.is_symlink(),'source symlink refused')
        if q==root:break
    need(target.resolve().is_relative_to(root),'source path escape')
    raw=target.read_bytes();need(not raw.startswith(b'version https://git-lfs'),'unresolved source pointer')
    need(pin(raw)==expected,'exact source pin differs: '+n);return raw
def contract(root=ROOT):
    c=unique(checked(root,CONTRACT,CONTRACT_PIN))
    need(c['schema']=='dlva-current-owner-reserved-native-source-contract/2'and c['baseline_commit']==BASELINE and c['baseline_tree']==TREE and c['source_epoch']==EPOCH,'wrong source projection context')
    need(all(v is False for v in c['limits'].values()),'projection authority broadened');return c
def component(root,c):
    t=unique(checked(root,c['component']['path'],c['component']['pin']))
    need(t['schema']=='dlva-reserved-native-source-byte-component/1'and t['baseline_commit']==BASELINE and t['baseline_tree']==TREE and t['source_epoch']==EPOCH,'component context differs')
    need(t['source_only']is True and t['native_qualified']is False and len(t['targets'])==20 and len({x['path']for x in t['targets']})==20,'component target/authority scope')
    need(sum(len(x['spans'])for x in t['targets'])==1747,'component atom count');return t
def protected_main(root,c):
    out={}
    for n,p in c['protected_main'].items():
        logical=n[len('authoring/current-source36/'):]if n.startswith('authoring/current-source36/')else n
        out[n]=pin(checked(root,logical,p))
    return out
def transform(raw,t,inverse=False):
    need(pin(raw)==t['after'if inverse else'before'],'exact component input required')
    cursor=shift=0;spans=[]
    for r in t['spans']:
        at=r['offset'];old,new=bytes.fromhex(r['old_hex']),bytes.fromhex(r['new_hex'])
        need(type(at)is int and at>=cursor,'overlapping component atom');cursor=at+len(old)
        spans.append((at+shift,new,old)if inverse else(at,old,new));shift+=len(new)-len(old)
    out=raw
    for at,old,new in reversed(spans):need(out[at:at+len(old)]==old,'component atom differs');out=out[:at]+new+out[at+len(old):]
    need(pin(out)==t['before'if inverse else'after'],'component output differs');return out
def blocks(raw):
    """Stable field context only; no ordinal or historical-person inference."""
    kind=block=level=None;out={};offset=0
    for line in raw.decode('latin1').splitlines(keepends=True):
        m=re.match(r'^\s*(Trait|Trigger|Ancillary)\s+(\S+)',line)
        if m:kind,block=m.groups();level=None
        m=re.match(r'^\s*Level\s+(\S+)',line)
        if m:level=m[1]
        out.setdefault((kind,block,level),[]).append((offset,line.rstrip('\r\n')));offset+=len(line.encode('latin1'))
    return out
def source_field(raw,offset):
    need(type(offset)is int and 0<=offset<len(raw),'field offset')
    for key,rows in blocks(raw).items():
        for at,line in rows:
            if at<=offset<at+len(line.encode('latin1')):return key,line,offset-at
    raise ValueError('field locator absent')
def prove_typed_repairs(before,after,c,catalogue):
    public={x['native_id']for x in catalogue['factions']};legacy={x['legacy_native_id']:x['native_id']for x in catalogue['factions']}
    need(len(public)==len(legacy)==93,'catalogue identity collision')
    rows=c['typed_repairs'];need(len(rows)==193 and len({(r['path'],r['byte_start'])for r in rows})==193,'typed repair set')
    collisions={tuple(r['locator'][2:])+(r['path'],):r for r in c['collision_witnesses']}
    need(len(collisions)==37,'collision witness scope')
    accepted=[];seen_collisions=set()
    for r in rows:
        raw=before[r['path']];at=r['byte_start'];need(raw[at:at+len(r['old'])]==r['old'].encode(),'typed input atom differs')
        key,line,col=source_field(raw,at);actor=r['actor'];need(actor in public,'unknown public actor')
        status=r['status']
        if status=='STALE_REASSIGNED_KEY_MEMBERSHIP_WOULD_PASS':
            witness=collisions.get(key+(r['path'],));need(witness is not None and witness['public_actor']==actor,'unique published collision witness missing')
            oldline=witness['legacy_line'];token=r['old'].lower();need(token in legacy and legacy[token]==actor,'legacy catalogue projection differs')
            # Non-faction field bytes and complete stable block/level must agree.
            oldtoken=re.search(r'Combat_V_Faction_([A-Za-z_]+)',oldline)
            if oldtoken:need(oldtoken[1].lower()==token,'published effect witness token differs')
            else:need(re.search(r'\b'+re.escape(token)+r'\b',oldline,re.I)is not None,'published condition witness token differs')
            need(line[:col]+line[col+len(r['old']):]==oldline[:col]+oldline[col+len(r['old']):],'stable witness non-token bytes differ')
            seen_collisions.add(key+(r['path'],))
        elif status=='STALE_UNDECLARED_LEGACY_OPERAND':
            token=r['old'].lower();need((legacy.get(token,token))==actor,'undeclared legacy actor mapping differs')
        elif status=='RESERVED_SLAVE_IDENTITY_POLICY_UNRESOLVED':need(actor=='independents'and r['old'].lower()in{'slave','independents'},'reserved actor policy differs')
        else:raise ValueError('unknown typed repair status')
        engine='slave'if actor=='independents'else actor
        effect='Combat_V_Faction_'in line
        expected='_'.join(x.capitalize()for x in engine.split('_'))if effect else engine
        need(r['new']==expected,'field-local spelling differs')
        accepted.append({'path':r['path'],'offset':at,'public_actor':actor,'engine_literal':r['new'],'field_shape':'effect'if effect else'condition','witness':'published_stable_field'if status=='STALE_REASSIGNED_KEY_MEMBERSHIP_WOULD_PASS'else'catalogue_or_reserved_policy'})
    need(len(seen_collisions)==37,'not all collision contexts rejoined')
    for n in ['data/export_descr_character_traits.txt','data/export_descr_ancillaries.txt']:
        ids=lambda b:re.findall(rb'(?m)^\s*(?:Trait|Trigger|Level|Ancillary|AntiTraits|Affects|WhenToTest|Threshold|Description|EffectsDescription)\b[^\r\n]*',b)
        need(ids(before[n])==ids(after[n]),'trait/trigger/level/identity or numeric metadata changed')
        tokens=re.findall(rb'Combat_V_Faction_([A-Za-z_]+)',after[n]);need(all(t.decode().lower()in(public-{'independents'})|{'slave'}for t in tokens),'undeclared faction effect remains')
    return {'typed_fields':len(accepted),'unique_public_collision_joins':37,'field_local_spellings_not_universal_engine_case':True,'records':accepted}
def prove_native(before,after,c,comp,root=ROOT):
    need(set(before)==set(after)=={t['path']for t in comp['targets']},'exact twenty native bodies required')
    for t in comp['targets']:
        need(pin(before[t['path']])==t['before']and pin(after[t['path']])==t['after'],'native target body pin differs')
    catalogue=unique(checked(root,c['catalogue']['path'],c['catalogue']['pin']))
    ordered=[r['native_id']for r in catalogue['factions']];expected=[{'public':p,'engine':'slave'if p=='independents'else p}for p in ordered]
    need(c['ordered_public_to_engine']==expected and len(set(r['engine']for r in expected))==93,'explicit bijective map differs')
    declared=[x.decode()for x in re.findall(rb'(?m)^faction[ \t]+([a-z][a-z0-9_]*)',after['data/descr_sm_factions.txt'])]
    need(declared==[r['engine']for r in expected]and declared.count('slave')==1 and'independents'not in declared,'literal engine reserved slot/order differs')
    mapping={r['public']:r['engine']for r in expected}
    scene_keys=lambda raw:[s.decode()for s in re.findall(rb'(?m)^faction[ \t]+([a-z][a-z0-9_]*)[ \t]*,',raw)]
    old_scene_keys=scene_keys(before[SCENE]);new_scene_keys=scene_keys(after[SCENE])
    need(len(new_scene_keys)==len(set(new_scene_keys))==93 and set(new_scene_keys)==set(declared),'actual engine scene faction set differs')
    need(new_scene_keys==[mapping[s]for s in old_scene_keys],'scene section order or public/engine join differs')
    scene_counts={'character_headers':len(re.findall(rb'(?m)^character[\t ]+',after[SCENE])),
        'unit_records':len(re.findall(rb'(?m)^[\t ]*unit[\t ]+',after[SCENE])),
        'settlements':len(re.findall(rb'(?m)^[\t ]*region[\t ]+',after[SCENE]))}
    need(scene_counts=={'character_headers':1616,'unit_records':1628,'settlements':1613},'actual engine scene counts differ')
    for n in ['data/text/expanded.txt','data/text/english/expanded.txt']:
        def entries(raw):need(raw.startswith(b'\xff\xfe'),'dictionary encoding');return re.findall(r'(?m)^\{([^}\r\n]+)\}([^\r\n]*)',raw[2:].decode('utf-16le'))
        old,new=entries(before[n]),entries(after[n]);wanted=[('SLAVE'if k=='INDEPENDENTS'else'EMT_SLAVE_'+k[len('EMT_INDEPENDENTS_'):]if k.startswith('EMT_INDEPENDENTS_')else k,v)for k,v in old]
        need(new==wanted,'dictionary keys/values/order differ');family=[(k,v)for k,v in new if k=='SLAVE'or k.startswith('EMT_SLAVE_')]
        need(len(family)==34 and len({k for k,v in family})==34 and('SLAVE','Independent Sovereignties')in family,'explicit label lookup missing')
        need({k:v for k,v in Counter(k for k,v in old).items()if v>1}=={k:v for k,v in Counter(k for k,v in new).items()if v>1},'new dictionary collision')
    typed=prove_typed_repairs(before,after,c,catalogue)
    bypath={t['path']:t for t in comp['targets']}
    for n,count,old,new in [('data/unit_models/battle_models.modeldb',720,b'12 independents',b'5 slave'),('data/export_descr_unit.txt',206,b'independents',b'slave')]:
        spans=bypath[n]['spans'];need(len(spans)==count and all(bytes.fromhex(s['old_hex'])==old and bytes.fromhex(s['new_hex'])==new for s in spans),'serialized model/EDU atom shape differs')
    banners=bypath['data/descr_banners_new.xml']['spans'];need(len(banners)==5 and all(bytes.fromhex(s['new_hex'])==b'Slave'for s in banners),'five witnessed banner atoms differ')
    return {'public_actors':93,'engine_slots':93,'literal_reserved_slot':'slave','public_reserved_actor':'independents','display_value':'Independent Sovereignties',
        'typed_repairs':typed,'dictionary_families':[34,34],'BMDB_serialized_selector_atoms':720,'EDU_ownership_or_era_atoms':206,'banner_atoms':5,
        'actual_engine_scene_counts':scene_counts,'scene_header_order_mapped_exact':True,
        'non_target_bytes_preserved_by_exact_inverse':True,'no_scene_placements_stats_tiers_dates_geometry_or_prose_changes':True,'engine_alias_or_case_qualified':False}
def module(root,n,expected,name):
    checked(root,n,expected);s=importlib.util.spec_from_file_location(name,Path(root)/n);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def before_projection(root,destination):
    """Exact native inverse for an explicitly labelled public-owner control."""
    root=Path(root).resolve();destination=Path(destination).resolve();c=contract(root);comp=component(root,c)
    need(not destination.exists()and root not in destination.parents and destination not in root.parents,'fresh disjoint predecessor view required')
    # This is only a named inverse-control readset, never a current-source view.
    # Copy every exact input consumed by the unchanged owner/predecessor guards.
    expected=dict(c['actual_source_inputs'])
    for n,p in c['frozen_predecessor_files'].items():
        need(n not in expected or expected[n]==p,'control readset pin collision');expected[n]=p
    for target in comp['targets']:
        n=target['path'];p=target['after'];need(n not in expected or expected[n]==p,'native control pin collision');expected[n]=p
    for n,p in c['protected_main'].items():
        logical=n[len('authoring/current-source36/'):]if n.startswith('authoring/current-source36/')else n
        need(logical not in expected or expected[logical]==p,'protected control pin collision');expected[logical]=p
    destination.mkdir(parents=True)
    for n,p in expected.items():
        raw=checked(root,n,p);dest=destination/n;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
    for target in comp['targets']:
        p=destination/target['path'];p.write_bytes(transform(checked(root,target['path'],target['after']),target,True))
    for n,p in c['before_source_inputs'].items():checked(destination,n,p)
    return destination

def review(root):
    """Join actual engine literals to the unchanged current-owner public proof."""
    root=Path(root).resolve();c=contract(root);comp=component(root,c)
    for n,p in c['frozen_predecessor_files'].items():checked(root,n,p)
    protected=protected_main(root,c)
    after={t['path']:checked(root,t['path'],t['after'])for t in comp['targets']}
    before={t['path']:transform(after[t['path']],t,True)for t in comp['targets']}
    for t in comp['targets']:need(transform(before[t['path']],t)==after[t['path']],'forward/inverse replay differs')
    for n,p in c['actual_source_inputs'].items():checked(root,n,p)
    old=module(root,'tools/receiver_prague_contract_v3.py',c['frozen_predecessor_files']['tools/receiver_prague_contract_v3.py'],'reserved_owner_old_prague')
    author=module(root,'tools/faction_authoring_v2.py',c['frozen_predecessor_files']['tools/faction_authoring_v2.py'],'reserved_owner_old_authoring')
    owner=module(root,c['published_owner_context']['helper'],c['frozen_predecessor_files'][c['published_owner_context']['helper']],'reserved_owner_frozen_consumer')
    guard_refusals={}
    for name,action in [('selected_public_binding',lambda:author.bind(author.binding(author.AFTER),root)),('legacy_binding',lambda:author.require_legacy_receiver(root))]:
        try:action()
        except ValueError:guard_refusals[name]=True
        else:raise ValueError('historical authoring guard accepted projected tuple: '+name)
    with tempfile.TemporaryDirectory(prefix='dlva-reserved-owner-before-')as tmp:
        d=Path(tmp);prior=before_projection(root,d/'current-owner');original=d/'before-two-city';shutil.copytree(prior,original)
        owner_contract=owner.contract();coupled=unique(checked(prior,owner_contract['coupled_component']['path'],owner_contract['coupled_component']['pin']))
        need(len(coupled['targets'])==2,'two-city predecessor component scope differs')
        for target in coupled['targets']:
            p=original/target['path'];p.write_bytes(transform(p.read_bytes(),target,True))
        protected_root=d/'protected-main'
        for n,p in c['protected_main'].items():
            logical=n[len('authoring/current-source36/'):]if n.startswith('authoring/current-source36/')else n
            q=protected_root/n;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(checked(root,logical,p))
        predecessor=owner.review_root(prior,c['published_owner_context']['baseline'],c['published_owner_context']['source_epoch'],prior/c['published_owner_context']['evidence_directory'],original,protected_root)
        need(predecessor['result']=='SOURCE_AND_OWNER_PLACEMENT_CONTEXT_VALID_BETA_HELD'and predecessor['beta_qualified']is False,'current owner result broadened')
        need(predecessor['predecessor_Prague_result']=='SOURCE_AND_PLACEMENT_CONTEXT_VALID_BETA_HELD','strict original Prague proof lost')
        try:owner.readset(root,owner_contract['actual_source_inputs'])
        except ValueError:owner_refuses=True
        else:raise ValueError('old current-owner exact readset accepted projected tuple')
        try:old.tuple_context(root,c['old_reference_commit'],c['old_Prague_source_epoch'])
        except ValueError:old_refuses=True
        else:raise ValueError('old exact Prague source guard accepted projection')
    proof=prove_native(before,after,c,comp,root)
    return {'schema':'dlva-reserved-native-current-owner-source-review/2','result':RESULT,'source_epoch':EPOCH,'baseline_commit':BASELINE,'baseline_tree':TREE,
        'native_projection':proof,'old_Prague_before_result':predecessor['predecessor_Prague_result'],'old_Prague_projected_tuple_refused':old_refuses,
        'old_owner_before_result':predecessor['result'],'old_owner_projected_tuple_refused':owner_refuses,'current_owner_proof':predecessor,
        'historical_authoring_guard_refusals':guard_refusals,'protected_PR26_bodies':protected,'counts':predecessor['counts'],'targets':20,'byte_operations':1747,
        'source_admitted':False,'beta_qualified':False,'published_two_city_context_retained':True,'new_ownership_changes':False,'native_tests':'NOT_RUN','full_runtime_verified':False}
