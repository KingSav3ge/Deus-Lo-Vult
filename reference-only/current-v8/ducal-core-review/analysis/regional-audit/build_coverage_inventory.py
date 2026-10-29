"""Account for every existing registry record without inventing spatial mappings."""
from pathlib import Path
import csv,json,hashlib,collections,statistics
O=Path(__file__).parent;S=O.parent/'source-v8/ascendance-geography-factions-v8'
read=lambda p:list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
records=read(S/'HISTORICAL-FACTION-REGISTRY.csv')
editor={r['entity_id']:r for r in read(S/'historical-registry/registry-editor-crosswalk.csv')}
regions={r['region']:r for r in json.loads((O/'catalogue.json').read_text(encoding='utf-8'))}
africa=json.loads((O/'african-core-crosswalk.json').read_text(encoding='utf-8'))
africabyentity=collections.defaultdict(list)
for core in africa:
 for entity in core['registry_entity_ids'].split(';'):
  if entity:africabyentity[entity].append(core)
hre=json.loads((O/'hre-available-cores.json').read_text(encoding='utf-8'))
hrebyid={r['region']:r for r in hre}
hre_aliases={
 'DLVA-0058':[r['region'] for r in hre],
 'DLVA-0069':['Leipzig_Province','Erfurt_Province'],
 'DLVA-0070':['Leipzig_Province','Erfurt_Province'],
 'DLVA-0071':['Worms_Province'],
 'DLVA-0072':['Hanover_Province','Luneburg_Province'],
}
work_types={
 'political_entity':('physical_core_work','Review dated centres and simultaneous territorial cores; titles and dynasties may reuse established provinces.'),
 'constituent_territory':('physical_core_work','Review the constituent geographic core without treating overlordship as a second overlapping province.'),
 'composite_framework':('component_core_work','Review constituent cores and dated links; do not create one province for a composite crown or dynastic union.'),
 'multi_polity_aggregate':('multiple_physical_core_work','Research constituent communities or polities individually; one aggregate registry row is not one controllable province.'),
 'institution':('institutional_territorial_review','Institution may have territorial possessions. Review dated cores and possessions; do not classify automatically as nonterritorial.'),
 'periodization':('time_phase_reuse','Reuse researched geographic cores; an era label alone does not require another province.'),
 'governing_phase':('time_phase_reuse','Review the stated phase and existing component cores; no province for the phase name itself.'),
 'imperial_framework':('imperial_component_core_work','Review dated constituent cores of the empire; no single empire-shaped province.'),
 'colonial_collection':('multiple_physical_core_work','Review separate colonial centres and jurisdictions; do not equate the collection with one province.'),
 'community_reference':('nonterritorial_reference_pending_specific_communities','Reference category has no single fixed territorial polygon; research specific communities before spatial allocation.'),
}
offmap_core_ids=set(['DLVA-'+str(i).zfill(4) for i in range(305,330+1)])|{'DLVA-0331','DLVA-0338','DLVA-0341','DLVA-0342','DLVA-0343','DLVA-0344','DLVA-0345','DLVA-0346','DLVA-0347','DLVA-0348','DLVA-0349','DLVA-0351','DLVA-0251','DLVA-0252'}
def spatial_scope(r):
 eid=r['id']
 if eid in ['DLVA-0251','DLVA-0252']:
  return 'named_core_outside_current_crop','The named archaeological core is south of the approximately18S African crop; no province ID is assigned. Wider historical influence is a separate question.'
 if eid in offmap_core_ids:
  return 'primary_core_outside_current_canvas','Classified from registry geography/name and the visible V8 canvas. Some empires had overlapping western or maritime possessions; full historical extents are not audited.'
 if eid in ['DLVA-0303','DLVA-0304','DLVA-0350']:
  return 'partial_or_edge_overlap_requires_review','Afghanistan/Iran/Indus sphere may overlap the eastern canvas edge; do not assume full empire is absent or fully represented.'
 if eid in ['DLVA-0339','DLVA-0340']:
  return 'existing_hawaiian_island_geography','V8 has explicit Hawaiian island districts; territorial assignment and phase timing still need evidence review.'
 if eid=='DLVA-0253':
  return 'partial_extent_possible_core_not_registered','Mutapa may have visible territory north of the crop; no inferred replacement capital or forced province allocation.'
 return 'within_or_intersects_named_map_area_extent_not_audited','Registry regional category intersects the visible map in general; this is not validation of a core point or complete territorial extent.'
out=[]
for r in records:
 eid=r['id'];scope=r['record_scope'];work,policy=work_types.get(scope,('requires_scope_review','No spatial allocation is inferred.'))
 area,area_note=spatial_scope(r)
 af=africabyentity.get(eid,[])
 candidates=[]
 for c in af:
  candidates.append(dict(core=c['core'],candidate_region_ids=[q['region'] for q in c['candidate_source_regions']],status='approximate_core_candidates_not_certified',coordinate_status='See african-core-crosswalk.json; source-coast registration uncertainty and extrapolation apply.',new_region_requirement='undetermined'))
 if eid in hre_aliases:
  candidates.append(dict(core='HRE label and tier review',candidate_region_ids=hre_aliases[eid],status='label_review_only',coordinate_status='Existing marker coordinates and labels are inventoried; no geographic or political boundary validation.',new_region_requirement='No automatic split; review missing or colliding cores first.'))
 if eid in ['DLVA-0339','DLVA-0340']:
  ids=['DLVA8_Kauai_Region'] if eid=='DLVA-0340' else ['DLVA8_Oahu_Region','DLVA8_Molokai_Region','DLVA8_Lanai_Region','DLVA8_Maui_Region','DLVA8_Hawaii_Kona_Region','DLVA8_Hawaii_Hilo_Region']
  assert all(i in regions for i in ids)
  candidates.append(dict(core='Existing named Hawaiian island districts',candidate_region_ids=ids,status='existing_geographic_labels_only',coordinate_status='Named V8 districts are present; no new historical border validation in this audit.',new_region_requirement='No additional geography inferred from the1795phase name; Kauai remains a separate timing review.'))
 def year(s):
  try:return float(s)
  except(ValueError,TypeError):return None
 sy=year(r['start_year']);ey=year(r['end_year'])
 temporal='date_unresolved'
 if sy is not None:
  if sy>1800:temporal='after_current_event_scope'
  elif sy>1780:temporal='begins_in_limited_event_window'
  elif ey is not None and ey<1000:temporal='ends_before_research_window'
  else:temporal='overlaps_1000_1780_research_window_using_inherited_years'
 review='limited_core_candidate_review' if af else 'label_and_tier_inventory_only' if eid in hre_aliases else 'existing_island_label_inventory_only' if eid in ['DLVA-0339','DLVA-0340'] else 'not_spatially_audited'
 out.append(dict(entity_id=eid,canonical_name=r['canonical_name'],registry_region=r['region'],record_scope=scope,registry_classification=r['classification'],start_year_as_supplied=r['start_year'],end_year_as_supplied=r['end_year'],temporal_scope_screen=temporal,temporal_screen_caution='Inherited approximate years screen work scope; this audit does not certify chronology or force final campaign bookmarks.',spatial_scope_screen=area,spatial_scope_caution=area_note,region_work_type=work,tier_policy='Ducal or comparable regional scale; important counties/city states may be separate; no automatic CK3barony or new-dynasty province.',region_work_policy=policy,source_registry_review_status=r['review_status'],source_editor_faction_ids=json.loads(editor[eid]['editor_faction_ids']),editor_link_is_spatial_evidence=False,spatial_review_status=review,fully_spatially_audited=False,source_region_candidates=candidates,automatic_ownership_assignment=False,new_region_requirement='undetermined',candidate_details='african-core-crosswalk.json' if af else 'hre-available-cores.json' if eid in hre_aliases else None))
assert len(records)==len(out)==351
assert len({r['entity_id'] for r in out})==351
assert {r['entity_id'] for r in out}=={r['id'] for r in records}
assert all(all(all(i in regions for i in c['candidate_region_ids']) for c in r['source_region_candidates']) for r in out)
assert all(not r['automatic_ownership_assignment'] and not r['fully_spatially_audited'] for r in out)
(O/'registry-spatial-coverage-inventory.json').write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding='utf-8')
with (O/'registry-spatial-coverage-inventory.csv').open('w',newline='',encoding='utf-8') as f:
 w=csv.DictWriter(f,fieldnames=out[0].keys());w.writeheader();w.writerows({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in r.items()} for r in out)
summary=dict(total_existing_registry_records=len(records),source_registry_sha256=hashlib.sha256((S/'HISTORICAL-FACTION-REGISTRY.csv').read_bytes()).hexdigest(),records_preserved_unique=True,fully_spatially_audited_records=0,spatial_review_status_counts=dict(collections.Counter(r['spatial_review_status'] for r in out)),scope_screen_counts=dict(collections.Counter(r['spatial_scope_screen'] for r in out)),work_type_counts=dict(collections.Counter(r['region_work_type'] for r in out)),source_scope_counts=dict(collections.Counter(r['record_scope'] for r in out)),none_automatically_assign_ownership=True,all_candidate_region_ids_exist_in_source=True,hre_nine_existing_core_candidate_areas=[r['coloured_area'] for r in hre],hre_nine_candidate_area_median=statistics.median(r['coloured_area'] for r in hre),hre_recommendation='Retain existing districts; evidence/tag review precedes any new split. No blind subdivision or consolidation of source towns.',additional_unregistered_core_labels=['Ife','Württemberg','Hesse','Mecklenburg','Baden branches'],additional_core_label_caution='These are research topics, not newly invented canonical entities or proof of missing geographic space.')
(O/'registry-spatial-coverage-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))
