"""Validate research life status and stable command/profile joins. Read-only, no actors emitted."""
import argparse,hashlib,json,re
from pathlib import Path

PACKET='historical-registry/research/genealogy-1180-life-admission-v2'
SCENE='profiles/1180-observed/payload/data/world/maps/campaign/imperial_campaign/descr_strat.txt'
POSITIONS={'father','mother','paternal_grandfather','paternal_grandmother','maternal_grandfather','maternal_grandmother'}
ADMITTED_PARENTAGE_ACCESS=frozenset({'relevant_text_read','relevant_pdf_text_read','public_extract_read'})
STATUSES={'LIVING','LIVING_ROLE_SUPPORTED','LIVING_CHILD_ROLE_SUPPORTED','LIVING_JUNIOR_ROLE_SUPPORTED','PHASE_CONDITIONAL','DECEASED_ANCESTOR_ONLY','VITAL_STATUS_NOT_ADMITTED_FROM_READSET'}
class ValidationError(ValueError):pass
def require(ok,message):
 if not ok:raise ValidationError(message)
def unique(rows,key,description):
 result={}
 for row in rows:
  value=row[key];require(value and value not in result,'duplicate or missing '+description);result[value]=row
 return result
def scene_labels(raw):
 text=raw.decode('latin-1')
 require(not raw.startswith(b'version https://git-lfs'),'LFS pointer in current scenario')
 require(re.search(r'(?m)^start_date[ \t]+1180[ \t]+summer\s*$',text),'current scenario is not summer 1180')
 labels={}
 for block in re.split(r'(?m)^faction[ \t]+',text)[1:]:
  key=block.split(',',1)[0].strip();require(key not in labels,'duplicate native command')
  label=re.search(r'(?m)^ai_label[ \t]+([^\s;]+)',block)
  labels[key]=label.group(1) if label else None
 return labels
def validate(data,bindings,mapping,profiles,scene):
 family=data['FAMILIES.json'];life=data['LIFE-STATUS.json'];admission=data['CLASSIFICATION-ADMISSION.json']
 require(family['schema']=='dlva1180-ruler-family-research/1','unsupported family research schema')
 require(family['year']==life['opening_year']==admission['opening_year']==1180 and family['season']==life['season']==admission['season']=='summer','opening context changed')
 people=unique(family['people'],'id','person identity');states=unique(life['people'],'person_id','life-state identity')
 require(people.keys()==states.keys(),'life-state coverage differs from people')
 sources=unique(data['SOURCES.json']['sources']+life['extra_sources'],'id','source ID')
 for pid,p in people.items():
  require(p['vital_dates'] is None and p['age_at_opening'] is None,'research vitals/ages fabricated')
  state=states[pid]
  require(state['opening_life_status'] in STATUSES,'unknown life status')
  require(state['native_actor_materialization'] is False and state['native_age'] is None and state['native_location'] is None,'native materialization or age/location enabled')
  require(all(s in sources for s in state['source_ids']),'life-state cites unknown source')
  if state['opening_life_status']=='DECEASED_ANCESTOR_ONLY':require(state['source_ids'] and state['death_evidence'],'deceased state lacks evidence')
 require(life['native_characters_generated']==life['native_ancestors_spawned']==0,'native character count enabled')
 require(admission['native_activation'] is False and admission['new_native_actors']==0,'admission activates native actors')
 pid=admission['person_id'];require(pid in states,'admitted person absent')
 require(type(admission['death_not_after_year']) is int and admission['death_not_after_year']<1180,'death bound does not precede opening')
 require(admission['source_id'] in states[pid]['source_ids'],'admitted death source not on person')
 require(sources[admission['source_id']]['access']=='relevant_text_read','death evidence not read')
 changes=admission['changes'];require(len(changes)==1 and changes[0]['person_id']==pid,'admission changes unexpected people')
 delta=changes[0];require(delta['after']==states[pid],'admitted person postimage differs')
 changed={k for k in delta['before'].keys()|delta['after'].keys() if delta['before'].get(k)!=delta['after'].get(k)}
 require(changed<=set(admission['allowed_changed_person_fields']) and changed=={'opening_life_status','source_ids','basis','death_evidence'},'nonclassification fields changed')
 require(delta['before']['opening_life_status']=='VITAL_STATUS_NOT_ADMITTED_FROM_READSET' and states[pid]['opening_life_status']=='DECEASED_ANCESTOR_ONLY','unexpected life-state admission')
 unknown={pid for pid,s in states.items() if s['opening_life_status']=='VITAL_STATUS_NOT_ADMITTED_FROM_READSET'}
 require(unknown==set(admission['unresolved_person_ids']),'unknown status defaulted or silently resolved')
 bound=unique(bindings['items'],'value','readable binding');native=scene_labels(scene);cases=unique(family['families'],'id','family case');refs=set();expected_edges=set()
 for case in cases.values():
  require(case['campaign_year']==1180 and case['season']=='summer' and case['exact_opening_date'] is None,'family case retimed')
  require(case['ruler']['native_leader_selected'] is False,'historical role selected as native leader')
  child=case['ruler']['person_id'];require(child in people,'missing ruler identity')
  require(set(case['ancestor_positions'])==POSITIONS,'incomplete six-position ancestry')
  require(bool(case['native_actor_refs']),'case has no command context')
  for key in case['native_actor_refs']:
   require(key in bound and key in mapping and key in native,'unbound command context: '+key)
   profile=mapping[key];require(profile in profiles,'missing personality profile')
   require(native[key]=='asc_'+profile,'native AI/profile binding differs: '+key);refs.add(key)
  pos=case['ancestor_positions']
  for link in pos.values():
   require(link['status']=='source_supported' and link['person_id'] in people and link['source_ids'],'unresolved ancestry in complete subset')
   require(all(s in sources and sources[s]['access'] in ADMITTED_PARENTAGE_ACCESS for s in link['source_ids']),'unsupported ancestry source access')
  expected_edges.update([(child,'father',pos['father']['person_id']),(child,'mother',pos['mother']['person_id']),
   (pos['father']['person_id'],'father',pos['paternal_grandfather']['person_id']),(pos['father']['person_id'],'mother',pos['paternal_grandmother']['person_id']),
   (pos['mother']['person_id'],'father',pos['maternal_grandfather']['person_id']),(pos['mother']['person_id'],'mother',pos['maternal_grandmother']['person_id'])])
 edges=data['PARENTAGE-EDGES.json'];parent={};adj={};actual=set()
 for e in edges:
  c,p,role=e['child_id'],e['parent_id'],e['relationship']
  require(c in people and p in people and c!=p and role in {'father','mother'},'dangling/self/unsupported parent edge')
  citations=e.get('source_ids')
  require(e['status']=='source_supported' and isinstance(citations,list) and bool(citations),'parent edge requires nonempty citation IDs')
  require(all(isinstance(s,str) and s in sources for s in citations),'parent edge cites unknown source')
  require(any(sources[s].get('access') in ADMITTED_PARENTAGE_ACCESS for s in citations),'unsupported parent edge source access')
  require((c,role) not in parent or parent[(c,role)]==p,'conflicting parents')
  triple=(c,role,p);require(triple not in actual,'duplicate parent edge');actual.add(triple);parent[(c,role)]=p;adj.setdefault(c,[]).append(p)
 require(actual==expected_edges,'parent graph differs from complete cases')
 done=set()
 def visit(n,stack):
  require(n not in stack,'parentage cycle')
  if n in done:return
  for p in adj.get(n,[]):visit(p,stack|{n})
  done.add(n)
 for n in people:visit(n,set())
 for relationship in family['relationships']:
  require(not (relationship['type']=='marriage' and {relationship['a'],relationship['b']}=={'geoffrey_henry_son','constance_brittany'}),'1181 marriage backdated')
 return {'result':'PASS_OFFLINE_RESEARCH_ONLY','cases':len(cases),'people':len(people),'parent_edges':len(edges),'command_contexts':sorted(refs),
  'deceased_ancestors':sum(s['opening_life_status']=='DECEASED_ANCESTOR_ONLY' for s in states.values()),'unresolved_life_status':sorted(unknown),
  'native_characters_generated':0,'native_observed_by_this_tool':False,'external_editor_changed':False}
def read_bundle(root):
 packet=root/PACKET;manifest=json.loads((packet/'CHECKSUMS.json').read_bytes());data={}
 for name,expected in manifest['files'].items():
  require(Path(name).name==name and name.endswith('.json'),'unsafe packet manifest path')
  raw=(packet/name).read_bytes();require(len(raw)==expected['bytes'] and hashlib.sha256(raw).hexdigest()==expected['sha256'],'packet fingerprint mismatch: '+name);data[name]=json.loads(raw)
 return data,json.loads((root/'development/faction-readable-display-v1/EDITOR-DISPLAY-BINDINGS.json').read_bytes()),json.loads((root/'Ascendance_AI/canonical_mapping.json').read_bytes()),json.loads((root/'Ascendance_AI/personalities.json').read_bytes()),(root/SCENE).read_bytes()
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);args=p.parse_args()
 try:result=validate(*read_bundle(args.root))
 except (ValueError,KeyError,OSError,TypeError) as e:p.exit(1,'FAIL: '+str(e)+'\n')
 print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
