#!/usr/bin/env python3
"""Export a personality matrix with receipts from current source or a V8 reference."""
import argparse,csv,hashlib,json,re,zipfile,subprocess
from pathlib import Path
import xml.etree.ElementTree as ET
from collections import defaultdict
from openpyxl import Workbook,load_workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.utils import get_column_letter

ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
a=ap.parse_args();src=a.source;out=a.output;out.mkdir(parents=True,exist_ok=True)
current = (src/'CURRENT-BUILD.json').is_file()
workbook_name = 'Ascendance_Current_Personality_Matrix.xlsx' if current else 'Ascendance_V8_Personality_Matrix.xlsx'
baseline = None
if current:
 baseline = subprocess.check_output(['git','-C',str(src),'rev-parse','HEAD'],text=True).strip()
source_name = 'current checkout' if current else 'V8 reference'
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
assert len(labels)==len(root.findall('faction_ai_label')), 'Duplicate XML labels'
if current:
 region_rows=json.loads((src/'CURRENT-REGION-CROSSWALK.json').read_text(encoding='utf-8-sig'))
 regions={r['region']:r for r in region_rows}
 assert len(regions)==len(region_rows), 'Duplicate crosswalk regions'
 assigned={}
 for actor,entry in campaign.items():
  for region in entry['regions']:
   region=region.strip()
   assert region not in assigned, ('Duplicate holding',region)
   assert region in regions and regions[region]['active'], ('Missing/inactive holding',region)
   assert regions[region]['owner']==actor, ('Crosswalk owner mismatch',region,actor)
   assigned[region]=actor
 assert {r['region']:r['owner'] for r in region_rows if r.get('owner')}==assigned, 'Crosswalk holdings differ'
 mapping=json.loads((src/'Ascendance_AI/canonical_mapping.json').read_text(encoding='utf-8-sig'))
 assert set(mapping)==set(ids)-{'slave'}, 'Canonical mapping coverage differs'
 for actor,key in mapping.items():
  assert key in profiles and profiles[key]['family']==actor, ('Canonical identity mismatch',actor,key)
 assert (src/'Ascendance_AI/data/descr_campaign_ai_db_ex.xml').read_bytes()==xml_path.read_bytes(), 'Pack/active XML differ'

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
 for region in region_ids:ownership.append(dict(canonical_id=k,display_name=r['display_name'],region_id=region,basis=source_name+' descr_strat editor ownership; not a historical claim'))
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
checks=[dict(check='source_identity',result='RECORDED',detail=source_name+'; input hashes in SOURCE_RECEIPT.json'),
 dict(check='roster_campaign_identity_match',result='PASS',detail=str(len(ids))+' exact IDs'),
 dict(check='assigned_labels_resolve',result='PASS',detail=str(len(ids))+' assignments'),
 dict(check='all_profile_labels_resolve',result='PASS',detail=str(len(profiles))+' profiles'),
 dict(check='owned_region_counts_match',result='PASS',detail=str(len(ownership))+' region assignments'),
 dict(check='rival_partner_targets_resolve',result='PASS',detail='All targets are canonical source IDs'),
 dict(check='profile_thresholds_present_in_XML',result='PASS',detail='Priority, frontline threshold and truce duration checked for every profile'),
 dict(check='in_game_execution',result='NOT_TESTED',detail='No game runtime available')]
if current:
 checks.extend([dict(check='current_region_crosswalk',result='PASS',detail='Unique active holdings and exact owner agreement'),dict(check='canonical_mapping',result='PASS',detail='All non-rebel actors resolve to their canonical profile family'),dict(check='pack_active_XML_match',result='PASS',detail='Exact byte match')])
notes=[dict(topic='Source',meaning=source_name+'; baseline '+str(baseline)+'; see SOURCE_RECEIPT.json'),
 dict(topic='Counts',meaning=f'{len(ids)} campaign entries, {len(profiles)} custom profiles, {len(phases)} historical behaviour phases; Rebels uses native profile.'),
 dict(topic='Authority',meaning='Names, placements, profiles, era alternatives and registry links are extracted from the recorded source. Older matrices are reference only.'),
 dict(topic='Calendar',meaning=json.dumps(policy,ensure_ascii=False)),
 dict(topic='Placement',meaning='Owned/zero-region status is editor state. It is not certification of a playable 1180 political settlement or an emergence trigger.'),
 dict(topic='Ratios',meaning='Elective frontline threshold is our frontline strength / target frontline strength; military, production and free-force requirements still apply.'),
 dict(topic='Rival',meaning='+140 conditional invasion priority. Alliance/truce/strength rules take precedence. No automatic war; directed, not reciprocal.'),
 dict(topic='Partner',meaning='Peacetime diplomacy and elective-invasion restraint; existing wars are handled normally. Not a starting treaty.'),
 dict(topic='Conditional',meaning='No explicit rival/partner preference; normal AI checks apply. Not permanent neutrality.'),
 dict(topic='Technical Rebels',meaning='Native slave_faction rules; no national personality assigned.'),
 dict(topic='Era alternatives',meaning='Scenario builder alternatives only; no automatic runtime switches or date-triggered polity creation.'),
 dict(topic='Historical phases',meaning='Research interpretations with original source IDs and confidence retained. Crosswalk relations can be broader than exact polity identity.'),
 dict(topic='Tuning',meaning='Numbers are design choices from the recorded profile source. No 0–100 historical precision invented.'),
 dict(topic='Implementation limits',meaning='Internal pressures and named geographic goals remain prose. Event, ruler, succession and region-target integrations are pending.'),
 dict(topic='Matrix editing',meaning='This is an export, not an importer. To change gameplay, edit Ascendance_AI/personalities.json, rebuild and validate the scenario. Spreadsheet edits alone do not affect game files.')]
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
wb.save(out/workbook_name)
assert load_workbook(out/workbook_name,read_only=True)['Faction Matrix'].max_row==len(ids)+1
inputs=['FACTION-ROSTER.csv',strat_path.relative_to(src).as_posix(),xml_path.relative_to(src).as_posix(),
 'Ascendance_AI/personalities.json','Ascendance_AI/canonical_mapping.json',
 'historical-registry/tables/behaviour.csv','historical-registry/registry-editor-crosswalk.csv',
 'historical-registry/tables/sources.csv','CAMPAIGN-SUPPORT-POLICY.json']
if current:inputs+=['CURRENT-BUILD.json','CURRENT-REGION-CROSSWALK.json','repository-manifest.json',
 'historical-registry/faction-registry.json','Ascendance_AI/data/descr_campaign_ai_db_ex.xml']
fingerprints={name:hashlib.sha256((src/name).read_bytes()).hexdigest() for name in inputs}
receipt=dict(source_kind=source_name,baseline_commit=baseline,files=fingerprints,
 exporter_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
 counts={name:len(rows) for name,rows in datasets.items()},runtime_verified=False)
if current:
 receipt['worktree_status']=subprocess.check_output(['git','-C',str(src),'status','--porcelain'],text=True).splitlines()
(out/'SOURCE_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8',newline='\n')
if current:
 (out/'RECONCILIATION.json').write_text(json.dumps({
  'baseline_commit':baseline,
  'source_identity':'Input hashes bind this export to the actual combined source; HEAD is the collection context, not a runtime qualification.',
  'registry_version':json.loads((src/'historical-registry/faction-registry.json').read_text(encoding='utf-8-sig'))['registry_version'],
  'counts':receipt['counts'],
  'current_registry_reconciled':True,
  'historical_owner_delivery':'Ascendance_AI/matrix/history/20261030-owner-6e8fdf2/',
  'scope':'Source/editor matrix only; numeric personality settings and native game files are not changed by this export.',
  'runtime_verified':False,
  'validation':'Run python3 -B tools/verify_current_matrix.py for independent input, CSV and workbook verification.'
 },indent=2)+'\n',encoding='utf-8',newline='\n')
(out/'README.md').write_text(f'''# Ascendance personality matrix

Open {workbook_name}. Ten sheets cover actors, profiles, directed preferences, editor holdings, historical phases, registry links, sources and validation. Equivalent CSV exports are included.

Source: {source_name}, baseline commit `{baseline}`. SOURCE_RECEIPT.json records input hashes and worktree status; Validation records the checks actually run. No archive verification is implied. Numeric settings are existing design choices, not historical measurements. This export does not change game files.

Holdings describe the editing fixture, not a certified historical bookmark. Historical phases remain research, era alternatives are selected at build time, and runtime switching, ruler influences and named-region ambitions remain unimplemented. Predecessor runtime evidence reports map compilation and faction selection, followed by a campaign-start crash. The current map successor requires a rebuilt cache and native retest; this export performs no game runtime test.

Reproduce from the repository root:
`python Ascendance_AI/matrix/create_matrix.py --source . --output /path/to/separate/output`

Requires Python 3.9+ and openpyxl. Edit personalities.json and rebuild to change game behavior; workbook edits are not imported.
''',encoding='utf-8',newline='\n')
print(json.dumps(receipt['counts'],indent=2))
