"""Independent checks of received V8 packets and the uninstalled core candidate."""
import argparse,csv,hashlib,heapq,json,re,sys
from decimal import Decimal
from collections import Counter,deque
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage
from openpyxl import load_workbook
parser=argparse.ArgumentParser(description=__doc__)
for flag in ['baseline','candidate','editor-source','registry-packet','personality-packet','map-packet','output']:
 parser.add_argument('--'+flag,type=Path,required=True)
args=parser.parse_args()
sys.path.insert(0,str(args.editor_source))
from campaign_editor.moddata import ModData
from campaign_editor.mapdata import CampaignMap
from campaign_editor.strat import Strat
BASE=args.baseline;NEW=args.candidate;REG=args.registry_packet;AI=args.personality_packet;MAP=args.map_packet
C='Ascendance_Editing';checks={};details={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def check(name,ok,detail=None):
 checks[name]=bool(ok)
 if detail is not None:details[name]=detail
 print(('PASS ' if ok else 'FAIL ')+name,flush=True)
 if not ok:raise AssertionError((name,detail))
def inv(root):return {p.relative_to(root).as_posix():sha(p) for p in root.rglob('*') if p.is_file()}
def im(p):return np.asarray(Image.open(p).convert('RGB'))[::-1].copy()
def eq(a,c):return np.all(a==c,axis=2)
def fields(s):return {q.region:'\n'.join(s.f.raw[q.start:q.end]) for f in s.factions for q in f.settlements}
oldinv=inv(BASE/'data');newinv=inv(NEW/'data');manifest=json.loads((MAP/'overlay-manifest.json').read_text())
check('baseline_source_bytes_match_pinned_manifest',oldinv==json.loads((BASE/'manifest-standalone.json').read_text())['active_data_sha256'])
check('exactly_eight_active_files_changed_at_declared_hashes',{n for n in newinv if newinv[n]!=oldinv[n]}=={n.removeprefix('data/') for n in manifest['files'] if n.startswith('data/')} and all(sha(NEW/n)==r['candidate_sha256'] and sha(BASE/n)==r['expected_v8_sha256'] for n,r in manifest['files'].items()))
om=ModData(str(BASE/'data'));nm=ModData(str(NEW/'data'));oc=CampaignMap(om,C);nc=CampaignMap(nm,C)
os=Strat(om.load(om.campaign_file(C,'descr_strat.txt')));ns=Strat(nm.load(nm.campaign_file(C,'descr_strat.txt')))
actors=json.loads((REG/'editor_actor_registry.json').read_text());links=json.loads((REG/'historical_editor_links.json').read_text());cross=rows(BASE/'historical-registry/registry-editor-crosswalk.csv');roster=rows(BASE/'FACTION-ROSTER.csv');ids={r['canonical_id'] for r in roster}
for p in rows(REG/'verified_input_hashes.csv'):
 check('registry_input_'+p['path'],sha(BASE/p['path'])==p['sha256'])
check('actor_registry_exact_93_engine_ids',{r['editor_faction_id'] for r in actors}==ids=={f for f,c in om.factions()} and len(actors)==93)
check('actor_registry_all_547_assignments_reconcile',all(set(r['assigned_region_ids_as_supplied'])=={k for k,v in os.owners().items() if v==r['editor_faction_id']} and len(r['assigned_region_ids_as_supplied'])==r['assigned_region_count'] for r in actors) and sum(r['assigned_region_count'] for r in actors)==547)
check('registry_many_to_many_links_equal_current_351_crosswalk',{(r['editor_faction_id'],r['entity_id']) for r in links}=={(f,r['entity_id']) for r in cross for f in json.loads(r['editor_faction_ids'])} and len(links)==104)
unmapped=json.loads((REG/'unmapped_editor_actors.json').read_text());tasks=json.loads((REG/'research_tasks.json').read_text())
check('all_21_unmapped_nontechnical_actors_remain_research_gaps',len(unmapped)==21 and all(not r['historical_entity_ids'] and r['editor_faction_id']!='slave' for r in unmapped) and sum(bool(r['assigned_region_count']) for r in unmapped)==13 and sum(r['assigned_region_count'] for r in unmapped)==15)
check('33_tasks_have_unique_ids_and_valid_actors',len(tasks)==len({r['research_task_id'] for r in tasks})==33 and all(r['editor_faction_id'] in ids for r in tasks))
check('baseline_alignment_does_not_certify_summer_identity_or_change_gameplay',all(r['summer_1180_identity_certified'] is False and r['automatic_gameplay_changes'] is False for r in actors) and all(r['automatic_ownership_assignment'] is False for r in links))
profiles=json.loads((BASE/'Ascendance_AI/personalities.json').read_text());ai_receipt=json.loads((AI/'SOURCE_RECEIPT.json').read_text())
check('personality_source_receipt_hashes_match',all(sha(BASE/n)==v for n,v in ai_receipt['files'].items()))
fm=rows(AI/'faction_matrix.csv');pm=rows(AI/'profile_variants.csv');wide=rows(AI/'pairwise_preferences.csv');direct=rows(AI/'directed_relations.csv');hold=rows(AI/'current_holdings.csv')
check('matrix_contains_all_93_actors_and_109_profiles',len(fm)==len({r['canonical_id'] for r in fm})==93 and {r['canonical_id'] for r in fm}==ids and len(pm)==109 and {r['profile_key'] for r in pm}==set(profiles))
check('all_matrix_holdings_equal_current_scenario',len(hold)==547 and {(r['region_id'],r['canonical_id']) for r in hold}==set(os.owners().items()) and all(int(r['owned_regions'])==sum(v==r['canonical_id'] for v in os.owners().values()) for r in fm))
settings=['strength_required','invasion_priority','peace_below','max_existing_enemies','opening_turns','truce_turns'];dimensions=['legitimacy','strategic_ambitions','diplomatic_temperament','military_disposition','internal_pressures','adaptive_behaviour']
check('all_109_profile_settings_and_design_text_exact',all(all(float(r[k])==float(profiles[r['profile_key']][k]) for k in settings) and all(r[k]==str(profiles[r['profile_key']].get(k,'')) for k in dimensions+['style','policy','family']) and r['rivals']=='; '.join(profiles[r['profile_key']]['rivals']) and r['partners']=='; '.join(profiles[r['profile_key']]['partners']) for r in pm))
fr={r['canonical_id']:r for r in fm};wr={r['observer_id']:r for r in wide};dr={(r['observer_id'],r['target_id']):r for r in direct}
def preference(a,b):
 if a==b:return 'SELF'
 if 'slave' in (a,b):return 'REBEL_RULES'
 p=profiles[fr[a]['profile_key']];r=b in p['rivals'];q=b in p['partners']
 return 'RIVAL_AND_PARTNER' if r and q else 'RIVAL' if r else 'PARTNER' if q else 'CONDITIONAL'
check('all_8649_matrix_cells_and_8556_directed_preferences_match',len(wide)==93 and len(dr)==len(direct)==93*92 and all(wr[a][b]==preference(a,b) and (a==b or dr[a,b]['preference']==preference(a,b)) for a in ids for b in ids))
check('directed_preferences_preserve_conditional_bonus_and_restraint',all(int(r['rival_priority_bonus'])==(140 if 'RIVAL' in r['preference'] else 0) and r['partner_peacetime_restraint']==str('PARTNER' in r['preference']) for r in direct))
check('matrix_registry_links_are_exact',rows(AI/'registry_links.csv')==cross)
check('all_33_historical_phases_preserve_received_fields',len(rows(AI/'historical_phases.csv'))==33 and all(all(r[k]==v for k,v in orig.items()) for r,orig in zip(rows(AI/'historical_phases.csv'),rows(BASE/'historical-registry/tables/behaviour.csv'))))
check('all_89_historical_source_rows_exact',rows(AI/'historical_sources.csv')==rows(BASE/'historical-registry/tables/sources.csv'))
wb=load_workbook(AI/'Ascendance_V8_Personality_Matrix.xlsx',read_only=True,data_only=False)
map_sheets={'Faction Matrix':'faction_matrix','Profile Variants':'profile_variants','Pairwise Preferences':'pairwise_preferences','Directed Relations':'directed_relations','Current Holdings':'current_holdings','Historical Phases':'historical_phases','Registry Links':'registry_links','Historical Sources':'historical_sources','Read Me':'read_me','Validation':'validation'}
try:
 ok=set(wb.sheetnames)==set(map_sheets);cells=0
 for sn,file in map_sheets.items():
  sheet=wb[sn];table=list(sheet.iter_rows());header=[c.value for c in table[0]];csvdata=rows(AI/(file+'.csv'));ok=ok and len(table)-1==len(csvdata)
  for cellsrow,row in zip(table[1:],csvdata):
   for key,cell in zip(header,cellsrow):
    value=cell.value;cells+=1
    same=(Decimal(str(value))==Decimal(row[key])) if isinstance(value,(int,float)) and not isinstance(value,bool) else ('' if value is None else str(value))==row[key]
    same=same or (isinstance(value,str) and value=="'"+row[key] and row[key].startswith(('=','+','-','@')))
    ok=ok and cell.data_type!='f' and same
 check('workbook_matches_csv_values_with_formula_safe_text_escaping',ok,{'cells_checked':cells})
finally:wb.close()
a=im(BASE/'data/world/maps/base/map_regions.tga');b=im(NEW/'data/world/maps/base/map_regions.tga');delta=np.any(a!=b,axis=2);plan=json.loads((MAP/'west-africa-refinement-plan.json').read_text());crosswalk=rows(MAP/'stable-id-crosswalk.csv');parent=plan['source_region'];xy=oc.cities[parent];mask=eq(a,plan['source_rgb']);mask[xy[1],xy[0]]=True
check('native_canvas_preserved',a.shape==b.shape==(1520,2762,3) and (nc.w,nc.h)==(2762,1520))
check('exact_1358_pixel_change_inside_3010_tile_parent',int(delta.sum())==1358 and int(mask.sum())==3010 and not np.any(delta&~mask))
check('all_4195230_external_pixels_exact',int((~mask).sum())==4195230 and np.array_equal(a[~mask],b[~mask]))
check('every_original_city_and_port_pixel_exact',np.all(b[eq(a,(0,0,0))]==0) and np.array_equal(eq(a,(255,255,255)),eq(b,(255,255,255))) and int(eq(b,(0,0,0)).sum())==1781 and int(eq(b,(255,255,255)).sum())==608)
check('all_original_city_and_port_affiliations_preserved',all(nc.cities.get(k)==v for k,v in oc.cities.items()) and nc.ports==oc.ports and len(nc.cities)==1781)
check('only_two_definition_and_settlement_ids_added',len(nc.info)==1803 and set(nc.info)-set(oc.info)=={'DLVA8R_Ife_Core_Region','DLVA8R_Benin_Core_Region'} and all(nc.info[k]==v for k,v in oc.info.items()) and len({r['colour'] for r in nc.info.values()})==1803)
check('all_547_owners_and_town_payloads_preserved',ns.owners()==os.owners() and len(ns.owners())==547 and fields(ns)==fields(os))
check('all_three_cores_unassigned',all(r['result_region'] not in ns.owners() and not r['owner'] for r in crosswalk))
check('definition_source_bytes_preserved', (NEW/'data/world/maps/base/descr_regions.txt').read_bytes().startswith((BASE/'data/world/maps/base/descr_regions.txt').read_bytes()))
oldcat={r['region']:r for r in rows(BASE/'NEW-GEOGRAPHIC-REGIONS.csv')};newcat={r['region']:r for r in rows(NEW/'NEW-GEOGRAPHIC-REGIONS.csv')}
check('482_districts_and_unrelated_catalog_rows_exact',len(newcat)==482 and all(newcat[k]==v for k,v in oldcat.items() if k!=parent))
physical=['map_heights.tga','map_ground_types.tga','map_features.tga','map_climates.tga','map_roughness.tga','map_fog.tga','map_trade_routes.tga']
check('all_seven_physical_layers_byte_exact',all(sha(BASE/'data/world/maps/base'/p)==sha(NEW/'data/world/maps/base'/p) for p in physical))
check('all_four_wasteland_masks_exact',sum(bool(v.get('wasteland')) for v in oc.info.values())==4 and all(np.array_equal(eq(a,v['colour']),eq(b,v['colour'])) for v in oc.info.values() if v.get('wasteland')))
heights=im(BASE/'data/world/maps/base/map_heights.tga')[1::2,1::2];ground=im(BASE/'data/world/maps/base/map_ground_types.tga')[1::2,1::2];features=im(BASE/'data/world/maps/base/map_features.tga')
union=np.zeros(mask.shape,bool);measure=[]
for r in crosswalk:
 k=r['result_region'];x,y=int(r['city_x']),int(r['city_y']);m=eq(b,nc.info[k]['colour']);m[y,x]=True;union|=m
 count,components=ndimage.label(m);check(k+'_connected_area_and_city_reach',components==1 and int(m.sum())==int(r['footprint_pixels']) and nc.cities[k]==(x,y))
 q=deque([(x,y,0)]);seen={(x,y)};maxsteps=0
 while q:
  px,py,d=q.popleft();maxsteps=max(maxsteps,d)
  for nx,ny in [(px-1,py),(px+1,py),(px,py-1),(px,py+1)]:
   if 0<=ny<m.shape[0] and 0<=nx<m.shape[1] and m[ny,nx] and (nx,ny) not in seen:seen.add((nx,ny));q.append((nx,ny,d+1))
 check(k+'_cardinal_steps_match',maxsteps==int(r['maximum_cardinal_steps']) and maxsteps<=100)
 measure.append({'region':k,'tiles':len(seen),'maximum_city_cardinal_steps':maxsteps})
 if k!=parent:
  ring=(slice(y-1,y+2),slice(x-1,x+2));check(k+'_new_city_passable_3x3_interior',bool(np.all(ground[ring]==(0,128,0)) and np.all(heights[ring]>0) and np.all(features[ring]==0) and np.all(m[ring])) and nm.land_problem(C,(x,y)) is None)
check('three_way_union_equals_original_parent',np.array_equal(union,mask))
# Independently reproduce integer terrain-cost Voronoi assignment on the clipped mask.
yy,xx=np.where(mask);x0,x1=xx.min(),xx.max()+1;y0,y1=yy.min(),yy.max()+1;local=mask[y0:y1,x0:x1];h=heights[y0:y1,x0:x1,0].astype(int);dist=np.full(local.shape,np.iinfo(np.int64).max,np.int64);owner=np.full(local.shape,99,np.int16);queue=[]
for i,r in enumerate(crosswalk):
 x,y=int(r['city_x'])-x0,int(r['city_y'])-y0;dist[y,x]=0;owner[y,x]=i;heapq.heappush(queue,(0,i,x,y))
while queue:
 d,i,x,y=heapq.heappop(queue)
 if (d,i)!=(dist[y,x],owner[y,x]):continue
 for nx,ny in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]:
  if 0<=ny<local.shape[0] and 0<=nx<local.shape[1] and local[ny,nx]:
   nd=d+5+abs(int(h[y,x])-int(h[ny,nx]))
   if (nd,i)<(dist[ny,nx],owner[ny,nx]):dist[ny,nx]=nd;owner[ny,nx]=i;heapq.heappush(queue,(nd,i,nx,ny))
expected=np.array(a[y0:y1,x0:x1],copy=True)
for i,r in enumerate(crosswalk):expected[(owner==i)&local]=tuple(map(int,r['rgb'].split(',')))
for r in crosswalk:expected[int(r['city_y'])-y0,int(r['city_x'])-x0]=0
check('integer_terrain_cost_partition_reproduces_candidate_exactly',np.array_equal(expected,b[y0:y1,x0:x1]))
for name in ['imperial_campaign_regions_and_settlement_names.txt','expanded_geo.txt','historical_campaign_regions_and_settlement_names.txt','nogarrison_dlv_campaign_regions_and_settlement_names.txt','vanillastyle_dlv_campaign_regions_and_settlement_names.txt']:
 old=(BASE/'data/text'/name).read_bytes();new=(NEW/'data/text'/name).read_bytes();check('localization_preserves_source_and_adds_exact_keys_'+name,new.startswith(old) and all(new.count(('{'+k+'}').encode('utf-16le' if new.startswith(b'\xff\xfe') else 'utf-8'))==1 for r in crosswalk if r['result_region']!=parent for k in [r['result_region'],r['settlement']]))
check('native_png_pixels_equal_candidate',np.array_equal(im(MAP/'map_regions.native.png'),b))
check('AI_profiles_and_AI_database_remain_exact',sha(BASE/'Ascendance_AI/personalities.json')==sha(NEW/'Ascendance_AI/personalities.json') and oldinv['descr_campaign_ai_db_ex.xml']==newinv['descr_campaign_ai_db_ex.xml'])
report={'status':'PASS','checks':checks,'details':details,'counts':{'checks_passed':len(checks),'factions':93,'assigned_regions':547,'region_definitions':1803,'city_markers':1781,'physical_ports':608,'geographic_districts':482,'profiles':109,'historical_records':351,'registry_link_pairs':104,'unmapped_nontechnical_actors':21,'research_tasks':33},'changed_pixels':int(delta.sum()),'district_measurements':measure,'source_active_data_sha256':oldinv,'candidate_active_data_sha256':newinv,'changed_active_files':[n for n in newinv if newinv[n]!=oldinv[n]],'source_baseline_archive_sha256':manifest['baseline']['archive_sha256'],'limitations':['Independent offline reader, byte and raster checks; Windows editor and game runtime untested.','Historical sources and model-sensitivity claims retained as received, not independently recertified.','No new historical faction slots, ownership, automatic event or era switching.']}
out=args.output;out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2)+'\n');print('RESULT PASS',len(checks),'checks',flush=True)
