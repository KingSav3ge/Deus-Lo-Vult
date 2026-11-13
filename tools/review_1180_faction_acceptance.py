"""Read-only faction acceptance report. Exit 2 denotes documented beta holds, not qualification."""
import argparse,hashlib,importlib.util,json,re,sys
from pathlib import Path
SCENE='profiles/1180-observed/payload/data/world/maps/campaign/imperial_campaign/descr_strat.txt'
CW='profiles/1180-observed/payload/RUNTIME-REGION-CROSSWALK.json'
ASSETS='development/assets-1180-reconciliation-20261109/reconciliation.json'
RESTRICTIONS='historical-registry/acceptance/1180-beta-v1/OWNERSHIP-RESTRICTIONS.json'
FAMILIES='historical-registry/research/genealogy-1180-life-admission-v2/FAMILIES.json'
SCOTLAND='development/research-scotland-1180-20261109/DECISIONS.json'
PATHS=[SCENE,CW,ASSETS,'development/faction-readable-display-v1/EDITOR-DISPLAY-BINDINGS.json','development/faction-readable-display-v1/NAMING-STANDARD.json','Ascendance_AI/canonical_mapping.json','Ascendance_AI/personalities.json','data/descr_campaign_ai_db_ex.xml','runtime-overlay/files/data/export_descr_unit.txt','data/export_descr_buildings.txt','campaigns/writing/1180-first-batch.json','config/campaign-bookmarks.json',FAMILIES,'historical-registry/research/genealogy-1180-life-admission-v2/LIFE-STATUS.json',SCOTLAND,'development/research-scotland-1180-20261109/SOURCES.json',RESTRICTIONS]
def digest(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def require(ok,message):
 if not ok:raise ValueError(message)
def unique(rows,key):
 out={}
 for row in rows:
  k=row[key];require(k not in out,'duplicate '+key+': '+str(k));out[k]=row
 return out
def campaign_api(root):
 path=root/'tools/review_1180_campaign_content.py';spec=importlib.util.spec_from_file_location('fp_campaign_contract',path);module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module);return module
def load(root):
 api=campaign_api(root)
 api.require_legacy_source(root)
 raw={p:(root/p).read_bytes() for p in PATHS}
 return raw,api
def review(raw,api,baseline,owner_document=None):
 require(re.fullmatch(r'[0-9a-f]{40}',baseline),'invalid baseline commit')
 def j(path):return api.unique_json(raw[path])
 scene=raw[SCENE];require(not scene.startswith(b'version https://git-lfs'),'LFS scenario pointer')
 require(re.search(rb'(?m)^start_date[ \t]+1180[ \t]+summer\s*$',scene),'scenario is not summer 1180')
 parsed=api.selector(scene);ids=set(parsed['entries']);require(len(ids)==93,'expected admitted 93-slot source')
 bound=unique(j('development/faction-readable-display-v1/EDITOR-DISPLAY-BINDINGS.json')['items'],'value');require(set(bound)==ids,'display IDs differ from native IDs')
 naming=j('development/faction-readable-display-v1/NAMING-STANDARD.json');mapping=j('Ascendance_AI/canonical_mapping.json');profiles=j('Ascendance_AI/personalities.json')
 require(set(mapping)==ids-{'slave'},'canonical AI mapping coverage differs')
 xml=raw['data/descr_campaign_ai_db_ex.xml'].decode('utf-8-sig');ai_labels=set(re.findall(r'<faction_ai_label\s+name="([^"]+)"',xml))
 asset=j(ASSETS);actors=unique(asset['actors'],'canonical_id');require(set(actors)==ids,'asset actor set differs')
 for target in ['data/export_descr_unit.txt','data/export_descr_buildings.txt']:
  evidence=asset['selected_inputs'][target];p=evidence['source_path'];require(p in raw,'unreviewed asset source path')
  require(digest(raw[p])=={'bytes':evidence['bytes'],'sha256':evidence['sha256']},'stale asset eligibility evidence: '+target)
 # Verify roster subset semantics, not historical period or recruitment-route closure.
 for a in actors.values():
  ordinary=a['ordinary_regular_land_units'];guards=a['bodyguard_units'];regular=a['regular_land_units']
  require(len(ordinary)==a['ordinary_regular_land_count'] and len(ordinary)==len(set(ordinary)),'ordinary count mismatch')
  require(not set(ordinary)&set(guards),'bodyguard mislabeled ordinary')
  require(set(ordinary)==set(regular)-set(guards),'ordinary/bodyguard split differs')
 cw=unique(j(CW),'region');indices=unique(list(cw.values()),'index')
 towns={k:v for k,v in cw.items() if v.get('active') and not v.get('wasteland') and v.get('city_game_xy')}
 native={};owned={};all_characters=[]
 for block in re.split(rb'(?m)^faction[ \t]+',parsed['body'])[1:]:
  key=block.split(b',',1)[0].strip().decode('ascii');require(key not in native,'duplicate body')
  text=block.decode('latin-1');regions=re.findall(r'(?m)^[ \t]*region[ \t]+([^\s;]+)',text)
  label=re.search(r'(?m)^ai_label[ \t]+([^\s;]+)',text)
  units=re.findall(r'(?m)^[ \t]*unit[ \t]+(.+?)[ \t]+exp[ \t]+',text)
  characters=[]
  for line in re.findall(r'(?m)^character[^\r\n]+',text):
   xy=re.search(r'\bx\s+(\d+),\s*y\s+(\d+)',line)
   characters.append({'command':key,'header':line,'xy':[int(xy[1]),int(xy[2])] if xy else None,'historically_admitted':False})
  all_characters+=characters
  require(not ('dead_until_resurrected' in text and regions),'landed faction flagged dead: '+key)
  for region in regions:
   require(region in towns and region not in owned,'unknown, inactive or duplicate settlement: '+region);owned[region]=key
  if key!='slave':
   require(mapping[key] in profiles,'missing personality profile: '+key)
   require(label and label[1]=='asc_'+mapping[key] and label[1] in ai_labels,'native AI/profile binding differs: '+key)
  a=actors[key];eligible=set(a['ordinary_regular_land_units']+a['bodyguard_units']+a['mercenary_land_units']+a['ships']+a['siege_and_other'])
  require(all(u.strip() in eligible for u in units),'starting unit not in actor eligibility evidence: '+key)
  native[key]={'regions':regions,'units':units,'characters':characters,'ai_label':label[1] if label else None}
 require(set(native)==ids,'native body/selection identity mismatch')
 require(set(owned)==set(towns),'settlement/crosswalk coverage differs')
 # Authority proposals stay research references, never inferred native actor bindings.
 family=j(FAMILIES);require(family['year']==1180 and family['season']=='summer','authority research retimed')
 authority={k:[] for k in ids}
 for case in family['families']:
  require(case['ruler']['native_leader_selected'] is False,'research role promoted to native leader')
  for key in case['native_actor_refs']:
   require(key in authority,'unknown authority command context')
   authority[key].append({'case_id':case['id'],'person_id':case['ruler']['person_id'],'role':case['ruler']['role'],'source_ids':case['ruler']['source_ids'],'native_selected':False,'source_path':FAMILIES})
 sco=j(SCOTLAND);require(sco['year']==1180 and sco['native_materialization'] is False and sco['native_actor']=='scotland','Scottish authority context or materialization differs')
 authority['scotland'].append({'person_id':sco['proposed_opening_ruler'],'role':sco['proposed_ruler_role'],'native_selected':False,'source_path':SCOTLAND,'constraints':'Distinct Scottish kingdom; English overlordship is not blanket English territorial ownership. No 1186 marriage in 1180.'})
 template={'schema_version':1,'campaign_id':'campaign_1180','source_commit':baseline,'owner':'Factions & Personalities','classes':{k:None for k in sorted(ids)}}
 classes=api.classes_from_owner(owner_document,ids,baseline) if owner_document is not None else dict(template['classes'])
 selector=api.selection_review(parsed,classes)
 policy=j('campaigns/writing/1180-first-batch.json')['selection_policy']
 require(policy['allowed_selectable_classifications']==['major'] and policy['minor_factions_playable'] is False,'campaign selection policy changed')
 restrictions=j(RESTRICTIONS);require(restrictions['year']==1180 and restrictions['native_changes_applied'] is False,'ownership restriction context differs')
 sources=unique(restrictions['sources'],'id');issues=[]
 for r in restrictions['restrictions']:
  require(r['region'] in cw and cw[r['region']]['index']==r['region_id'],'ownership site identity drift')
  require(r['supported_gameplay_command'] in ids and r['source_ids'] and all(s in sources and sources[s]['access']=='relevant_text_read' for s in r['source_ids']),'unsupported ownership restriction')
  region=r['region'];site=cw[region];at_marker=[c for c in all_characters if c['xy']==site['city_game_xy']]
  issue=dict(r);issue.update(observed_owner=owned.get(region),owner_matches_supported_command=owned.get(region)==r['supported_gameplay_command'],marker=site['city_game_xy'],characters_at_marker=at_marker,
   actor_host_followup=any(c['command']!=r['supported_gameplay_command'] for c in at_marker));issues.append(issue)
 rows=[];identity_holds=set(naming['all34_identity_date_holds'])
 for key in sorted(ids):
  a=actors[key];n=native[key];select='playable' if key in parsed['lists']['playable'] else 'unlockable' if key in parsed['lists']['unlockable'] else 'nonplayable'
  specific=[i['id'] for i in issues if key in {i['observed_owner'],i['supported_gameplay_command']} and not i['owner_matches_supported_command']]
  specific += [i['id']+'-ACTOR-HOST' for i in issues if i['actor_host_followup'] and (key==i['supported_gameplay_command'] or any(c['command']==key for c in i['characters_at_marker']))]
  blocks=['no_same_build_faction_beta_qualification','1180_recruitment_and_asset_closure_unverified','historical_actor_and_whole_mask_review_incomplete']
  if select=='nonplayable':blocks.append('not_in_current_selection_lists')
  if classes[key] is None and select!='nonplayable':blocks.append('major_minor_class_unresolved')
  if classes[key]=='minor':blocks.append('minor_excluded_by_campaign_policy')
  if a['ordinary_regular_land_count']==0:blocks.append('no_ordinary_regular_land_definitions')
  if key in identity_holds:blocks.append('dated_identity_hold')
  blocks+=specific
  rows.append({'native_id':key,'readable_name':bound[key]['label'],'current_selection':select,'owner_class':classes[key],
   'classification_provenance':'caller_supplied_owner_artifact_not_independently_authoritative' if owner_document is not None else 'unresolved_no_authority_supplied',
   'settlement_count':len(n['regions']),'settlement_keys':n['regions'],'native_capital_order_first':n['regions'][0] if n['regions'] else None,
   'personality_profile':mapping.get(key),'ai_label':n['ai_label'],'ai_binding_checked':key!='slave','personality_style':profiles[mapping[key]]['style'] if key!='slave' else None,
   'ordinary_regular_definition_count':a['ordinary_regular_land_count'],'ordinary_definition_examples':a['ordinary_regular_land_units'][:5],
   'troop_evidence_scope':'definition eligibility only; bodyguards excluded; period/conditions/recruitment/model closure not certified',
   'starting_unit_record_count':len(n['units']),'native_characters':n['characters'],'dated_identity_hold':key in identity_holds,
   'historical_authority_proposals':authority[key],
   'beta_qualified':False,'restrictions':blocks})
 current=parsed['lists']['playable']+parsed['lists']['unlockable'];missing=[r['native_id'] for r in rows if r['ordinary_regular_definition_count']==0]
 report={'schema':'dlva1180-faction-acceptance-review/1','baseline_commit':baseline,'scope':'explicit default current1180 source profile, not installed A/B or optional derived maps','result':'HOLDS_NOT_BETA_QUALIFIED',
  'counts':{'native_slots':len(ids),'current_playable':len(parsed['lists']['playable']),'unlockable':len(parsed['lists']['unlockable']),'nonplayable':len(parsed['lists']['nonplayable']),'settlements':len(owned),'ordinary_definition_absence_all_slots':len(missing),'ordinary_definition_absence_selectable':len(set(missing)&set(current)),'canonical_AI_bindings':len(mapping),'authored_profiles':len(profiles),'beta_qualified_factions':0},
  'current_playable_factions':parsed['lists']['playable'],'current_unlockable_factions':parsed['lists']['unlockable'],'current_nonplayable_factions':parsed['lists']['nonplayable'],
  'known_regular_roster_unsupported':missing,'selection_review':selector,'classification_template_is_authority':False,'classification_template':template,
  'ownership_issues':issues,'other_historical_limits':restrictions['other_historical_limits'],'crosswalk_owner_differences':[{'region':k,'native_owner':v,'crosswalk_editor_owner':cw[k].get('owner')} for k,v in sorted(owned.items()) if cw[k].get('owner')!=v],
  'rows':rows,'source_readset':{p:digest(b) for p,b in sorted(raw.items())},
  'limits':['No major/minor class inferred from current selection, title, troops or holdings.','Ordinary definitions are not period-valid recruitable armies.','Native actor headers and source ownership are observations, not historical admission.','Shetland political correction needs a coordinated actor-host/profile amendment; no transfer applied.','No same-build beta acceptance evidence or UI/native test is produced.'],
  'native_or_UI_or_profile_or_library_writes':[],'native_tests':'UNRUN'}
 return report
def markdown(report):
 c=report['counts'];lines=['# 1180 faction acceptance roster','',f"Source `{report['baseline_commit']}`. Current source selection: {c['current_playable']} playable, {c['unlockable']} unlockable and {c['nonplayable']} nonplayable. **These are not beta-qualified availability or major/minor classes.**",'',f"{c['ordinary_definition_absence_selectable']} selectable commands lack ordinary regular land definitions; {c['ordinary_definition_absence_all_slots']} across all slots. All beta qualification remains held. Bodyguards and generic leaders are not roster/history completion.",'','| Readable faction | ID | Source list | Towns | Ordinary definitions | AI style | Restrictions |','|---|---|---|---:|---:|---|---|']
 for r in report['rows']:
  values=[r['readable_name'],r['native_id'],r['current_selection'],r['settlement_count'],r['ordinary_regular_definition_count'],r['personality_style'] or 'special',', '.join(r['restrictions'])]
  lines.append('| '+' | '.join(str(x).replace('|','\\|') for x in values)+' |')
 lines+=['','Major/minor authority remains unresolved. The classification template deliberately retains nulls and cannot unblock Campaigns selection output. Supplied owner classes are caller artifacts, not automatic historical authority.','', 'Shetland: source owner Scotland conflicts with supported Norwegian realm affiliation. Its Scottish generic leader is at the marker, so a town-only transfer is held for actor-host and exact receiving-profile work. See OWNERSHIP-RESTRICTIONS.json for institutional sources and limits.','', 'No native or UI operation, selector write, source-library change or installed-runtime mutation is included. Optional Americas/terrain/cost variants require their own exact joined source review.']
 return '\n'.join(lines)+'\n'
def write_new(path,raw):
 require(path.parent.is_dir(),'output parent missing')
 with path.open('xb') as f:require(f.write(raw)==len(raw),'short output write')
 require(path.read_bytes()==raw,'output readback differs')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--baseline-commit',required=True);p.add_argument('--classifications',type=Path);p.add_argument('--classifications-sha256');p.add_argument('--report-new',type=Path);p.add_argument('--markdown-new',type=Path);p.add_argument('--receiver-source-epoch',choices=('donor_1180_v1_existing93','standard_1180_v2'));p.add_argument('--receiver-evidence-directory',type=Path);p.add_argument('--military-source-epoch',choices=('standard_1180_v2_three_owner_mail_private_v1',));p.add_argument('--military-evidence-directory',type=Path);p.add_argument('--prague-source-epoch',choices=('standard_1180_v2_three_owner_mail_prague17_v1',));p.add_argument('--prague-evidence-directory',type=Path);a=p.parse_args()
 try:
  require(bool(a.prague_source_epoch)==bool(a.prague_evidence_directory),'Prague epoch/evidence directory must be supplied together')
  require(not (a.prague_source_epoch and (a.military_source_epoch or a.military_evidence_directory or a.receiver_source_epoch or a.receiver_evidence_directory)),'Cannot combine source epoch modes')
  if a.prague_source_epoch:
   require(not a.classifications and not a.classifications_sha256,'Prague source mode does not admit classifications')
   import receiver_prague_contract_v3 as prague
   r=prague.review_root(a.root,a.baseline_commit,a.prague_source_epoch,a.prague_evidence_directory)
   if a.markdown_new:write_new(a.markdown_new,prague.markdown(r).encode())
   if a.report_new:write_new(a.report_new,(json.dumps(r,indent=2,ensure_ascii=False)+'\n').encode())
   print(json.dumps({'result':r['result'],'counts':r['counts'],'source_epoch':r['source_epoch'],'native_tests':'UNRUN'}))
   return 2
  require(bool(a.military_source_epoch)==bool(a.military_evidence_directory),'military epoch/evidence directory must be supplied together')
  require(not (a.military_source_epoch and (a.receiver_source_epoch or a.receiver_evidence_directory)),'Cannot combine source epoch modes')
  if a.military_source_epoch:
   require(not a.classifications and not a.classifications_sha256,'military source mode does not admit classifications')
   import receiver_military_contract_v2 as military
   r=military.review_root(a.root,a.baseline_commit,a.military_source_epoch,a.military_evidence_directory)
   if a.markdown_new:write_new(a.markdown_new,military.markdown(r).encode())
   if a.report_new:write_new(a.report_new,(json.dumps(r,indent=2,ensure_ascii=False)+'\n').encode())
   print(json.dumps({'result':r['result'],'counts':r['counts'],'source_epoch':r['source_epoch'],'native_tests':'UNRUN'}))
   return 2
  require(bool(a.receiver_source_epoch)==bool(a.receiver_evidence_directory),'receiver epoch/evidence directory must be supplied together')
  if a.receiver_source_epoch:
   require(not a.classifications and not a.classifications_sha256,'receiver source mode does not admit classifications')
   import receiver_source_contract_v1 as receiver
   r=receiver.review_root(a.root,a.baseline_commit,a.receiver_source_epoch,a.receiver_evidence_directory)
   if a.markdown_new:write_new(a.markdown_new,receiver.markdown(r).encode())
   if a.report_new:write_new(a.report_new,(json.dumps(r,indent=2,ensure_ascii=False)+'\n').encode())
   print(json.dumps({'result':r['result'],'counts':r['counts'],'source_epoch':r['source_epoch'],'native_tests':'UNRUN'}))
   return 2
  raw,api=load(a.root);owner=None
  require(bool(a.classifications)==bool(a.classifications_sha256),'classification path/hash must be supplied together')
  if a.classifications:
   b=a.classifications.read_bytes();require(hashlib.sha256(b).hexdigest()==a.classifications_sha256,'classification fingerprint differs');owner=api.unique_json(b)
  r=review(raw,api,a.baseline_commit,owner)
  if a.markdown_new:write_new(a.markdown_new,markdown(r).encode())
  if a.report_new:write_new(a.report_new,(json.dumps(r,indent=2,ensure_ascii=False)+'\n').encode())
  print(json.dumps({'result':r['result'],'counts':r['counts'],'selection_status':r['selection_review']['status'],'native_tests':'UNRUN'}))
 except (ValueError,KeyError,OSError,TypeError) as e:p.exit(1,'FAIL: '+str(e)+'\n')
 p.exit(2)
if __name__=='__main__':sys.exit(main())
