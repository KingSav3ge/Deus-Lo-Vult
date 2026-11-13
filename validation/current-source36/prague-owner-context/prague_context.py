"""Exact Prague source-scene context successor; no native/quality admission."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re

SCENE='data/world/maps/campaign/imperial_campaign/descr_strat.txt'
EDU='data/export_descr_unit.txt'
SM='data/descr_sm_factions.txt'
SOURCE_EPOCH='standard_1180_v2_three_owner_mail_prague_context_v1'
NATIVE_EPOCH='standard_1180_v2'
REGION='Prague_Province'
OWNER='bohemia'
MAIL='DLVA 1180 Mail Spearmen Proxy'
PACKAGE_SEAL='abd7a08e673e288cd7ee2313031bb4e09ea907f8731a4693259c62aae1948335'
PROVIDER_PIN={'bytes':16867,'sha256':'3b1ce7ce023e2a6ff234aee9c4778201b0a098484ef7a56b54cab0419fd37417'}
BEFORE_PIN={'bytes':536088,'sha256':'ad11b1135eb2c13b35e7be75a661d4835beb5dc7ee79f1be4f6cac27d1b0eed2'}
TIER_PIN={'bytes':536086,'sha256':'464145c403335d49fecda0dfa58c658b5384aec3228eb477d66c076670f92c65'}
FINAL_PIN={'bytes':536304,'sha256':'4315f0e9a3292c289f0e7c5e7b001eb4cc9487e956cafdcadb5c0a24e41437d7'}
APPEND=(b'unit\t\tPeasants\t\texp 0 armour 0 weapon_lvl 0\n'*2+
        b'unit\t\tDLVA 1180 Mail Spearmen Proxy\t\texp 0 armour 0 weapon_lvl 0\n'*2)


def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def canonical(x):return (json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def import_file(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def scene_snapshot(raw):
    """Source locators and raw preservation, not historical actor identity joins."""
    fs=list(re.finditer(rb'(?m)^faction[ \t]+([a-z_]+),[^\r\n]*\r?\n',raw))
    factions={};forces={};sites={};units=[];headers=[]
    unit_re=rb'(?m)^unit[ \t]+(.+?)[ \t]+exp[ \t]+(\d+)[ \t]+armour[ \t]+(\d+)[ \t]+weapon_lvl[ \t]+(\d+)[ \t]*\r?\n'
    for i,f in enumerate(fs):
        key=f[1].decode();end=fs[i+1].start() if i+1<len(fs) else len(raw)
        need(key not in factions,'duplicate faction');factions[key]=raw[f.start():end]
        for st in re.finditer(rb'(?m)^settlement(?:[ \t]+castle)?[ \t]*\r?\n',raw[f.end():end]):
            start=f.end()+st.start();op=raw.find(b'{',start,end);need(op>=0,'missing settlement brace')
            depth=0;finish=None
            for j in range(op,end):
                if raw[j]==123:depth+=1
                elif raw[j]==125:
                    depth-=1
                    if depth==0:finish=j+1;break
            need(finish is not None,'unclosed settlement')
            body=raw[start:finish]
            def value(field):
                m=re.search(rb'(?m)^[ \t]*'+field+rb'[ \t]+([^\r\n]+)',body);need(m is not None,'missing settlement field');return m[1].decode().strip()
            region=value(b'region');need(region not in sites,'duplicate settlement region')
            core=re.search(rb'(?m)^[ \t]*type[ \t]+(core_building|core_castle_building)[ \t]+([^\s]+)',body)
            need(core is not None,'missing settlement core')
            sites[region]={'owner':key,'start':start,'end':finish,'raw':body,'level':value(b'level'),'population':int(value(b'population')),
                           'kind':'castle' if b'castle' in st[0] else 'city','core_chain':core[1].decode(),'core_level':core[2].decode()}
        hs=list(re.finditer(rb'(?m)^character[ \t]+[^\r\n]*\r?\n',raw[f.end():end]))
        for hidx,h in enumerate(hs):
            start=f.end()+h.start();stop=f.end()+hs[hidx+1].start() if hidx+1<len(hs) else end
            header=h[0];force_key=(key,header)
            need(force_key not in forces,'ambiguous identical source character headers in faction')
            body=raw[start:stop];headers.append(header)
            xy=re.search(rb'\bx[ \t]+(\d+),[ \t]*y[ \t]+(\d+)',header)
            rows=[]
            for u in re.finditer(unit_re,body):
                need(b'\narmy\n' in body[:u.start()],'unit outside explicit army')
                row={'owner':key,'unit':u[1].decode('latin1'),'experience':int(u[2]),'armour':int(u[3]),'weapon_lvl':int(u[4]),
                     'byte_offset':start+u.start(),'raw':u[0],'commander_header':header}
                rows.append(row);units.append(row)
            need(len(rows)==len(re.findall(rb'(?m)^unit[ \t]+',body)),'unparsed unit source grammar')
            forces[force_key]={'owner':key,'header':header,'start':start,'end':stop,'raw':body,'units':rows,'xy':[int(xy[1]),int(xy[2])] if xy else None}
    need(len(units)==len(re.findall(rb'(?m)^unit[ \t]+',raw)),'unjoined source unit records')
    return {'factions':factions,'forces':forces,'sites':sites,'units':units,'headers':headers,
            'populations':re.findall(rb'(?m)^[ \t]*population[ \t]+[^\r\n]*',raw),
            'treasuries':re.findall(rb'(?m)^denari(?:_kings_purse)?[ \t]+[^\r\n]*',raw)}


def tier_and_append_proof(before,tier,final,crosswalk):
    old=scene_snapshot(before);mid=scene_snapshot(tier);new=scene_snapshot(final)
    site=old['sites'][REGION];need(site['owner']==OWNER and site['kind']=='city','wrong Prague source owner/kind')
    need((site['level'],site['core_chain'],site['core_level'])==('village','core_building','wooden_pallisade'),'wrong Prague tier preimage')
    body=site['raw'];need(body.count(b'level village')==body.count(b'type core_building wooden_pallisade')==1,'ambiguous tier tokens')
    expected=body.replace(b'level village',b'level large_town',1).replace(b'type core_building wooden_pallisade',b'type core_building wooden_wall',1)
    need(tier==before[:site['start']]+expected+before[site['end']:],'tier differs beyond exact two Prague tokens')
    cw=[r for r in crosswalk if r.get('region')==REGION];need(len(cw)==1 and cw[0]['owner']==OWNER,'ambiguous Prague site crosswalk')
    xy=cw[0]['city_game_xy'];candidates=[(k,r) for k,r in mid['forces'].items() if r['owner']==OWNER and r['xy']==xy]
    need(len(candidates)==1,'ambiguous Prague source force at marker');force_key,force=candidates[0]
    need(force['header'].startswith(b'character\tAdolf,') and len(force['units'])==1,'wrong retained Prague force')
    guard=force['units'][0];need(guard['unit']=='NE Bodyguard' and (guard['experience'],guard['armour'],guard['weapon_lvl'])==(1,0,0),'retained guard differs')
    at=guard['byte_offset']+len(guard['raw'])
    need(final==tier[:at]+APPEND+tier[at:],'garrison differs beyond exact four-record append')
    need(old['headers']==mid['headers']==new['headers'] and len(new['headers'])==1616,'original actor headers changed')
    need(set(old['forces'])==set(new['forces']),'source force/header identities changed')
    need(set(old['sites'])==set(new['sites']) and len(new['sites'])==1613,'settlement set changed')
    for key in old['factions']:
        if key!=OWNER:need(old['factions'][key]==new['factions'][key],'other faction bytes changed')
    for key in old['forces']:
        if key!=force_key:need(old['forces'][key]['raw']==new['forces'][key]['raw'],'other source force changed')
    need(old['populations']==new['populations'] and old['treasuries']==new['treasuries'],'population or treasury changed')
    target=new['forces'][force_key]
    need([r['unit'] for r in target['units']]==['NE Bodyguard','Peasants','Peasants',MAIL,MAIL],'Prague force order differs')
    need([r['raw'] for r in old['units']]==[r['raw'] for r in new['units'] if not(at<=r['byte_offset']<at+len(APPEND))],'original unit sequence changed')
    need((len(old['units']),len(new['units']))==(1624,1628),'wrong unit record counts')
    need(new['sites'][REGION]['population']==400,'Prague population differs')
    return old,mid,new,force_key,at


def nominal_row(record,definitions,culture):
    u=definitions[record['unit']];owner=record['owner']
    need(owner in u['ownership'] or culture in u['ownership'],'placed unit not owned by its source faction/culture')
    men=int(u['soldier'].split(',')[1].strip());cost=[int(v.strip()) for v in u['stat_cost'].split(',')]
    return {'nominal_men':men,'replacement_value':cost[1],'nominal_upkeep':cost[2],
            'definition_group':u['definition_group'],'definition_pin':u['definition_pin'],
            'era0_declared_in_EDU':owner in u['era'].get('0',[]) or culture in u['era'].get('0',[]),
            'era_fields_are_campaign_placement_gate':False,'quality_or_native_admission':False}


def apply_component(component,raw,merger):
    need(len(component['targets'])==1,'component target widening')
    t=component['targets'][0];need(t['path']==SCENE and pin(raw)==t['before'],'component scene preimage/sequence mismatch')
    out,_,inverse=merger.merge_spans(raw,[(merger.span(s),component['id']) for s in t['spans']])
    need(pin(out)==t['after'],'component scene postimage mismatch')
    restored,_,_=merger.merge_spans(out,[(merger.span(s),'inverse') for s in inverse])
    need(restored==raw,'component inverse mismatch');return out


def build(repo,package,military_bodies):
    seal_raw=(package/'SOURCE-SEAL.json').read_bytes();need(pin(seal_raw)['sha256']==PACKAGE_SEAL,'Prague seal mismatch')
    seal=json.loads(seal_raw);members={str(p.relative_to(package)):pin(p.read_bytes()) for p in package.rglob('*') if p.is_file()}
    need(set(members)==set(seal['files'])|{'SOURCE-SEAL.json'} and len(members)==45,'Prague member set changed')
    need(all(members[n]==p for n,p in seal['files'].items()),'Prague payload changed')
    request=json.loads((package/'owner-postimages/OWNER-REJOIN-REQUEST.json').read_bytes())
    provraw=(package/'references/ACCEPTED-MILITARY-SOURCE-PROVIDER-MANIFEST.json').read_bytes();need(pin(provraw)==PROVIDER_PIN,'accepted provider manifest mismatch')
    provider=json.loads(provraw)
    prior=repo/'proposals/three-owner-military-successor-evidence-20261113'
    need(pin((prior/'SOURCE-SEAL.json').read_bytes())['sha256']=='b80ac497a3638e9433dff28e207432ab6380373b6897d067a8f1b24e54ef1290','older military seal changed')
    priorseal=json.loads((prior/'SOURCE-SEAL.json').read_bytes())
    for n,p in priorseal['files'].items():need(pin((prior/n).read_bytes())==p,'older military file changed: '+n)
    oldreport=json.loads((prior/'SUCCESSOR-EVIDENCE.json').read_bytes());oldapi=import_file(prior/'successor.py','prague_pinned_military_api')
    need(pin((prior/'SUCCESSOR-EVIDENCE.json').read_bytes())==provider['Assets_evidence']['report_pin'],'provider/report association differs')
    need(provider['actual25_source_inputs']==oldreport['cohort']['after'],'provider cohort differs from older evidence')
    oldreader=repo/'proposals/selected-epoch-military-evidence-20261113/rejoin.py'
    need(pin(oldreader.read_bytes())=={'bytes':24313,'sha256':'f3621757e37dab025e72e528add82474001c9206bf9b9fa28e20b2652e392814'},'pinned field reader differs')
    api=import_file(oldreader,'prague_pinned_native_readers');merger=import_file(repo/'tools/merge_1180_beta_components.py','prague_frozen_merger')
    base={n:(package/'owner-postimages/before'/n).read_bytes() if n==SCENE else (military_bodies/n).read_bytes() for n in provider['actual25_source_inputs']}
    need(len(base)==25 and all(pin(b)==provider['actual25_source_inputs'][n] for n,b in base.items()),'base25 provider bytes mismatch')
    before=base[SCENE];tier=(package/'owner-postimages/after-tier'/SCENE).read_bytes();final=(package/'owner-postimages/after-final'/SCENE).read_bytes()
    need(pin(before)==BEFORE_PIN and pin(tier)==TIER_PIN and pin(final)==FINAL_PIN,'scene stage pin mismatch')
    receiving=dict(base);receiving[SCENE]=final
    need({n:pin(b) for n,b in receiving.items()}==request['new_actual25_readset'],'complete25 request readset mismatch')
    need([n for n in receiving if receiving[n]!=base[n]]==[SCENE],'another military body changed')
    definitions=api.units(base[EDU]);need(len(definitions)==504,'wrong unit definition cohort')
    for n,u in definitions.items():need(u=={k:v for k,v in oldreport['units'][n].items() if k!='all_active_fields'},'fresh definition differs from retained authority')
    actors=api.actors(base[SM]);cat=json.loads(base['config/faction-native-standard-v2.json']);pairs=api.owner_pairs(cat)
    need(set(actors)==set(pairs.values()) and len(actors)==93,'typed actor source set differs')
    old,mid,new,key,at=tier_and_append_proof(before,tier,final,json.loads(base['RUNTIME-REGION-CROSSWALK.json']))
    for row in new['units']:nominal_row(row,definitions,actors[row['owner']]['culture'])
    placements=[]
    force=new['forces'][key]
    for row in force['units']:
        placements.append({'actor_ref':{'type':'native_faction','epoch':NATIVE_EPOCH,'value':OWNER},'region':REGION,
            'commander_ref':{'type':'source_character_header','pin':pin(force['header']),'header':force['header'].decode().rstrip('\r\n'),'historical_person_admission':False},
            'record_ref':{'type':'source_unit_record','scene_sha256':FINAL_PIN['sha256'],'byte_offset':row['byte_offset'],**pin(row['raw'])},
            'unit':row['unit'],'experience':row['experience'],'armour':row['armour'],'weapon_lvl':row['weapon_lvl'],
            'new_record':at<=row['byte_offset']<at+len(APPEND),**nominal_row(row,definitions,actors[OWNER]['culture'])})
    totals={k:sum(r[k] for r in placements) for k in ['nominal_men','replacement_value','nominal_upkeep']};totals['companies']=len(placements)
    need(totals==request['nominal_force']=={'companies':5,'nominal_men':320,'replacement_value':4285,'nominal_upkeep':428},'nominal force accounting differs')
    tc=json.loads((package/'owner-postimages/components/01-TIER-COMPONENT.json').read_bytes());gc=json.loads((package/'owner-postimages/components/02-GARRISON-COMPONENT.json').read_bytes())
    need(apply_component(tc,before,merger)==tier and apply_component(gc,tier,merger)==final,'actual component replay differs')
    refusals={}
    for label,scene in [('tier',tier),('final',final)]:
        data=dict(base);data[SCENE]=scene
        try:oldapi.verify_successor_inputs(oldreport,oldreport['source_epoch'],NATIVE_EPOCH,data)
        except ValueError as e:refusals[label]=str(e)
        else:raise ValueError('older API silently accepted changed scene')
        need(SCENE in refusals[label],'older API refusal was not scene-specific')
    oldapi.verify_successor_inputs(oldreport,oldreport['source_epoch'],NATIVE_EPOCH,base)
    def pubsite(s):return {k:v for k,v in s.items() if k not in ['raw','start','end']}
    return {'schema':'dlva-assets-prague-scene-context/1','status':'EXACT_SOURCE_CONTEXT_VERIFIED_ADMISSION_HELD','source_epoch':SOURCE_EPOCH,'native_faction_epoch':NATIVE_EPOCH,
        'cohort':{n:pin(b) for n,b in receiving.items()},'source_inputs':{'Prague_package_seal_sha256':PACKAGE_SEAL,'accepted_provider_manifest':PROVIDER_PIN,
            'Prague_archive':{'file_name':'Prague-source-context-original.zip','bytes':258141,'sha256':'1baa3c5420d571b50304e1f3849d209735671d70fcabff1b9438f59f8d734183'},
            'old_military_report':provider['Assets_evidence']['report_pin'],'unchanged_other_bodies':24,'full1181_source_tree_or_native_qualification':False},
        'scene_transition':{'before':BEFORE_PIN,'tier_only':TIER_PIN,'final':FINAL_PIN,'tier_changes':[['village','large_town'],['wooden_pallisade','wooden_wall']],
            'tier_scope':'exact two tokens in bohemia/Prague_Province city block','four_record_append':{'tier_byte_offset':at,'bytes':len(APPEND),'pin':pin(APPEND)},
            'ordered_component_replay_and_inverse':True,'Prague_before':pubsite(old['sites'][REGION]),'Prague_final':pubsite(new['sites'][REGION])},
        'preservation':{'factions':93,'other_faction_bodies_byte_exact':92,'character_headers_before_after':[len(old['headers']),len(new['headers'])],
            'header_sequence_pin':pin(canonical([x.hex() for x in old['headers']])),'other_source_forces_byte_exact':1615,
            'original_unit_records_retained':1624,'unit_records_before_after':[1624,1628],'settlement_regions':1613,
            'original_unit_sequence_pin':pin(canonical([r['raw'].hex() for r in old['units']])),'population_lines':len(old['populations']),
            'population_sequence_pin':pin(canonical([x.hex() for x in old['populations']])),'treasury_lines':len(old['treasuries']),
            'treasury_sequence_pin':pin(canonical([x.hex() for x in old['treasuries']])),'all_populations_and_treasuries_unchanged':True,
            'all1628_unit_definition_ownership_joins':True,'unit_definitions_unchanged':504},
        'actor_contexts':{k:{'culture':v['culture'],'religion':v['religion']} for k,v in actors.items()},'units':definitions,
        'Prague_placements':placements,'nominal_force':totals,'owner_reported_existing_wage_base_separate':request['wage_base_separate'],
        'recruitment_context':{'EDB_pin':pin(base['data/export_descr_buildings.txt']),'unchanged_from_military_source':True,
                              'prior_verified_routes':oldreport['EDB_scope']['routes'],'mail_proxy_recruit_lines':0,
                              'prior_evidence_reused_only_by_exact_EDB_byte_identity':True,'conditions_evaluated':False},
        'measured_engine_charge_or_economics':None,'old_API_scene_refusals_preserved':refusals,
        'old_consumer_scene_refusals':'Sealed Integration CLI evidence retained, not rerun or converted into acceptance by this lane.',
        'consumer_request':'Factions derives a distinct changed-scene source contract from all25 pins, explicit source/native epochs and this exact context report. No old evidence repin.',
        'limits':['Definition ownership and observed placement only. Optional EDU era lists are informational, not a campaign placement gate.',
                  'No TRAINED/ELITE/bodyguard quality credit, historical/person admission, recruitment-condition or native approval.',
                  'Large-town/core retention at population400, measured economics, provider precedence/rendering/compiled text/save behavior remain unqualified.',
                  'Karak/Schwerin and all other placements remain held. No runtime/install/publication action or full1181-tree verification.']}


def read_verified_report(path,expected_pin):
    b=path.read_bytes();need(pin(b)==expected_pin,'report pin mismatch');r=json.loads(b)
    need(r['schema']=='dlva-assets-prague-scene-context/1','wrong report schema');return r


def verify_inputs(report,source_epoch,native_faction_epoch,receiving_bytes):
    need(source_epoch==report['source_epoch']==SOURCE_EPOCH,'wrong source context epoch')
    need(native_faction_epoch==report['native_faction_epoch']==NATIVE_EPOCH,'wrong native faction epoch')
    need(set(receiving_bytes)==set(report['cohort']) and len(receiving_bytes)==25,'exact25 readset required')
    for n,p in report['cohort'].items():need(pin(receiving_bytes[n])==p,'mixed or changed source input: '+n)


def definition_query(report,*,source_epoch,native_faction_epoch,receiving_bytes,actor_type,actor_id,unit,purpose):
    verify_inputs(report,source_epoch,native_faction_epoch,receiving_bytes)
    need(actor_type=='native_faction','actor must be typed native_faction')
    need(purpose=='definition_ownership','unsupported admission or eligibility purpose')
    need(actor_id in report['actor_contexts'],'unknown actor; no implicit alias')
    need(unit in report['units'],'unknown definition')
    u=report['units'][unit];culture=report['actor_contexts'][actor_id]['culture']
    need(actor_id in u['ownership'] or culture in u['ownership'],'definition not owned by actor/culture')
    return {'source_epoch':source_epoch,'actor_ref':{'type':'native_faction','epoch':native_faction_epoch,'value':actor_id},
        'unit':unit,'definition_pin':u['definition_pin'],'definition_group':u['definition_group'],
        'ownership_basis':([{'type':'native_faction','value':actor_id}] if actor_id in u['ownership'] else [])+
                          ([{'type':'native_culture','value':culture}] if culture in u['ownership'] else []),
        'era0_declared_in_EDU':actor_id in u['era'].get('0',[]) or culture in u['era'].get('0',[]),
        'era_fields_are_campaign_placement_gate':False,'quality_history_recruitment_native_admission':False}


def placement_query(report,*,source_epoch,native_faction_epoch,receiving_bytes,actor_type,actor_id,region,commander_header_sha256,record_offset,unit,purpose):
    verify_inputs(report,source_epoch,native_faction_epoch,receiving_bytes)
    need(actor_type=='native_faction','actor must be typed native_faction')
    need(purpose=='source_placement','unsupported admission or placement eligibility purpose')
    need(type(record_offset) is int,'source record offset must be an integer locator')
    matches=[r for r in report['Prague_placements'] if r['actor_ref']['value']==actor_id and r['region']==region and r['commander_ref']['pin']['sha256']==commander_header_sha256 and r['record_ref']['byte_offset']==record_offset and r['unit']==unit]
    need(len(matches)==1,'exact source placement locator/context required')
    return dict(matches[0],source_epoch=source_epoch,observed_in_exact_source=True,placement_or_quality_history_recruitment_native_admission=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['repo','package','military-bodies','output-new']:p.add_argument('--'+n,required=True,type=Path)
    a=p.parse_args();r=build(a.repo,a.package,a.military_bodies)
    with a.output_new.open('x') as f:json.dump(r,f,indent=2,ensure_ascii=False);f.write('\n')
    print(json.dumps({'status':r['status'],'source_epoch':r['source_epoch'],'preservation':r['preservation'],'nominal_force':r['nominal_force'],'report_pin':pin(a.output_new.read_bytes())}))


if __name__=='__main__':main()
