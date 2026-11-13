"""Verify restored gameplay feature closure on exact selected Plan30 source.

Read-only source validation. Native event delivery, effects, assets and saves
remain unqualified; no native script or engine is executed.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re

import absorb_campaign_features as source
import audit_native_trait_closure as traits
import build_base_mod_systems as base
import restore_dlv_native_features as royal

PLAN_SEAL = '48b6840b48e4fc4caf2e445675f964d1bdf07fedea7a68d569b46cf5732f3682'
GROUPS = {
    'royal_reference_repairs': list(royal.TRIGGER_REFERENCES),
    'family_loyalty': ['Loyalstarta','Rebelstarta'],
    'fortification_loyalty': ['loyalty_check5','loyalty_check6','loyalty_check7'],
    'ai_bonus_cleanup': ['AI_General_Command_Adopted','AI_General_Authority_Adopted'],
    'diplomat_language_practice': ['agent63'],
    'sabotage': ['agents13','agents14','agents17'],
    'siege_engineering': ['battle_been_building_siege_equipment','battle_not_been_building_siege_equipment'],
    'ruler_loyalty_cleanup': ['cleanup_the_king6','cleanup_the_king7','Cleanup_King_ContentGeneral','Cleanup_King_DiscontentGeneral'],
    'education': list(base.EDUCATION),
}
EVENTS = {**{n:'CharacterTurnEnd' for k in ['ai_bonus_cleanup','diplomat_language_practice','ruler_loyalty_cleanup'] for n in GROUPS[k]},
          **{n:'CharacterTurnEnd' for n in GROUPS['family_loyalty']},
          **{n:'CharacterTurnEndInSettlement' for n in GROUPS['fortification_loyalty']},
          **{n:'CharacterTurnStart' for n in GROUPS['siege_engineering']},
          'agents13':'SabotageMission','agents14':'SabotageMission','agents17':'LeaderOrderedSabotage'}
PATHS = ['data/export_descr_character_traits.txt','data/export_descr_ancillaries.txt','data/export_descr_buildings.txt',
         'data/world/maps/campaign/imperial_campaign/campaign_script.txt','data/text/export_VnVs.txt',
         'data/text/english/export_VnVs.txt','data/text/export_ancillaries.txt']


def pin(raw): return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def read(root, relative, expected):
    parts=PurePosixPath(relative)
    if parts.is_absolute() or '..' in parts.parts or '\\' in relative:
        raise ValueError('Unsafe source path')
    path=Path(root)
    if path.is_symlink(): raise ValueError('Source root is a symlink')
    for part in parts.parts:
        path=path/part
        if path.is_symlink(): raise ValueError('Source symlink refused')
    raw=path.read_bytes()
    if pin(raw)!=expected: raise ValueError('Source pin mismatch: '+relative)
    return raw


def audit_payload(data):
    """Literal closure and registration bridge checks, not a game interpreter."""
    edct=source.decode(data[PATHS[0]])[0]; parsed=traits.blocks(edct)
    selected=[n for names in GROUPS.values() for n in names]
    root_text=source.decode(data['data/text/export_VnVs.txt'])[0]
    english_text=source.decode(data['data/text/english/export_VnVs.txt'])[0]
    buildings=source.decode(data['data/export_descr_buildings.txt'])[0]
    for label,localization in [('root',root_text),('english',english_text)]:
        closure=traits.audit(edct,localization,buildings,{'triggers':selected,'traits':[]})
        if not closure['source_reference_closure_verified']:
            raise ValueError(label+' required gameplay dependency missing: '+json.dumps(closure['missing']))
    for name,event in EVENTS.items():
        code=parsed['Trigger'][name]['code']
        actual=re.findall(r'^WhenToTest\s+(\S+)\s*$',code,re.M)
        if actual!=[event]: raise ValueError('Required gameplay event changed: '+name)
    for name,old in royal.TRIGGER_REFERENCES.items():
        refs=royal.REFERENCE.findall(parsed['Trigger'][name]['code'])
        if old in refs or royal.PAIRS[old] not in refs:
            raise ValueError('Required royal reference repair missing: '+name)
    fortification='\n'.join(parsed['Trigger'][n]['code'] for n in GROUPS['fortification_loyalty'])
    refs=set(re.findall(r'\bGovernorBuildingExists\s+(?:[<>=]+\s+)?(\S+)',fortification))
    levels=set()
    for line in buildings.splitlines():
        m=re.fullmatch(r'levels\s+(.+)',source.active_code(line))
        if m:levels.update(m[1].split())
    if refs-levels:raise ValueError('Required fortification building dependency missing')
    code='\n'.join(source.active_code(l) for l in source.decode(data['data/world/maps/campaign/imperial_campaign/campaign_script.txt'])[0].splitlines())
    monitors=re.findall(r'^monitor_event\s+PreFactionTurnStart\s+(not\s+)?FactionIsLocal\s*\n(.*?)^end_monitor',code,re.M|re.S)
    writes={int(bool(neg)):re.findall(r'\bset_event_counter\s+is_the_ai\s+([01])\b',body) for neg,body in monitors}
    if len(monitors)!=2 or writes!={0:['0'],1:['1']}:
        raise ValueError('Required player/AI building-context bridge missing or duplicated')
    references=len(re.findall(r'\bevent_counter\s+is_the_ai\b',buildings))
    if references!=35: raise ValueError('Selected player/AI building consumer set changed')
    retained=base.audit_retained_systems(data[PATHS[0]],data[PATHS[1]],data['data/text/export_VnVs.txt'],
        data['data/text/export_ancillaries.txt'],data[PATHS[2]],{'absorb_campaign_features':source,'audit_native_trait_closure':traits})
    return {'qualification':'literal_source_closure_and_event_declarations_only','native_activation':False,'runtime_tested':False,
            'feature_programs':{k:{n:{'event':re.findall(r'^WhenToTest\s+(\S+)',parsed['Trigger'][n]['code'],re.M),
                'code_sha256':hashlib.sha256(parsed['Trigger'][n]['code'].encode()).hexdigest()} for n in names} for k,names in GROUPS.items()},
            'selected_program_count':len(selected),'trait_definitions':len(parsed['Trait']),'trigger_identities':len(parsed['Trigger']),
            'literal_dependencies':closure,'retained_titles_and_education':retained,
            'fortification_building_levels':sorted(refs),
            'player_ai_context':{'monitors':2,'building_consumers':references,'native_ordering_verified':False}}


def verify(plan_root, provider_roots):
    root=Path(plan_root); seal_raw=(root/'SOURCE-SEAL.json').read_bytes()
    if hashlib.sha256(seal_raw).hexdigest()!=PLAN_SEAL: raise ValueError('Wrong selected source plan')
    seal=json.loads(seal_raw)['files']
    def package(name):return json.loads(read(root,'package/'+name,seal['package/'+name]))
    full=package('PROJECTED-SOURCE25-FILE-MAP.json')['files']
    targets={t['path']:t for t in package('MOD-TARGETS.json')['targets']}
    data={}; consumed={}
    for relative in PATHS:
        expected=full[relative]
        if relative in targets:
            location='package/'+targets[relative]['postimage_source']
            raw=read(root,location,seal[location])
            if pin(raw)!=expected:raise ValueError('Selected full-map/postimage mismatch: '+relative)
            origin=str(root/location)
        else:
            matches=[]
            for provider in provider_roots:
                path=Path(provider)/relative
                if path.is_file() and pin(path.read_bytes())==expected:
                    matches.append((read(provider,relative,expected),str(path)))
            if not matches:raise ValueError('Missing exact unchanged feature provider: '+relative)
            raw,origin=matches[0]
        data[relative]=raw;consumed[relative]={'origin':origin,**pin(raw)}
    result=audit_payload(data)
    result.update(selected_plan_seal_sha256=PLAN_SEAL,inputs=consumed,
                  selected_mod_squirrel_modules=sorted(n for n in full if n.startswith('script/modules/') and n.endswith('.nut')),
                  module_scope='Selected mod image only; outer engine module registry not inferred')
    return result,data


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--plan',type=Path,required=True)
    p.add_argument('--provider',action='append',type=Path,default=[])
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    try:
        if args.output.exists():raise ValueError('Existing report refused')
        result,_=verify(args.plan,args.provider)
        with args.output.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2);f.write('\n')
    except (OSError,ValueError,KeyError) as e:p.exit(2,str(e)+'\n')
    print(json.dumps({'selected_programs':result['selected_program_count'],'closure':True,'native_activation':False}))
