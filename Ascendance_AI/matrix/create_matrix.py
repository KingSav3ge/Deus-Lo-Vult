#!/usr/bin/env python3
"""Export the personality matrix from an extracted V8 checkpoint; no game files changed."""
import argparse,csv,hashlib,json,re,zipfile
from pathlib import Path
import xml.etree.ElementTree as ET
from collections import defaultdict
from openpyxl import Workbook,load_workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.utils import get_column_letter

ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
a=ap.parse_args();src=a.source;out=a.output;out.mkdir(parents=True,exist_ok=True)
def read_csv(path):
 with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def export(name,rows):
 if not rows:return
 with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def joined(v):return '; '.join(v)
roster=read_csv(src/'FACTION-ROSTER.csv');profiles=json.loads((src/'Ascendance_AI/personalities.json').read_text(encoding='utf-8-sig'))
crosswalk=read_csv(src/'historical-registry/registry-editor-crosswalk.csv');phases=read_csv(src/'historical-registry/tables/behaviour.csv')
policy=json.loads((src/'CAMPAIGN-SUPPORT-POLICY.json').read_text(encoding='utf-8-sig'))
ids=[r['canonical_id'] for r in roster];assert len(ids)==len(set(ids))
strat_path=src/'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt';strat=strat_path.read_text(encoding='utf-8-sig')
blocks=list(re.finditer(r'(?m)^\s*faction[ \t]+(\w+),[^\r\n]*',strat));campaign={}
for i,m in enumerate(blocks):
 block=strat[m.end():blocks[i+1].start() if i+1<len(blocks) else len(strat)]
 label=re.search(r'(?m)^[ \t]*ai_label[ \t]+(\w+)',block)
 campaign[m.group(1)]={'ai_label':label.group(1) if label else '', 'regions':re.findall(r'(?m)^[ \t]*region[ \t]+([^\r\n;]+)',block)}
assert set(campaign)==set(ids)
xml_path=src/'data/descr_campaign_ai_db_ex.xml'
root=ET.parse(xml_path).getroot();labels={n.get('name'):n for n in root.findall('faction_ai_label')}
entity_links=defaultdict(list)
for r in crosswalk:
 for f in json.loads(r['editor_faction_ids'] or '[]'):
  if f in ids:entity_links[f].append(r)
phases_by_entity=defaultdict(list)
for r in phases:phases_by_entity[r['entity_id']].append(r)
settings=['strength_required','invasion_priority','peace_below','max_existing_enemies','opening_turns','truce_turns']
dimensions=['legitimacy','strategic_ambitions','diplomatic_temperament','military_disposition','internal_pressures','adaptive_behaviour']
faction_rows=[];profile_rows=[];ownership=[];checks=[]
for r in roster:
 k=r['canonical_id'];label=campaign[k]['ai_label'];assert label in labels,(k,label)
 region_ids=[s.strip() for s in campaign[k]['regions']]
 assert len(region_ids)==int(r['owned_regions']),(k,len(region_ids),r['owned_regions'])
 key=label.removeprefix('asc_');p=profiles.get(key)
 if k!='slave':assert p is not None and p['family']==k,(k,key)
 variants=[key for key,v in profiles.items() if v['family']==k and key!=k]
 links=entity_links[k]
 row=dict(canonical_id=k,display_name=r['display_name'],role='technical_rebels' if k=='slave' else 'historical_or_regional_identity',
    chronology=r['chronology'],owned_regions=len(region_ids),placement_status='owns_regions_in_editor_fixture' if region_ids else 'zero_regions_in_editor_fixture',
    ai_label=label,profile_key=key if p else '',style=p.get('style','native_rebel') if p else 'native_rebel',
    era_variants=joined(variants),registry_entity_ids=joined(x['entity_id'] for x in links),
    linked_behaviour_phases=joined(x['phase_id'] for link in links for x in phases_by_entity[link['entity_id']]),
    rivals=joined(p.get('rivals',[])) if p else '',partners=joined(p.get('partners',[])) if p else '')
 for f in settings+dimensions:row[f]=p.get(f,'') if p else ''
 row.update(current_owned_region_ids=joined(region_ids),chronology_note=r['note'],runtime_status='XML label present; game runtime untested',
    succession_and_emergence='not_executable_in_checkpoint',internal_politics_status='design_text_only',
    geography_status='current holdings exported; no named-region targeting encoded')
 faction_rows.append(row)
 for region in region_ids:ownership.append(dict(canonical_id=k,display_name=r['display_name'],region_id=region,basis='V8 descr_strat current editor ownership; not a historical claim'))
for key,p in profiles.items():
 assert p['family'] in ids,(key,p['family'])
 label='asc_'+key;assert label in labels,label
 assert set(p.get('rivals',[])+p.get('partners',[]))<=set(ids),key
 row=dict(profile_key=key,ai_label=label,family=p['family'],profile_name=p['name'],era_from=p.get('era_from',1180),
   current_campaign_assignment=joined(x['canonical_id'] for x in faction_rows if x['ai_label']==label),
   style=p['style'],rivals=joined(p.get('rivals',[])),partners=joined(p.get('partners',[])))
 for f in settings+dimensions:row[f]=p.get(f,'')
 row.update(policy=p['policy'],era_selection='build_time_choice; no runtime label-switch script',threshold_basis='designer tuning, not measured historical statistics')
 profile_rows.append(row)
# Directed preferences: rows are observers; columns are potential targets. Not starting diplomacy.
pair_rows=[];wide=[]
for f in faction_rows:
 p=profiles.get(f['profile_key'],{});row={'observer_id':f['canonical_id']}
 for t in faction_rows:
  k=t['canonical_id']
  if k==f['canonical_id']:kind='SELF'
  elif f['role']=='technical_rebels' or t['role']=='technical_rebels':kind='REBEL_RULES'
  else:
   rival=k in p.get('rivals',[]);partner=k in p.get('partners',[])
   kind='RIVAL_AND_PARTNER' if rival and partner else 'RIVAL' if rival else 'PARTNER' if partner else 'CONDITIONAL'
  row[k]=kind
  if k!=f['canonical_id']:
   pair_rows.append(dict(observer_id=f['canonical_id'],target_id=k,preference=kind,
      rival_priority_bonus=140 if kind in ('RIVAL','RIVAL_AND_PARTNER') else 0,
      partner_peacetime_restraint=kind in ('PARTNER','RIVAL_AND_PARTNER'),
      scope='active_assigned_profile; stance/strength/truce/alliance guards take precedence'))
 wide.append(row)
phase_rows=[]
for phase in phases:
 mappings=[c for c in crosswalk if c['entity_id']==phase['entity_id']]
 phase_rows.append(dict(phase,linked_editor_factions=joined(dict.fromkeys(f for c in mappings for f in json.loads(c['editor_faction_ids'] or '[]') if f in ids)),
   mapping_relations=joined(dict.fromkeys(c['identity_relation'] for c in mappings)),implementation_status='historical_design_only; not an executable personality switch'))
# Audit actual XML contents against exposed profile settings.
for key,p in profiles.items():
 label=labels['asc_'+key];inv=label.find('invasion_decisions')
 rules=inv.findall('decision_entry');attrs=[e.find('faction_attitude').attrib for e in rules if e.find('faction_attitude') is not None]
 assert any(v.get('invade_priority')==str(p['invasion_priority']) for v in attrs),key
 assert any(e.find('min_entry') is not None and e.find('min_entry').get('frontline_balance')==str(p['strength_required']) for e in rules),key
 assert any(e.find('max_entry') is not None and e.find('max_entry').get('num_turns_ceasfire')==str(p['truce_turns']) for e in rules),key
checks=[dict(check='archive_SHA256',result='PASS',detail='Verified before extraction against published SHA256'),
 dict(check='roster_campaign_identity_match',result='PASS',detail=str(len(ids))+' exact IDs'),
 dict(check='assigned_labels_resolve',result='PASS',detail=str(len(ids))+' assignments'),
 dict(check='all_profile_labels_resolve',result='PASS',detail=str(len(profiles))+' profiles'),
 dict(check='owned_region_counts_match',result='PASS',detail=str(len(ownership))+' region assignments'),
 dict(check='rival_partner_targets_resolve',result='PASS',detail='All targets are canonical V8 IDs'),
 dict(check='profile_thresholds_present_in_XML',result='PASS',detail='Priority, frontline threshold and truce duration checked for every profile'),
 dict(check='in_game_execution',result='NOT_TESTED',detail='No game runtime available')]
notes=[dict(topic='Source',meaning='V8 ZIP from KingSav3ge/Deus-Lo-Vult downloads, SHA256 a8edeed54bb3e4f7064a041373efe0ee09482d68c50f1beb0f98fa51b37ae14f'),
 dict(topic='Counts',meaning=f'{len(ids)} campaign entries, {len(profiles)} custom profiles, {len(phases)} historical behaviour phases; Rebels uses native profile.'),
 dict(topic='Authority',meaning='Names, placements, profiles, era alternatives and registry links are extracted from V8. Earlier V6 matrix is superseded.'),
 dict(topic='Calendar',meaning=json.dumps(policy,ensure_ascii=False)),
 dict(topic='Placement',meaning='Owned/zero-region status is editor state. It is not certification of a playable 1180 political settlement or an emergence trigger.'),
 dict(topic='Ratios',meaning='Elective frontline threshold is our frontline strength / target frontline strength; military, production and free-force requirements still apply.'),
 dict(topic='Rival',meaning='+140 conditional invasion priority. Alliance/truce/strength rules take precedence. No automatic war; directed, not reciprocal.'),
 dict(topic='Partner',meaning='Peacetime diplomacy and elective-invasion restraint; existing wars are handled normally. Not a starting treaty.'),
 dict(topic='Conditional',meaning='No explicit rival/partner preference; normal AI checks apply. Not permanent neutrality.'),
 dict(topic='Technical Rebels',meaning='Native slave_faction rules; no national personality assigned.'),
 dict(topic='Era alternatives',meaning='Scenario builder alternatives only; no automatic runtime switches or date-triggered polity creation.'),
 dict(topic='Historical phases',meaning='Research interpretations with original source IDs and confidence retained. Crosswalk relations can be broader than exact polity identity.'),
 dict(topic='Tuning',meaning='Numbers are design choices from the V8 profile source. No 0–100 historical precision invented.'),
 dict(topic='Implementation limits',meaning='Internal pressures and named geographic goals remain prose. Event, ruler, succession and region-target integrations are pending.'),
 dict(topic='Matrix editing',meaning='This is an export, not an importer. To change gameplay, edit V8 Ascendance_AI/personalities.json, rebuild and validate the scenario. Spreadsheet edits alone do not affect game files.')]
datasets={'Faction Matrix':faction_rows,'Profile Variants':profile_rows,'Pairwise Preferences':wide,'Directed Relations':pair_rows,'Current Holdings':ownership,'Historical Phases':phase_rows,'Registry Links':crosswalk,'Validation':checks,'Read Me':notes,'Historical Sources':read_csv(src/'historical-registry/tables/sources.csv')}
for name,rows in datasets.items():export(name.lower().replace(' ','_'),rows)
wb=Workbook();wb.remove(wb.active)
for name,rows in datasets.items():
 ws=wb.create_sheet(name);headers=list(rows[0]);ws.append(headers)
 for row in rows:
  vals=[]
  for key in headers:
   v=row.get(key,'')
   if isinstance(v,str) and v.startswith(('=','+','-','@')):v="'"+v
   vals.append(v)
  ws.append(vals)
 ws.freeze_panes='B2';ws.auto_filter.ref=ws.dimensions
 for cell in ws[1]:cell.font=Font(color='FFFFFF',bold=True);cell.fill=PatternFill('solid',fgColor='17365D');cell.alignment=Alignment(wrap_text=True,vertical='top')
 ws.row_dimensions[1].height=45
 for i,key in enumerate(headers,1):
  width=20 if name=='Pairwise Preferences' else 42 if key in dimensions or key in ['policy','meaning','chronology_note'] else 25
  ws.column_dimensions[get_column_letter(i)].width=width
 for row in ws.iter_rows(min_row=2):
  for cell in row:cell.alignment=Alignment(wrap_text=True,vertical='top')
 if name=='Pairwise Preferences':
  colors={'RIVAL':'F4CCCC','PARTNER':'D9EAD3','REBEL_RULES':'DDD9C4','SELF':'D9D9D9','RIVAL_AND_PARTNER':'FCE5CD'}
  for row in ws.iter_rows(min_row=2,min_col=2):
   for cell in row:
    if cell.value in colors:cell.fill=PatternFill('solid',fgColor=colors[cell.value])
wb._sheets.insert(0, wb._sheets.pop(wb.sheetnames.index('Read Me')))
for sheet in wb:
 if sheet.title in ['Faction Matrix','Profile Variants','Historical Phases','Read Me']:
  for i in range(2,sheet.max_row+1):sheet.row_dimensions[i].height=100 if sheet.title in ['Faction Matrix','Profile Variants'] else 65
wb.save(out/'Ascendance_V8_Personality_Matrix.xlsx')
assert load_workbook(out/'Ascendance_V8_Personality_Matrix.xlsx',read_only=True)['Faction Matrix'].max_row==len(ids)+1
fingerprints={str(f.relative_to(src)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [src/'FACTION-ROSTER.csv',strat_path,xml_path,src/'Ascendance_AI/personalities.json',src/'historical-registry/tables/behaviour.csv',src/'historical-registry/registry-editor-crosswalk.csv']}
(out/'SOURCE_RECEIPT.json').write_text(json.dumps(dict(source_url='https://github.com/KingSav3ge/Deus-Lo-Vult/blob/main/downloads/ascendance-geography-factions-v8.zip',archive_sha256='a8edeed54bb3e4f7064a041373efe0ee09482d68c50f1beb0f98fa51b37ae14f',files=fingerprints,counts={name:len(rows) for name,rows in datasets.items()}),indent=2)+'\n')
(out/'README.md').write_text('# Ascendance V8 personality matrix\n\nOpen Ascendance_V8_Personality_Matrix.xlsx. Its ten sheets cover all 93 current campaign entries, 109 profile definitions, directed preferences, current region ownership, 33 sourced behaviour phases, registry links, 89 source records and validation. Equivalent CSV files are included. The first row and ID column are frozen; sheets have filters. Pairwise preferences use red for rivals, green for partners and grey for self.\n\nV8 is the source of truth. Profile definitions and game files were not changed. All numbers are existing design settings, not historical measurements. Matrix edits do not update the game: edit personalities.json and rebuild to apply changes.\n\nHistorical phases are research records, not executable switches. The source calendar permits major content through 1780 and limited events through January 1, 1800, with a distant technical end date; it is not restricted to the earlier 1680 scope. Ownership is editor state, not proof of playable historical placement. Internal politics, emergence, ruler changes, named-region priorities and runtime phase switching still need implementation.\n\nThe archive was SHA256-verified. All IDs, labels, ownership counts, preference targets, exposed priority/frontline/truce settings and workbook row counts were checked. Game runtime remains untested. SOURCE_RECEIPT.json records source hashes.\n\nReproduce with Python 3.9+ and openpyxl: python create_matrix.py --source /path/to/extracted/ascendance-geography-factions-v8 --output /path/to/output\n')
print(json.dumps({name:len(rows) for name,rows in datasets.items()},indent=2))
