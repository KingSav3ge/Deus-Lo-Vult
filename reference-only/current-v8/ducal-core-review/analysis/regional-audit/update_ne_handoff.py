"""Reconcile the research handoff with primary-vector registration and the built pilot."""
from pathlib import Path
import json,csv,hashlib
import numpy as np
from PIL import Image
O=Path(__file__).parent;D=O.parent/'deliverable/v8-west-africa-core-review';N=O/'ne-registration'
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
write=lambda p,x:p.write_text(json.dumps(x,indent=2,ensure_ascii=False),encoding='utf-8')
reg=read(N/'registration.json');receipt=read(N/'source-receipt.json');ne={c['core']:c for c in reg['cores']}
cross=read(O/'african-core-crosswalk.json');catalog={r['region']:r for r in read(O/'catalogue.json')}
a=np.array(Image.open(D/'map_regions.native.png'));palette={tuple(r['rgb']):r['region'] for r in catalog.values()};palette[(58,203,86)]='DLVA8R_Ife_Core_Region';palette[(39,58,175)]='DLVA8R_Benin_Core_Region';palette[(0,0,0)]='city_marker'
for c in cross:
 if c['core'] not in ne:
  c['primary_registration_status']='No Natural Earth core review in this pass; older screenshot pointers remain unverified.'
  continue
 nr=ne[c['core']];c['superseded_screenshot_diagnostics']={k:c[k] for k in ['global_approx_game_xy','west_approx_game_xy','west_holdout_approx_game_xy','global_sample','west_sample','west_holdout_sample']}
 c['primary_registration_source']='N01'
 c['primary_registration_status']='Primary CRS84 Natural Earth coastline fit; provisional core point, no historical frontier certification.'
 c['primary_approx_image_xy']=nr['image_xy'];c['primary_approx_game_xy']=nr['game_xy'];c['primary_source_parent']=nr['sampled_region'];c['primary_model_source_parents']=nr['model_sampled_regions'];c['primary_model_image_bbox']=nr['model_ensemble_image_bbox'];c['maximum_tested_model_displacement_tiles']=nr['maximum_model_displacement_tiles']
 x,y=map(lambda v:int(round(v)),nr['image_xy']);c['candidate_sample_region_at_main_estimate']=palette.get(tuple(a[y,x]),'unrecognized')
 c['candidate_sample_pixel_role']='region_colour'
 if c['core']=='Ile_Ife' and tuple(a[y,x])==(0,0,0):
  c['candidate_sample_region_at_main_estimate']='DLVA8R_Ife_Core_Region';c['candidate_sample_pixel_role']='new_city_marker_with_child_affiliation'
 if c['core']=='Benin_City' and tuple(a[y,x])==(0,0,0):
  c['candidate_sample_region_at_main_estimate']='DLVA8R_Benin_Core_Region';c['candidate_sample_pixel_role']='new_city_marker_with_child_affiliation'
 c['candidate_sample_is_historical_assignment']=False
 primaryset=set(nr['model_sampled_regions'])
 c['primary_source_region_candidates']=[dict(region=rid,existing_city_game_xy=[catalog[rid].get('city_x'),catalog[rid].get('city_y')],bbox_image_inclusive=catalog[rid]['bbox_xy_image']) for rid in sorted(primaryset) if rid in catalog]
 if 'superseded_screenshot_region_candidates' not in c:c['superseded_screenshot_region_candidates']=c['candidate_source_regions']
 c['candidate_source_regions']=c['primary_source_region_candidates']
 c['evidence_sources']=list(dict.fromkeys(c['evidence_sources']+['N01']))
 if c['core']=='Ile_Ife':
  c['proposed_result_core_candidates']=['DLVA8R_Ife_Core_Region'];c['note']='All ten Natural Earth variants place the approximate Ife reference within source Bight07 before the split and within the new Ife child after the three-way division. The built candidate adds an unassigned Ife review district of 1036 tiles, city at game (2057,461). Ife has no supplied canonical registry ID. Exact historical capital location and dated frontier remain unresolved.'
 elif c['core']=='Abomey':
  c['proposed_result_core_candidates']=['DLVA8_EA_Gold_Coast_Bight_07_Region'];c['note']='All ten Natural Earth variants place Abomey within source Bight07. Retained parent is a conditional Abomey/Dahomey core alias only; existing synthetic town at2038,440 is retained and not renamed or claimed as the surveyed capital. Main approximate Abomey point lies in retained parent. No ownership assignment.'
 elif c['core']=='Old_Oyo':
  c['proposed_result_core_candidates']=['DLVA8_EA_Gold_Coast_Bight_12_Region'];c['note']='All ten Natural Earth variants place Old Oyo within the existing Bight12 parent, so no new split is justified by this core collision test. Chronology and exact political extent remain unverified.'
 elif c['core']=='Benin_City':
  c['proposed_result_core_candidates']=['DLVA8R_Benin_Core_Region','DLVA8_EA_Gold_Coast_Bight_08_Region'];c['evidence_sources']=list(dict.fromkeys(c['evidence_sources']+['A05','B01','B02']));c['note']='Benin was a distinct Edo royal court centred at Benin City, supported by National Museums Scotland and Metropolitan Museum evidence. The three-way candidate provides a separate unassigned Benin review district, 322 tiles, city at game (2069,443), for model positions inside source Bight07. Tested positions originally in Bight08 remain in that unchanged district. Across all ten models Benin samples only its child or Bight08, never the Ife child. This is conditional geographic coverage, not a dated political frontier or automatic owner assignment.'
 elif c['core'] in ['Kumasi','Kano','Katsina']:
  c['proposed_result_core_candidates']=[];c['note']='Natural Earth model variants disagree on source parent membership. Preserve ambiguity; main candidate pixel sampling is diagnostic only and must not become a political alias or automatic ownership assignment.'
write(O/'african-core-crosswalk.json',cross)
with (O/'african-core-crosswalk.csv').open('w',newline='',encoding='utf-8') as f:
 fields=list(dict.fromkeys(k for r in cross for k in r));w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in r.items()} for r in cross)
sources=read(O/'evidence-sources.json');sources=[s for s in sources if s['id']!='N01'];sources.append(dict(id='N01',title='Natural Earth 1:50m land, CRS84',publisher='Natural Earth; official maintainer repository nvkelso/natural-earth-vector',url='https://github.com/nvkelso/natural-earth-vector/blob/'+receipt['source_commit']+'/geojson/ne_50m_land.geojson',supports='Physical coastline registration with explicit longitude/latitude; ten model sensitivity variants support a conditional Ife/Abomey shared-source-parent inference and an existing separate OldOyo parent. No historical political frontier supplied.',sha256=receipt['sha256'],source_commit=receipt['source_commit'],bytes=receipt['bytes'],crs='OGC CRS84 longitude/latitude degrees',receipt='ne-registration/source-receipt.json',terms_url='https://www.naturalearthdata.com/about/terms-of-use/'))
write(O/'evidence-sources.json',sources)
for b in read(D/'west-africa-refinement-plan.json')['benin_evidence']:
 if b['id'] not in {s['id'] for s in sources}:sources.append(b)
write(O/'evidence-sources.json',sources)
write(O/'N01-source-receipt.json',dict(source_id='N01',**receipt,local_registration='ne-registration/registration.json',method_readme='ne-registration/README.md',screenshots_superseded_as_primary_registration=True))
plan=read(D/'west-africa-refinement-plan.json');plan['source_citations']=list(dict.fromkeys(plan['source_citations']+['N01']));plan['built_candidate']=dict(children=[dict(region='DLVA8R_Ife_Core_Region',rgb=[58,203,86],city_game_xy=[2057,461],footprint_pixels=1036),dict(region='DLVA8R_Benin_Core_Region',rgb=[39,58,175],city_game_xy=[2069,443],footprint_pixels=322)],parent_footprint_pixels=1652,status='Provisional three-way geographic core division; frontier unverified',candidate_map_sha256=hashlib.sha256((D/'map_regions.native.png').read_bytes()).hexdigest())
write(O/'pilot-split-plan.json',plan)
write(O/'west-africa-refinement-plan.json',plan)
inventory=read(O/'registry-spatial-coverage-inventory.json');afbyentity={}
for c in cross:
 for eid in c['registry_entity_ids'].split(';'):
  if eid:afbyentity.setdefault(eid,[]).append(c)
for row in inventory:
 if row['entity_id'] not in afbyentity:continue
 row['source_region_candidates']=[]
 for c in afbyentity[row['entity_id']]:
  primary=c.get('primary_source_region_candidates');candidate_ids=[p['region'] for p in primary] if primary is not None else [p['region'] for p in c['candidate_source_regions']]
  row['source_region_candidates'].append(dict(core=c['core'],candidate_region_ids=candidate_ids,status='Natural_Earth_model_conditional_core_review' if primary is not None else 'superseded_screenshot_pointer_unverified',coordinate_status='ne-registration/registration.json and african-core-crosswalk.json; no historical frontier or exact capital certification.',new_region_requirement='No additional split from OldOyo test; existing parent retained.' if c['core']=='Old_Oyo' else 'Retained Bight07 is conditional Dahomey alias only.' if c['core']=='Abomey' else 'undetermined'))
 row['proposed_result_core_candidates']=[dict(core=c['core'],candidate_result_region_ids=c.get('proposed_result_core_candidates',[]),automatic_ownership_assignment=False) for c in afbyentity[row['entity_id']] if 'primary_registration_source' in c]
 row['primary_geographic_evidence']='N01 where a reviewed core exists; other records remain unaudited.'
write(O/'registry-spatial-coverage-inventory.json',inventory)
with (O/'registry-spatial-coverage-inventory.csv').open('w',newline='',encoding='utf-8') as f:
 fields=list(dict.fromkeys(k for r in inventory for k in r));w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in r.items()} for r in inventory)
summary=read(O/'registry-spatial-coverage-summary.json');summary['primary_geographic_source']='N01 Natural Earth CRS84 land; screenshots retained only as superseded diagnostics';summary['pilot_result']=dict(children=[dict(region='DLVA8R_Ife_Core_Region',footprint_tiles=1036,city_game_xy=[2057,461],canonical_registry_entity_id=None),dict(region='DLVA8R_Benin_Core_Region',footprint_tiles=322,city_game_xy=[2069,443],conditional_registry_entity_link='DLVA-0238')],parent_tiles=1652,existing_parent_city_game_xy=[2038,440],Dahomey_parent_alias_status='conditional_unassigned_review_only',Old_Oyo_existing_parent='DLVA8_EA_Gold_Coast_Bight_12_Region',Benin_model_result_parents=['DLVA8R_Benin_Core_Region','DLVA8_EA_Gold_Coast_Bight_08_Region'],supersedes='Earlier two-way Ife-only diagnostic');summary['fully_spatially_audited_records']=0
write(O/'registry-spatial-coverage-summary.json',summary)
validation=read(O/'coverage-validation.json');validation['primary_geographic_source']='N01';validation['reviewed_candidate_pilot']=summary['pilot_result'];validation['no_raster_mutations_in_reconciliation']=True
write(O/'coverage-validation.json',validation)
assert len(inventory)==351 and len({r['entity_id'] for r in inventory})==351
assert all(not r['fully_spatially_audited'] and not r['automatic_ownership_assignment'] for r in inventory)
print(json.dumps([dict(core=c['core'],source=c.get('primary_source_parent'),candidate=c.get('candidate_sample_region_at_main_estimate'),result_alias=c.get('proposed_result_core_candidates')) for c in cross if 'primary_registration_source' in c],indent=2))
