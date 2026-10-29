"""Structural and decision-order checks; does not emulate the game's campaign engine."""
import json
import re
import tempfile
from pathlib import Path
import xml.etree.ElementTree as ET
from build import build, HERE, FACTION, AI

ORDER={'Allied':0,'Neutral':1,'AtWar':2,'false':0,'true':1}
def value(v):
    if v in ORDER:return ORDER[v]
    try:return float(v)
    except ValueError:return v

def decide(label, state):
    result={}
    for rule in label.find('invasion_decisions').findall('decision_entry'):
        match=True
        for tag,compare in [('min_entry',lambda a,b:a>=b),('max_entry',lambda a,b:a<=b)]:
            bound=rule.find(tag)
            if bound is not None:
                for k,v in bound.attrib.items():
                    actual=state[k]
                    if k=='target_faction':
                        match &= actual==v
                    else:match &= compare(value(actual),value(v))
        if not match:continue
        a=rule.find('faction_attitude').attrib
        for k,v in a.items():
            if k in ('invade_priority','pts_alliance'):result[k]=str(int(result.get(k,'0'))+int(v))
            else:result[k]=v
        if a.get('continue')!='true':return result
    return result

def main():
    profiles=json.loads((HERE/'personalities.json').read_text())
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        fixture=tmp/'fixture.txt'
        fixture.write_bytes(('campaign validation_only\r\nstart_date 1180 summer\r\n'+''.join(
            'faction '+k+', balanced smith\r\nai_label default\r\ndenari 1000\r\n' for k in profiles)+
            'faction slave, balanced smith\r\nai_label slave_faction\r\n').encode())
        out=tmp/'out'
        build(fixture,HERE/'source'/'descr_campaign_ai_db_ex.xml',out)
        root=ET.parse(out/'data'/'descr_campaign_ai_db_ex.xml').getroot()
        assert root.find('use_cheat_overrides').get('bool')=='false'
        labels={e.get('name'):e for e in root.findall('faction_ai_label')}
        assert len(labels)==len(root.findall('faction_ai_label'))
        original=fixture.read_text(); generated=(out/'descr_strat.txt').read_text()
        assert AI.sub('',original)==AI.sub('',generated)
        for label in labels.values():
            for e in label.findall('.//min_entry')+label.findall('.//max_entry'):
                if 'target_faction' in e.attrib:
                    # Original base labels can refer to their native campaign IDs.
                    if label.get('name').startswith('asc_'):
                        assert e.get('target_faction') in set(profiles)|{'slave'}
        base=dict(stance='Neutral',is_protectorate='false',trusted_ally_protectorate='false',
                  has_ceasehostilities='false',num_turns_ceasfire='-1',target_faction='slave',
                  military_balance='2',frontline_balance='3',num_enemies='0',is_neighbour='true',
                  turn_number='50',faction_standing='0',production_balance='2',free_strength_balance='2')
        count=0
        for key in profiles:
            label=labels['asc_'+key]
            for change, expected in [({'stance':'Allied'},'invade_none'),
                  ({'is_protectorate':'true'},'invade_none'),
                  ({'num_turns_ceasfire':'1'},'invade_none'),
                  ({'has_ceasehostilities':'true'},'invade_none'),
                  ({'is_neighbour':'false'},'invade_none'),
                  ({'stance':'AtWar','military_balance':'0.1'},'invade_none'),
                  ({'stance':'AtWar'},'invade_immediate'),({},'invade_buildup')]:
                got=decide(label,base|change)
                assert got['invade']==expected,(key,change,got)
                count+=1
        castile=labels['asc_spain']
        rival=decide(castile,base|{'target_faction':'moors'})
        ordinary=decide(castile,base|{'target_faction':'leon'})
        assert int(rival['invade_priority'])>int(ordinary['invade_priority'])
        assert decide(castile,base|{'target_faction':'aragon'})['want_ally']=='true'
        assert decide(castile,base|{'target_faction':'moors','num_enemies':'2'})['invade']=='invade_none'
        assert decide(castile,base|{'target_faction':'moors','turn_number':'1'})['invade']=='invade_none'
        # Mapping a campaign's legacy ID changes both assignments and rival target resolution.
        fixture.write_text('campaign validation_only\nfaction spain, balanced smith\nai_label default\nfaction milan, sailor smith\nai_label catholic\nfaction slave, balanced smith\nai_label slave_faction\n')
        mapping=tmp/'mapping.json';mapping.write_text('{"milan":"venice"}')
        report=build(fixture,HERE/'source'/'descr_campaign_ai_db_ex.xml',tmp/'mapped',mapping)
        assert report['assignments']['milan']=='asc_venice'
        assert report['unmapped']==[]
        print(f'PASS: {len(profiles)} profiles, {count} decision cases, label resolution, byte-preserving assignment, rival/partner preferences, front limits, opening consolidation, mapping override.')
        print('These checks do not establish engine loading or gameplay balance; perform the documented in-game checks.')

if __name__=='__main__':main()
