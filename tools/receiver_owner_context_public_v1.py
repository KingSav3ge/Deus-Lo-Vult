"""Strict public-proof consumer: exact two-site source ownership, beta held."""
from pathlib import Path
import hashlib,importlib.util,json,re,sys

ROOT=Path(__file__).resolve().parents[1]
CONTRACT_PATH='config/1180-owner-context-public-v1.json'
CONTRACT_PIN={'bytes': 29319, 'sha256': '585997967deb0b07851c379c80317185f47c09c6887c65c70f52d6509088ef5f'}
SOURCE_EPOCH='standard_1180_v2_three_owner_mail_prague_tunis622_kairouan620_context_v1'
NATIVE_EPOCH='standard_1180_v2'
BASELINE='5f8056a797512476a7f3072f6a153f4356fb8b42'
TREE='defbe22fb5a6b3ec57efe5a503e67054ce458f40'
SCENE='data/world/maps/campaign/imperial_campaign/descr_strat.txt'
CW='RUNTIME-REGION-CROSSWALK.json'

def need(ok,message):
    if not ok:raise ValueError(message)
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def unique_json(b):
    def pairs(rows):
        out={}
        for k,v in rows:need(k not in out,'duplicate JSON key: '+k);out[k]=v
        return out
    return json.loads(b,object_pairs_hook=pairs)
def checked(root,n,expected):
    root=Path(root).resolve();p=root/n
    need(not Path(n).is_absolute() and '..' not in Path(n).parts and not p.is_symlink() and p.resolve().is_relative_to(root),'unsafe/symlink input: '+n)
    b=p.read_bytes();need(not b.startswith(b'version https://git-lfs'),'LFS pointer is not body: '+n)
    need(pin(b)==expected,'source pin mismatch: '+n);return b
def load_module(root,n,expected,name):
    checked(root,n,expected);spec=importlib.util.spec_from_file_location(name,Path(root)/n);m=importlib.util.module_from_spec(spec)
    prior=sys.dont_write_bytecode;sys.dont_write_bytecode=True
    try:spec.loader.exec_module(m)
    finally:sys.dont_write_bytecode=prior
    return m
def contract():return unique_json(checked(ROOT,CONTRACT_PATH,CONTRACT_PIN))
def exact_readset(data,expected,label):
    need(set(data)==set(expected),label+' exact path set required')
    for n,p in expected.items():need(type(data[n]) is bytes and pin(data[n])==p,label+' mixed/stale input: '+n)
def readset(root,expected):return {n:checked(root,n,p) for n,p in expected.items()}

def validate_relationship(c,i,r):
    need(c['source_reference_commit']==i['baseline']==r['baseline']==BASELINE and c['source_reference_tree']==i['baseline_tree']==r['baseline_tree']==TREE,'baseline/tree context mismatch')
    e=c['epoch_relationship']
    need(e['schema']=='dlva-explicit-owner60-consumer-owner-relationship/1' and e['relationship']=='SAME_EXACT_25_BODY_CONTEXT_NOT_A_NATIVE_NAMESPACE_ALIAS','unreviewed epoch relationship')
    need(e['consumer_source_epoch']==e['owner_source_epoch']=={'type':'source_epoch','value':SOURCE_EPOCH} and c['source_epoch']==i['source_epoch']==r['source_epoch']==SOURCE_EPOCH,'source epoch relationship mismatch')
    need(e['native_faction_epoch']=={'type':'native_faction_epoch','value':NATIVE_EPOCH} and c['native_faction_epoch']==i['native_faction_epoch']==r['native_faction_epoch']==NATIVE_EPOCH,'native epoch mismatch')
    need(e['exact_receiving_readset']==c['actual_source_inputs']==i['receiving_readset']==r['cohort'] and len(r['cohort'])==25,'owner/consumer cohort mismatch')
    need(c['protected_main']==i['protected_main_readset']==r['protected_main'] and len(r['protected_main'])==4,'protected main relationship mismatch')
    need(c['reviewed_source_placements']==i['reviewed_source_placements'] and len(c['reviewed_source_placements'])==7,'placement interface mismatch')
    need(r['ownership_transfers']==c['transfers'] and [x['site_id'] for x in c['transfers']]==[620,622],'transfer scope mismatch')
    need(r['nominal_accounting']==c['nominal_accounting'],'nominal accounting context mismatch')
    need(all(v is False for k,v in c['authority_limits'].items() if type(v) is bool),'authority promoted')
    need(c['authority_limits']['user_opening_reference']=='1180-06-14','opening reference changed')

def evidence(directory,c):
    d=Path(directory).resolve();e=c['public_evidence']
    seal=unique_json(checked(d,e['seal_path'],e['seal_pin']))
    need(seal['files']==e['all_sealed_files'],'owner seal file set changed')
    for n,p in seal['files'].items():checked(d,n,p)
    i=unique_json(checked(d,e['interface_path'],e['interface_pin']))
    need(i['reader']==dict(path=e['api_path'],**e['api_pin']) and i['report']==dict(path=e['report_path'],**e['report_pin']),'owner interface reader/report mismatch')
    api=load_module(ROOT,e['api_path'],e['api_pin'],'pinned_public_owner_context')
    r=api.read_verified_report(d/e['report_path'],e['report_pin']);validate_relationship(c,i,r)
    return api,i,r

def snapshot(raw):
    """Independent consumer parser; preserve bytes and typed owner/header locators."""
    hs=list(re.finditer(rb'(?m)^faction[ \t]+([a-z0-9_]+)[ \t]*,',raw));factions={};sites={};forces={}
    need(len(hs)==93,'faction count')
    prelude=raw[:hs[0].start()]
    for idx,h in enumerate(hs):
        owner=h[1].decode();need(owner not in factions,'duplicate faction');start=h.start();end=hs[idx+1].start() if idx+1<len(hs) else len(raw)
        block=raw[start:end];factions[owner]=block
        for st in re.finditer(rb'(?m)^settlement(?:[ \t]+castle)?[ \t]*\r?\n',block):
            at=st.start();op=block.index(b'{',at);depth=0;finish=None
            for j in range(op,len(block)):
                if block[j]==123:depth+=1
                elif block[j]==125:
                    depth-=1
                    if depth==0:finish=j+1;break
            need(finish is not None,'settlement brace');body=block[at:finish]
            m=re.search(rb'(?m)^\s*region[ \t]+([^\s]+)',body);need(m is not None,'settlement region');name=m[1].decode();need(name not in sites,'duplicate town')
            sites[name]={'owner':owner,'raw':body,'start':start+at}
        chars=list(re.finditer(rb'(?m)^character[ \t]+[^\r\n]*\r?\n',block))
        for j,ch in enumerate(chars):
            stop=chars[j+1].start() if j+1<len(chars) else len(block);body=block[ch.start():stop];key=(owner,ch[0]);need(key not in forces,'duplicate typed source header')
            units=[]
            for u in re.finditer(rb'(?m)^unit[ \t]+(.+?)[ \t]+exp[ \t]+(\d+)[ \t]+armour[ \t]+(\d+)[ \t]+weapon_lvl[ \t]+(\d+)[ \t]*\r?\n',body):
                units.append({'unit':u[1].decode('cp1252'),'experience':int(u[2]),'armour':int(u[3]),'weapon_lvl':int(u[4]),'raw':u[0],'offset':start+ch.start()+u.start()})
            forces[key]={'raw':body,'header':ch[0],'start':start+ch.start(),'units':units}
    return {'prelude':prelude,'factions':factions,'sites':sites,'forces':forces}

def semantic_owner_proof(before,after,cw_before,cw_after,c):
    a,b=snapshot(before),snapshot(after)
    need(a['prelude']==b['prelude'] and list(a['factions'])==list(b['factions']),'selection/header ordering changed')
    need(len(a['sites'])==len(b['sites'])==1613 and len(a['forces'])==len(b['forces'])==1616,'site/actor counts')
    norm_a=dict(a['factions']);norm_b=dict(b['factions']);moved_a=[];moved_b=[];rows=[]
    for t in c['transfers']:
        owner0=t['from_actor'];owner1=t['to_actor']
        need(owner0=={'type':'native_faction','epoch':NATIVE_EPOCH,'value':'independents'} and owner1=={'type':'native_faction','epoch':NATIVE_EPOCH,'value':'almohads'},'transfer native identity changed')
        reg=t['region'];x=a['sites'][reg];y=b['sites'][reg]
        need(x['owner']=='independents' and y['owner']=='almohads' and x['raw']==y['raw'] and pin(x['raw'])==t['town_body_pin'],'wrong town transfer/body')
        h=(t['commander_header']+'\n').encode();ka=('independents',h);kb=('almohads',h)
        need(ka in a['forces'] and kb in b['forces'] and ka not in b['forces'] and kb not in a['forces'],'missing/duplicate typed resident transfer')
        f,g=a['forces'][ka],b['forces'][kb]
        need(f['raw']==g['raw'] and pin(f['raw'])==t['actor_body_pin'] and pin(h)==t['commander_header_pin'],'resident/body/order drift')
        need(len(g['units'])==1 and (g['units'][0]['unit'],g['units'][0]['experience'],g['units'][0]['armour'],g['units'][0]['weapon_lvl'])==('ME Peasants',0,0,0),'ordinary company changed')
        for normalized,owner in [(norm_a,'independents'),(norm_b,'almohads')]:
            for body in (x['raw']+b'\n\n',f['raw']):
                need(normalized[owner].count(body)==1,'ambiguous exact record envelope');normalized[owner]=normalized[owner].replace(body,b'',1)
        moved_a.append(ka);moved_b.append(kb);rows.append({'site_id':t['site_id'],'region':reg,'from':'independents','to':'almohads','header_pin':pin(h),'actor_body_pin':pin(f['raw']),'town_body_pin':pin(x['raw'])})
    need(norm_a==norm_b,'changed bytes outside four moved records')
    need([k for k in a['forces'] if k not in moved_a]==[k for k in b['forces'] if k not in moved_b],'other actor order/owner changed')
    for k,f in a['forces'].items():
        if k not in moved_a:need(f['raw']==b['forces'][k]['raw'],'other actor body changed')
    need(set(a['sites'])==set(b['sites']),'site set changed')
    for reg,x in a['sites'].items():
        y=b['sites'][reg];need(x['raw']==y['raw'],'settlement population/tier/body changed')
        if reg not in {'Kairouan_Province','Tunis_Province'}:need(x['owner']==y['owner'],'widened owner context')
    need([r for r,v in b['sites'].items() if v['owner']=='almohads']==[r for r,v in a['sites'].items() if v['owner']=='almohads']+['Kairouan_Province','Tunis_Province'],'town insertion order changed')
    need([k for k in b['forces'] if k[0]=='almohads']==[k for k in a['forces'] if k[0]=='almohads']+moved_b,'resident insertion order changed')
    for stage,s in [('before',a),('after',b)]:
        for owner,expected in c['expected_owner_counts'][stage].items():
            actual={'settlements':sum(x['owner']==owner for x in s['sites'].values()),'actors':sum(k[0]==owner for k in s['forces']),'units':sum(len(v['units']) for k,v in s['forces'].items() if k[0]==owner)}
            need(actual==expected,'owner counts changed: '+stage+'/'+owner)
        need(sum(len(f['units']) for f in s['forces'].values())==1628,'unit count changed')
    ca,cb=unique_json(cw_before),unique_json(cw_after);need(type(ca) is list and type(cb) is list and len(ca)==len(cb)==1879,'CW shape/count')
    need(len({r['index'] for r in ca})==1879 and len({r['index'] for r in cb})==1879,'duplicate CW identity')
    need([r['index'] for r in ca]==[r['index'] for r in cb],'CW order changed')
    db={r['index']:r for r in cb};changed=[]
    for x in ca:
        expected=dict(x)
        if x['index'] in (620,622):
            t=next(t for t in c['transfers'] if t['site_id']==x['index']);need(x['region']==t['region'] and x['city_game_xy']==t['coordinates'] and x['owner']=='','CW typed site join');expected['owner']='almohads';changed.append(x['index'])
        need(db[x['index']]==expected,'CW widened/non-owner field drift')
    need(changed==[620,622],'CW transfer pair changed')
    return {'exact_two_transfers':rows,'four_record_normalization_exact':True,'other91_faction_blocks_exact':True,'other1614_actors_body_owner_relative_order_exact':True,'all1613_settlement_bodies_exact':True,'other1611_settlement_owners_exact':True,'selection_prelude_and_all_treasuries_exact':True,'town_order':['Kairouan_Province','Tunis_Province'],'resident_order':['Asad','Asbat'],'all1879_CW_rows_checked':True,'CW_only_owner620_622_changed':True},b

def validate_placements(c,i,r,snapshot_after,api,inputs,protected):
    indexed={}
    for (owner,header),force in snapshot_after['forces'].items():
        for u in force['units']:indexed[u['offset']]=(owner,header,u)
    queries=[];seen=set()
    report_rows={x['record_ref']['byte_offset']:x for x in r['placements']}
    need(len(report_rows)==7,'duplicate owner placement locator')
    for row in c['reviewed_source_placements']:
        ref=row['record_ref'];offset=ref['byte_offset'];need(offset not in seen,'duplicate interface locator');seen.add(offset)
        owner,h,u=indexed[offset];item=report_rows[offset]
        need(row['actor_ref']=={'type':'native_faction','epoch':NATIVE_EPOCH,'value':owner} and pin(h)['sha256']==row['commander_header_sha256'] and pin(u['raw'])=={k:ref[k] for k in ['bytes','sha256']} and u['unit']==row['unit'] and ref['scene_sha256']==pin(inputs[SCENE])['sha256'],'actual source owner/header/unit locator mismatch')
        need(item['actor_ref']==row['actor_ref'] and item['record_ref']==ref and item['region']==row['region'] and item['commander_ref']['pin']==pin(h),'owner report placement context mismatch')
        q=api.placement_query(r,source_epoch=SOURCE_EPOCH,native_faction_epoch=NATIVE_EPOCH,receiving_bytes=inputs,protected_main=protected,actor_type='native_faction',actor_id=owner,region=row['region'],commander_header_sha256=pin(h)['sha256'],record_offset=offset,unit=u['unit'],purpose='source_placement')
        need(q['observed_in_exact_source'] is True and q['placement_or_quality_history_recruitment_native_admission'] is False,'placement promoted to admission');queries.append(q)
    need(len(queries)==7,'seven exact placements required');return queries

def review_root(root,baseline,epoch,evidence_directory,predecessor_root,protected_main_root):
    need(baseline==BASELINE,'explicit selected main commit required');need(epoch==SOURCE_EPOCH,'explicit owner context60 source epoch required');c=contract()
    before=readset(predecessor_root,c['before_source_inputs']);inputs=readset(root,c['actual_source_inputs']);protected=readset(protected_main_root,c['protected_main'])
    exact_readset(inputs,c['actual_source_inputs'],'receiving')
    for n,p in c['predecessor']['frozen_files'].items():checked(predecessor_root,n,p)
    old=load_module(predecessor_root,c['predecessor']['helper_path'],c['predecessor']['helper_pin'],'frozen_factions_prague_v3')
    prior=old.review_root(Path(predecessor_root).resolve(),c['predecessor']['reference_commit'],c['predecessor']['source_epoch'],Path(predecessor_root)/c['predecessor']['evidence_directory'])
    need(prior['result']=='SOURCE_AND_PLACEMENT_CONTEXT_VALID_BETA_HELD' and prior['beta_qualified'] is False,'old Prague result not preserved')
    api,i,r=evidence(evidence_directory,c);api.verify_inputs(r,SOURCE_EPOCH,NATIVE_EPOCH,inputs,protected)
    replay=api.build(before,inputs,protected)
    need((json.dumps(replay,indent=2,ensure_ascii=False)+'\n').encode()==checked(evidence_directory,c['public_evidence']['report_path'],c['public_evidence']['report_pin']),'independent owner report replay mismatch')
    need(sorted(n for n in inputs if inputs[n]!=before[n])==sorted([SCENE,CW]),'only scene/CW may change')
    component=unique_json(checked(ROOT,c['coupled_component']['path'],c['coupled_component']['pin']))
    need(component['schema']=='dlva-byte-component/1' and [t['path'] for t in component['targets']]==c['coupled_component']['target_paths'] and [len(t['spans']) for t in component['targets']]==c['coupled_component']['permitted_span_counts'],'coupled component target scope changed')
    for target in component['targets']:
        n=target['path'];need(old.transform(before[n],target)==inputs[n] and old.transform(inputs[n],target,True)==before[n],'in-memory forward/inverse differs')
    proof,snap=semantic_owner_proof(before[SCENE],inputs[SCENE],before[CW],inputs[CW],c)
    oldctx=old.tuple_context(Path(predecessor_root).resolve(),c['predecessor']['reference_commit'],c['predecessor']['source_epoch'])
    ids=set(oldctx['forward'].values());edu=set(r['units']);cw=unique_json(inputs[CW]);mapping=unique_json(inputs['Ascendance_AI/canonical_mapping.json']);profiles=unique_json(inputs['Ascendance_AI/personalities.json'])
    scene,counts=old.inspect_current_scene(inputs[SCENE],ids,oldctx['forward']['slave'],edu,cw,mapping,profiles,inputs['data/descr_campaign_ai_db_ex.xml'])
    need(all(counts[k]==v for k,v in c['expected_counts'].items()),'source counts/selection changed')
    defs=[]
    for actor,context in scene.items():
        for unit in context['starting_unit_counts']:
            q=api.definition_query(r,source_epoch=SOURCE_EPOCH,native_faction_epoch=NATIVE_EPOCH,receiving_bytes=inputs,protected_main=protected,actor_type='native_faction',actor_id=actor,unit=unit,purpose='definition_ownership')
            need(q['actor_ref']=={'type':'native_faction','epoch':NATIVE_EPOCH,'value':actor} and q['quality_history_recruitment_native_admission'] is False and q['era_fields_are_campaign_placement_gate'] is False,'definition scope promoted');defs.append(q)
    placements=validate_placements(c,i,r,snap,api,inputs,protected)
    refusals={}
    for label,raw in [('scene_only',dict(before,**{SCENE:inputs[SCENE]})),('CW_only',dict(before,**{CW:inputs[CW]})),('coupled',inputs)]:
        try:
            prior_api,prior_report,_=old.evidence_context(oldctx,Path(predecessor_root)/c['predecessor']['evidence_directory']);prior_api.verify_inputs(prior_report,c['predecessor']['owner_source_epoch'],NATIVE_EPOCH,raw)
        except ValueError as e:refusals[label]=str(e)
        else:raise ValueError('old API accepted changed owner tuple')
    return {'schema':'dlva-factions-owner-context60-consumer-review/1','result':'SOURCE_AND_OWNER_PLACEMENT_CONTEXT_VALID_BETA_HELD','source_epoch':SOURCE_EPOCH,'public_proof_source_epoch':r['source_epoch'],'native_faction_epoch':NATIVE_EPOCH,'source_reference_commit':baseline,'source_reference_tree':TREE,'epoch_relationship':c['epoch_relationship'],'contract_pin':CONTRACT_PIN,'actual_source_readset':{n:pin(b) for n,b in inputs.items()},'protected_current_main':{n:pin(b) for n,b in protected.items()},'counts':counts,'owner_counts':c['expected_owner_counts'],'consumer_semantic_proof':proof,'predecessor_Prague_result':prior['result'],'predecessor_Prague_strict_scene_proof':prior['scene_proof'],'old_API_refusals':refusals,'old_strict_Prague_proof_refusal':r['old_refusals_preserved']['frozen_strict_Prague_proof_on_union'],'public_report_reproduced_byte_exact':True,'coupled_source_replay_and_inverse_exact':True,'definition_ownership_queries':len(defs),'all1628_starting_units_join_definition_ownership':True,'finite_source_placement_queries':len(placements),'source_placements':placements,'nominal_accounting':r['nominal_accounting'],'source_only_observation_accepted':True,'source_admitted':False,'manifest_reconciled':False,'new_historical_person_or_quality_or_recruitment_admission':False,'other_placements_or_village_commanders_selected':False,'native_or_runtime_or_save_qualified':False,'source49_selected':False,'beta_qualified':False,'source_or_runtime_writes':[],'native_tests':'UNRUN'}
