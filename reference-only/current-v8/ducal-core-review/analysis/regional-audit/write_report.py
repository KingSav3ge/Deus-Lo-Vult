from pathlib import Path
import json,csv,statistics
O=Path(__file__).parent
rs=json.loads((O/'catalogue.json').read_text(encoding='utf-8'));byid={r['region']:r for r in rs}
globalfit=json.loads((O/'africa-coarse-registration.json').read_text(encoding='utf-8'))
local=json.loads((O/'west-africa-coarse-registration.json').read_text(encoding='utf-8'))
hold=json.loads((O/'west-africa-holdout-registration.json').read_text(encoding='utf-8'))
sources=[
 dict(id='A01',title='Royal Palaces of Abomey',publisher='UNESCO World Heritage Centre',url='https://whc.unesco.org/en/list/323/',supports='Abomey was a royal political centre of Dahomey from the seventeenth century; source describes successive palaces, not georeferenced borders.'),
 dict(id='A02',title='Ife (from ca. 6th Century)',publisher='Metropolitan Museum of Art',url='https://www.metmuseum.org/it/essays/ife-from-ca-6th-century',supports='Ife is a distinct political and sacred royal centre; flourishing artistic period circa1200–1500. No boundary polygon given.'),
 dict(id='A03',title='African Kingdoms Timeline',publisher='British Museum',url='https://www.britishmuseum.org/sites/default/files/2024-04/African_Kingdoms_Timeline.pdf',supports='Kingdom of Ife ruled from the city of Ife; broad chronology not a territorial GIS source.'),
 dict(id='A04',title='Asante Traditional Buildings',publisher='UNESCO World Heritage Centre',url='https://whc.unesco.org/en/list/35',supports='Kumasi area was associated with Asante power, especially eighteenth century; no source-ready province frontiers.'),
 dict(id='A05',title='The court arts and history of the Kingdom of Benin',publisher='National Museums Scotland',url='https://www.nms.ac.uk/discover-catalogue/the-court-arts-and-history-of-the-kingdom-of-benin',supports='Court centred in Benin City from at least thirteenth century; distinct from Ife. No polygon.'),
 dict(id='A06',title='Ruins of Kilwa Kisiwani and Ruins of Songo Mnara',publisher='UNESCO World Heritage Centre',url='https://whc.unesco.org/en/list/144/',supports='Distinct Swahili trading cities with major thirteenth-to-sixteenth-century trade; avoid one undifferentiated Swahili nation.'),
 dict(id='E01',title='Der deutsche Südwesten im 15. Jahrhundert',publisher='Landesarchiv Baden-Württemberg',url='https://www.la-bw.de/de/themen/praesentationen---themenzugaenge/72224',supports='Württemberg partition1442, reunification and duchy elevation1495 support an important county/duchy core, not every noble estate.'),
 dict(id='E02',title='Markgrafschaft Baden',publisher='LEO-BW, Landesarchiv Baden-Württemberg',url='https://www.leo-bw.de/en-GB/themenmodul/dreissigjaehriger-krieg/einfuhrung/markgrafschaft-baden',supports='Baden-Baden and Baden-Durlach distinct after1535; two core checks justified before subdivision.'),
 dict(id='E03',title='Die Geburtsstunde des Landes Hessen',publisher='Hessen state government',url='https://hessen.de/wissen/geschichte-des-landes/die-geburtsstunde-des-landes-hessen',supports='Hessian territorial state emergence and Kassel residence1277 support a Hessian core.'),
 dict(id='E04',title='Ständeversammlung',publisher='Saxon Landtag',url='https://www.landtag.sachsen.de/de/service/parlamentsgeschichte/staendeversammlung-9227.cshtml',supports='1485 Ernestine/Albertine split had separate rulership and later distinct estates; avoid treating historical Saxony as invariant.'),
 dict(id='E05',title='Geschichte des Schweriner Schlosses',publisher='Landeshauptstadt Schwerin',url='https://www.schwerin.de/kultur-tourismus/sehenswuerdigkeiten/schloss-schwerin/geschichte-des-schweriner-schlosses/index.html',supports='Mecklenburg princely rise1348 supports a core, no exact frontier inferred.'),
]
ids={
 'Kumasi':('DLVA-0240',['A04'],'Core identity justified; boundary assignment flips07/09; do not rename or split on point alone.'),
 'Abomey':('DLVA-0241',['A01'],'Pilot parent-retained western core, synthetic existing marker remains at2038,440; only approximate core association.'),
 'Ile_Ife':('', ['A02','A03'],'Pilot eastern child core; absent from master registry, so add geographic tag only, no invented registry ID or faction.'),
 'Benin_City':('DLVA-0238',['A05'],'Important independent core; point flips07/08, retain ambiguity pending local registration.'),
 'Old_Oyo':('DLVA-0239',[],'Important Oyo core; point flips07/12. Further source and registration work before assignment.'),
 'Bono_Manso':('',[],'Existing11 candidate; chronology and political identification require source review.'),
 'Niani':('DLVA-0234',[],'ExistingUpperGuinea04 candidate; Mali capital identification itself is historically debated; no automatic assignment.'),
 'Gao':('DLVA-0235;DLVA-0236',[],'Outside fitted south-extension bounds; legacyTagama sample is extrapolation, not verified core.'),
 'Kano':('DLVA-0237',[],'Hausa aggregate needs distinct concurrent city cores;03/04 ambiguity prevents forced split.'),
 'Katsina':('DLVA-0237',[],'Hausa aggregate needs separate city cores; possibleKano/Katsina03 collision but location uncertainty comparable separation/edge clearance.'),
 'Ngazargamu':('DLVA-0233',[],'Bornu centre candidate02/03, requires research and more local registration.'),
 'Mbanza_Kongo':('DLVA-0254',[],'Kongo core03/16 differs by registration, no automatic assignment.'),
 'Kilwa':('DLVA-0250',['A06'],'Distinct Swahili core04 candidate; source coastline misfit puts some predictions in sea. Never create coastline/island to accommodate.'),
 'Mombasa':('DLVA-0250',['A06'],'Separate coastal polity,02 candidate only; no blindSwahili aggregate or sea pixel conversion.'),
 'Mogadishu':('',[],'Local coast registration needed; fullfit point falls in sea, nearbyGreatLakes12 is a candidate only.'),
 'Harar':('DLVA-0248',[],'Adal centre needs period-specific checks;05/06 differ by fit.'),
 'Sennar':('DLVA-0246',[],'Funj coreUpperNile02 orSudanFringe03/wasteland depending fit; do not detail a wasteland from weak reference.'),
 'Bigo':('',[],'GreatLakes11 candidate, chronology and identity not independently reviewed.'),
}
cross=[]
for core in globalfit['cores']:
 name=core['core'];lo=next(x for x in local['cores'] if x['core']==name);ho=next(x for x in hold['cores'] if x['core']==name)
 entity,src,note=ids[name]
 candidates=set(core['nearby_bbox_candidates']+lo['nearby_bbox_candidates']+ho['nearby_bbox_candidates'])
 cross.append(dict(core=name,registry_entity_ids=entity,evidence_sources=src,global_approx_game_xy=core['approx_game_xy'],west_approx_game_xy=lo['approx_game_xy'] if ho['within_fitted_bounds'] else None,west_holdout_approx_game_xy=ho['approx_game_xy'] if ho['within_fitted_bounds'] else None,global_sample=core['sampled_region'],west_sample=lo['sampled_region'] if ho['within_fitted_bounds'] else None,west_holdout_sample=ho['sampled_region'] if ho['within_fitted_bounds'] else None,candidate_source_regions=[dict(region=rid,existing_city_game_xy=[byid[rid].get('city_x'),byid[rid].get('city_y')],bbox_image_inclusive=byid[rid]['bbox_xy_image']) for rid in sorted(candidates)],status='provisional_research_crosswalk',automatic_ownership_assignment=False,note=note))
(O/'african-core-crosswalk.json').write_text(json.dumps(cross,indent=2),encoding='utf-8')
with (O/'african-core-crosswalk.csv').open('w',newline='',encoding='utf-8') as f:
 w=csv.DictWriter(f,fieldnames=cross[0].keys());w.writeheader();w.writerows({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in row.items()} for row in cross)
parent=byid['DLVA8_EA_Gold_Coast_Bight_07_Region']
plan=dict(status='Single internally bounded pilot for review; no certified historical frontier',source_region=parent['region'],source_rgb=parent['rgb'],source_coloured_pixels=parent['area'],source_footprint_pixels=parent['area']+1,source_bbox_image_inclusive=parent['bbox_xy_image'],retained_region=dict(region=parent['region'],settlement=parent['settlement'],rgb=parent['rgb'],existing_city_game_xy=[2038,440],existing_city_image_xy=[2038,1079],approx_core_name='Abomey / Dahomey review core',approx_core_game_xy=[2031,450],owner=parent['owner'],move_or_delete_city=False,change_owner=False,rename_existing_settlement=False),proposed_child=dict(region='DLVA8R_Ife_Core_Region',settlement='DLVA8R_Ife_Core_Centre',label='Ife core (geographic review)',approx_core_game_xy=[2061,457],approx_core_image_xy=[2061,1062],original_latitude_longitude=[7.49,4.56],new_city_placement_policy='Within new connected child, prefer an interior passable source tile close to approximate core; record displacement and never silently identify synthetic marker as surveyed historic capital.',owner='',registry_entity_id=None,automatic_ownership_assignment=False),source_citations=['A01','A02','A03'],boundary_method=dict(method='Two-anchor cardinal geodesic partition clipped strictly to original parent footprint; retain original city anchor, new eastern anchor nearIfecore. Use native terrain gradients only as modest tie-breaker; never cross outerborder.',initial_retained_anchor_image_xy=[2038,1079],initial_child_anchor_image_xy=[2061,1062],preserve_black_and_white_source_markers=True,minimum_child_coloured_pixels=100,minimum_retained_coloured_pixels=100,require_each_core_cardinal_connected=True,guard_retained_city_3x3=True,no_terrain_pixel_changes=True,no_coastline_changes=True,no_physical_river_claim=True),registration=dict(reference='User-supplied worldKoppen screenshot, coastline-only fit',global_rms_reference_pixels=globalfit['coast_rms_reference_pixels'],local_all_coast_rms_reference_pixels=local['coast_rms_reference_pixels'],west_spatial_holdout_rms_reference_pixels=hold['coast_holdout_rms_reference_pixels'],conservative_review_radius_source_pixels=12,uncertainty_note='Coastline RMS is not a certified point-position confidence bound. Screenshot geotransform assumed. Local variation changes other cores; pilot is provisional and retains original outer boundary.'),terrain_observation=json.loads((O/'pilot-terrain.json').read_text(encoding='utf-8')),required_validation=['Original parent union exactly retained includingoldcity','All pixels outside selected parent identical','Original black/white markers exact','No duplicate or reserved RGB, uniqueIDandlocalization','Sourcephysicalrastersbyteidentical','Existing547ownerassignmentsandsettlementpayloadsunchanged','No otherunstablehistoricalcoreforced','NativePNGandTGARGBroundtripidentical','Editorfixtureandgameengineconstraintsreportedseparately'])
(O/'pilot-split-plan.json').write_text(json.dumps(plan,indent=2),encoding='utf-8')
(O/'evidence-sources.json').write_text(json.dumps(sources,indent=2),encoding='utf-8')
hreids=[('Stuttgart_Province','Württemberg important county/duchy','E01'),('Kassel_Province','Hesse-Kassel core','E03'),('Hanover_Province','Hanover geographic core',''),('Luneburg_Province','Brunswick-Lüneburg review core',''),('Schwerin_Province','Mecklenburg geographic core','E05'),('Leipzig_Province','Saxon regional core; cannot stand for every meaning ofSaxony','E04'),('Erfurt_Province','Thuringian regional core; ownership claim requiresdate','E04'),('Worms_Province','Rhine/Palatinate review candidate; no certifiedHeidelberg',''),('Freiburg_Province','Breisgau/UpperRhine review candidate; notautomaticallyBaden','E02')]
hre=[]
for rid,role,src in hreids:
 r=byid[rid];hre.append(dict(region=rid,settlement=r['settlement'],existing_city_game_xy=[r.get('city_x'),r.get('city_y')],coloured_area=r['area'],existing_owner=r['owner'],review_role=role,evidence_source=src,status='Existingdensity_candidate_requiresgeographicreview',split_recommendation='Retain; no automatic internal split',claim='Role is a research association based onlabel/region context, not geographic boundary validation.'))
(O/'hre-available-cores.json').write_text(json.dumps(hre,indent=2),encoding='utf-8')
md='''# V8 regional audit and pilot plan

This is a research handoff, not a certified political map. The immutable standalone V8 source has 1801 definitions and 1779 black city markers. Original rasters and campaign files were only read.

The user’s normal unit is a duchy or comparable regional state, with important counties and city states kept separately. Successive titles, dynasties and unions can use the same geographic cores. Concurrent distinct cores need distinct controllable regions. HRE estate lists and CK3 barony density are not a target.

## Concrete pilot

`pilot-split-plan.json` selects only `DLVA8_EA_Gold_Coast_Bight_07_Region`, RGB235/103/217, 3009 coloured pixels plus its existing black town. Its existing centre stays at gameXY2038,440 and remains unassigned. A new eastern Ife review district can be made near gameXY2061,457, keeping the complete original outer envelope and every external pixel. Approximate Abomey is2031,450; this is an association, not a claim that the synthetic existing marker is the surveyed capital.

[UNESCO’s Abomey record](https://whc.unesco.org/en/list/323/) supports a seventeenth-century Dahomey royal centre. [The Metropolitan Museum’s Ife essay](https://www.metmuseum.org/it/essays/ife-from-ca-6th-century) and the [British Museum’s African kingdoms timeline](https://www.britishmuseum.org/sites/default/files/2024-04/African_Kingdoms_Timeline.pdf) support a separate Ife royal core in the medieval period. These support distinct reusable regional cores. They do not supply a georeferenced border or establish the precise longevity of concurrent sovereignty. Ife is not yet a canonical record in the supplied master registry; no canonical ID or faction is invented.

The existing height centres inside this parent contain grayscale values2–19, ground is mostly green and the feature raster has no river pixels. Native gradients may guide a clipped two-anchor partition, but there is no visible source river frontier to trace. Physical heights, ground, climate and coastlines stay byte-identical. A terrain-weighted line remains a design proposal.

## Position uncertainty

The supplied global modern Koppen screenshot has an assumed equirectangular plotting frame. No political frontiers or climate classes were transferred. Coastline-only least-distance fits gave2.38reference-pixel RMS across583 African coast samples, and0.95reference-pixel RMS across200 local WestAfrican samples. A spatial holdout removes the Ghana-coast sourceXband1960–2030 from both coast and area fitting:173trainingpoints give0.87reference-pixel RMS, while27withheldpoints give1.44reference-pixel RMS, roughly9sourcepixels in the least-resolved axis. The recommended12pixel review radius is deliberately conservative, not a formal confidence interval; it also does not resolve uncertified screenshot margins.

Abomey and Ife sample the same parent under all three fits. Both are relatively close to an existing internal border, so neither the labels nor the proposed new frontier should be described as surveyed. Kumasi, BeninCity and OldOyo flip between nearby parents under plausible fits; their crosswalk records remain ambiguous. The WestAfrican transform must not be extrapolated to the Horn or Kongo. Full-Africa candidates outside the southern-extension fit band likewise remain research pointers.

`african-core-crosswalk.json` records18important centres, candidate source IDs, original cities, bounds, registration alternatives and explicit unresolved status. `african-core-crosswalk.csv` is a text export. Candidate lists use bounding-box overlap for search and are not exact footprint claims. The table must not automatically assign owners.

## HRE density and gaps

`hre-available-cores.json` lists existing Stuttgart, Kassel, Hanover, Lüneburg, Schwerin, Leipzig, Erfurt, Worms and Freiburg province candidates. Most are already only100–500coloured pixels. Another general subdivision pass would create density without validating political coverage. Keep them intact in this pilot.

Several original names are geographically inconsistent: Mainz lies far east of the source Frankfurt marker, Lucerne lies near Stuttgart, and sourceRostock lies west ofLübeck. These are warnings about inherited labels, not authorization to move towns or borders. Missing names such asBaden,Darmstadt orDresden do not prove missing territorial space: establish a physical registration and map each core to its actual pixel mask first.

[The Baden-Württemberg state archive](https://www.la-bw.de/de/themen/praesentationen---themenzugaenge/72224) supports Württemberg as an important county laterduchy; [LEO-BW](https://www.leo-bw.de/en-GB/themenmodul/dreissigjaehriger-krieg/einfuhrung/markgrafschaft-baden) documents separateBaden branches after1535; [Hessen government history](https://hessen.de/wissen/geschichte-des-landes/die-geburtsstunde-des-landes-hessen) identifiesKassel as a residence; [theSaxonLandtag](https://www.landtag.sachsen.de/de/service/parlamentsgeschichte/staendeversammlung-9227.cshtml) explains the1485Ernestine/Albertine distinction. These justify prioritycorechecks, not hundreds of newGerman regions. TheGermanConfederation itself begins after the current1800eventscope and should guide sensible territorial continuity ratherthan force nineteenth-century campaigns intoV8.

## Remaining priority checks

1. GoldCoast/LowerNiger: distinguishKumasi,Abomey,OldOyo,Ife andBeninCity, with localcoastcontrol and uncertainty recorded. Abomey–Ifepilotisprovisional.
2. Hausa:Kano andKatsina must not be conflated simplybecause registryrecordDLVA-0237isanaggregate; current03/04candidateassignmentisuncertain.
3. Bornu/Ngazargamu: resolveCameroonChad02/03;KanemandBornusharehistorybutcapitalshiftsneeddate-specificcoreevidence.
4. Kongo:MbanzaKongoneedsalocalfitbeforechoosingAngolaZambia03or16.
5. Swahili:Kilwa,MombasaandMogadishuseparatecoastalcores; neverinventlandtorepairaregistrationpointthatfallsinsea.
6. Horn/UpperNile:HararandSennarhaveparentambiguity;do notconvertwastelandfromoneweakpoint. Axum/LalibelaandSoba/Dongolaalreadyhavededicatedlegacydistrictsbutrequirephysicalanddatedpoliticalmapping.
7. GreatZimbabweandMapungubwecoresaresouthofthecurrentapproximately18Scrop;markoff-mapratherthanfabricatingnewgeography. Mutapamayhavevisibleterritory,requiringitsowncoreandextentassessment.

## Reproducibility

`audit_regions.py` reads definitions, source RGB and original city markers; `register_africa.py` reproduces the local WestAfrican fit with spatial holdout; `check_pilot_terrain.py` produces native terrain statistics. BundledPython,Pillow,numpy and scipy are used. Paths are explicit local inputs. `evidence-sources.json` recordsinstitutional source links and the limited claims eachsupports. NoCK3sourceassetsareincludedhere.
'''
(O/'README.md').write_text(md,encoding='utf-8')
print(json.dumps(dict(core_crosswalk=len(cross),hre_candidates=len(hre),pilot_parent=parent['region'],sources=len(sources)),indent=2))
