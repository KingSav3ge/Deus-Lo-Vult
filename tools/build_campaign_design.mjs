import {readFile,writeFile,mkdir,readdir} from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';

export const YEARS=[1066,1096,1185,1220,1280,1337,1378,1428,1444];
export const LEGACY_BY_YEAR={
  "1066": [
    "campaigns/research/1066-succession.json",
    "campaigns/research/1066-norman-norwegian.json"
  ],
  "1096": [
    "campaigns/research/1096-papal-institutions.json"
  ],
  "1185": [
    "campaigns/research/1185-jerusalem-succession.json",
    "campaigns/research/1185-regency-attestation.json",
    "campaigns/research/1185-acre-charter.json"
  ],
  "1220": [
    "campaigns/research/1220-transoxiana.json"
  ],
  "1280": [
    "campaigns/research/1280-moclin.json",
    "campaigns/research/1280-order-institutions.json"
  ],
  "1337": [
    "campaigns/research/1337-aquitaine.json",
    "campaigns/research/1337-confiscation-dossier.json",
    "campaigns/research/1337-local-diplomacy.json"
  ],
  "1378": [
    "campaigns/research/1378-papal-claims.json",
    "campaigns/research/1378-curial-justice.json"
  ],
  "1428": [],
  "1444": [
    "campaigns/research/1444-varna-diplomacy.json",
    "campaigns/research/1444-ratification-review.json"
  ]
};
export const REQUIRED_INPUTS=[
 'campaigns/design-v1/campaign-details.json',
 'campaigns/design-v1/rosters.json',
 'campaigns/design-v1/1428-valley-evidence.json',
 'campaigns/design-v1/place-review.json',
 'CURRENT-REGION-CROSSWALK.json',
 'historical-registry/faction-registry.json',
 'campaigns/events/sources.json',
 ...Object.values(LEGACY_BY_YEAR).flat(),
 'tools/build_campaign_design.mjs'
].sort();
const ROLES=new Set(['Primary','Regional','Constituent','Framework','Conditional','Reserve']);
const FIELDS=['rulers','holdings','diplomacy','armies','institutions','religion'];
const STATE=['ruler','capital','holdings','diplomacy','army','institutions','religion','native_slot'];
const assert=(ok,message)=>{if(!ok)throw new Error(message);};
const array=(v,where)=>{assert(Array.isArray(v),where+' must be an array');return v;};
const text=(v,where)=>{assert(typeof v==='string'&&v.trim().length>0,where+' must be nonempty text');return v;};
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const unique=(items,where)=>{assert(new Set(items).size===items.length,'duplicate '+where);};
const id=(v,where)=>{text(v,where);assert(/^[A-Za-z][A-Za-z0-9_-]*$/.test(v),'unsafe '+where);return v;};
export const sha256=b=>createHash('sha256').update(b).digest('hex');

export function validateDesign(d){
 const {details,rosters,evidence,places,crosswalk,registry,legacySources,legacy}=d;
 assert(same(details.campaigns.map(c=>c.year),YEARS),'accepted years must match exactly');
 assert(same(rosters.accepted_years,YEARS),'roster years must match');
 assert(details.native_adapter_blocked===true&&rosters.native_adapter_blocked===true&&evidence.native_adapter_blocked===true,'native promotion blocked');
 assert(rosters.native_slot_allocation_complete===false,'slot allocation must remain incomplete');
 assert(rosters.actors.length===364,'bounded actor inventory must contain364 identities');
 assert(rosters.actors.reduce((n,a)=>n+Object.keys(a.memberships).length,0)===1590,'bounded membership inventory must contain1590 rows');
 assert(evidence.starting_state_applied===false,'evidence cannot apply starting state');
 unique(rosters.actors.map(a=>a.actor_id),'actor ID');
 unique(rosters.sources.map(s=>s.source_id),'roster source ID');
 unique(details.campaigns.map(c=>c.id),'campaign ID');
 const actors=new Map(rosters.actors.map(a=>[a.actor_id,a]));
 const registryIds=new Set(registry.records.map(r=>r.id));
 const sources=new Set(rosters.sources.map(s=>s.source_id));
 for(const s of rosters.sources){id(s.source_id,'source ID');assert(/^https?:\/\//.test(s.url),'invalid source URL');}
 for(const a of rosters.actors){
  id(a.actor_id,'actor ID');
  if(a.registry_id)assert(registryIds.has(a.registry_id),'registry join missing');
  for(const s of a.sources)assert(sources.has(s),'actor source missing: '+s);
  assert(same(Object.keys(a.starting_state).sort(),[...STATE].sort()),'starting state shape');
  assert(Object.values(a.starting_state).every(v=>v===null),'invented actor starting state');
  for(const [year,m] of Object.entries(a.memberships)){
   assert(YEARS.includes(+year),'unaccepted membership year');
   assert(ROLES.has(m.role),'unknown roster role');
   if(m.role==='Conditional')text(m.date_condition,'conditional boundary');
   if(m.role==='Constituent')assert(m.group_id,'constituent group missing');
   if(m.group_id)assert(actors.get(m.group_id)?.memberships[year],'group absent in same year');
   const seen=new Set([a.actor_id]);let p=m.group_id;
   while(p){assert(!seen.has(p),'cyclic crown relationship');seen.add(p);p=actors.get(p)?.memberships[year]?.group_id;}
  }
 }
 unique(places.places.map(p=>p.id),'place-review ID');
 const placeIds=new Set(places.places.map(p=>p.id));
 const regions=new Map(crosswalk.map(r=>[r.region,r]));
 for(const p of places.places){
  id(p.id,'place-review ID');
  assert(p.semantic_identity_verified===false&&p.political_ownership_verified===false&&p.automatic_assignment===false,'uncertified geographic promotion');
  for(const c of p.candidates){
   const actual=regions.get(c.region_id);
   assert(actual&&actual.active===true,'missing/inactive candidate region');
   assert(actual.settlement===c.settlement_label&&same(actual.city_game_xy,c.city_game_xy),'crosswalk candidate identity/coordinate mismatch');
  }
 }
 for(const [i,c] of details.campaigns.entries()){
  assert(c.id==='campaign_'+c.year,'campaign ID/year mismatch');
  assert(c.era===(i<3?'early_medieval':i<6?'middle_medieval':'late_medieval'),'wrong campaign era');
  assert(c.exact_start_date===null&&c.engine_start_season===null,'exact date/engine season remains unselected');
  array(c.opening_options,'opening options');assert(c.opening_options.length>=2,'opening alternatives missing');
  unique(c.opening_options.map(o=>o.id),'opening option ID');
  for(const o of c.opening_options){id(o.id,'opening option');text(o.phase,'opening phase');assert(o.status==='design_recommendation_not_selected_date','opening recommendation misclassified');}
  assert(c.opening_options.some(o=>o.id===c.preferred_opening_option_id),'preferred opening missing');
  assert(same(Object.keys(c.starting_state_research).sort(),[...FIELDS].sort()),'six research fields required');
  for(const v of Object.values(c.starting_state_research))assert(typeof v==='string'&&v.length>=20,'empty research question');
  assert(same(Object.keys(c.native_starting_state).sort(),[...FIELDS].sort())&&Object.values(c.native_starting_state).every(v=>v===null),'native starting fields remain null');
  for(const actor of [...c.spotlight_actor_ids,...c.theatres.flatMap(t=>t.actor_ids)])assert(actors.get(actor)?.memberships[c.year],'campaign actor absent: '+actor);
  for(const p of c.place_review_ids)assert(placeIds.has(p),'campaign place missing');
  for(const s of c.source_ids)assert(sources.has(s),'campaign source missing');
  assert(same(c.legacy_research_paths,LEGACY_BY_YEAR[c.year]),'legacy evidence inventory changed');
  const e=c.event_policy;
  assert(e.native_adapter===null&&same(e.effects,[])&&e.date_only_historical_outcomes===false,'executable/forced historical outcome');
  assert(e.persistent_state==='unverified_save_reload_contract'&&e.calendar_contract==='unverified_M2EX_turn_calendar','invented native contract');
 }
 unique(evidence.sources.map(s=>s.id),'new evidence source ID');
 const newSources=new Set(evidence.sources.map(s=>s.id));
 for(const s of evidence.sources){assert(s.whole_entry_certified===false,'whole-entry certification not supported');assert(sources.has(s.id),'new evidence source not in roster bibliography');text(s.access,'source access');text(s.limits,'source limits');}
 unique(evidence.claims.map(c=>c.id),'claim ID');
 const claimIds=new Set(evidence.claims.map(c=>c.id));
 for(const c of evidence.claims){
  id(c.id,'claim ID');
  for(const a of c.actor_ids)assert(actors.has(a),'claim actor missing');
  assert(c.source_ids.length>0,'claim lacks sources');
  for(const s of c.source_ids)assert(newSources.has(s),'new claim source missing');
  assert(c.automatic_assignment===false&&c.native_actor_id===null&&same(c.native_effects,[]),'claim applies native effect');
  const dt=c.date;
  assert(['year','circa_year','research_window','range','relative','period'].includes(dt.precision),'unsupported claim precision');
  if(dt.precision==='relative'){assert(dt.earliest_year===null&&dt.latest_year===null&&claimIds.has(dt.relative_to),'relative chronology invalid');}
  else assert(Number.isInteger(dt.earliest_year)&&Number.isInteger(dt.latest_year)&&dt.earliest_year<=dt.latest_year,'invalid chronology range');
 }
 assert(evidence.contradictions.length===1,'Xochimilco contradiction must remain explicit');
 for(const x of evidence.contradictions){assert(x.disposition==='unresolved','contradiction silently resolved');assert(x.claim_ids.length>=2&&x.claim_ids.every(k=>claimIds.has(k)),'contradiction claim missing');}
 const oldSources=new Set(legacySources.map(s=>s.id));
 const requiredLegacy=Object.values(LEGACY_BY_YEAR).flat();
 assert(same(Object.keys(legacy).sort(),[...requiredLegacy].sort()),'missing/unexpected legacy packet inputs');
 for(const [p,packet] of Object.entries(legacy)){
  assert(packet.native_adapter_blocked===true,'legacy native gate changed');
  for(const c of packet.claims||[])for(const s of c.source_ids||[])assert(oldSources.has(s),'legacy claim source join missing in '+p);
 }
 return {campaigns:9,actors:364,scenario_rows:1590,new_claims:evidence.claims.length,new_sources:evidence.sources.length,places:places.places.length,legacy_packets:requiredLegacy.length,native_adapter_blocked:true};
}

export async function loadDesign(root){
 root=path.resolve(root);
 unique(REQUIRED_INPUTS,'required input');
 const inputBytes={};
 for(const p of REQUIRED_INPUTS){
  try{inputBytes[p]=await readFile(path.join(root,p));}catch(e){throw new Error('missing required input: '+p,{cause:e});}
 }
 const parse=p=>JSON.parse(inputBytes[p].toString('utf8'));
 const d={
  details:parse('campaigns/design-v1/campaign-details.json'),
  rosters:parse('campaigns/design-v1/rosters.json'),
  evidence:parse('campaigns/design-v1/1428-valley-evidence.json'),
  places:parse('campaigns/design-v1/place-review.json'),
  crosswalk:parse('CURRENT-REGION-CROSSWALK.json'),
  registry:parse('historical-registry/faction-registry.json'),
  legacySources:parse('campaigns/events/sources.json'),
  legacy:Object.fromEntries(Object.values(LEGACY_BY_YEAR).flat().map(p=>[p,parse(p)]))
 };
 const summary=validateDesign(d);
 return {data:d,inputBytes,summary};
}

export async function buildDesign(root,output){
 root=path.resolve(root);output=path.resolve(output);
 const rel=path.relative(root,output).split(path.sep)[0];
 assert(output!==root&&!['campaigns','tools','tests','data','runtime-overlay','historical-registry'].includes(rel),'unsafe output directory');
 try{assert((await readdir(output)).length===0,'output directory is not empty');}catch(e){if(e.code!=='ENOENT')throw e;}
 const {data:d,inputBytes,summary}=await loadDesign(root);
 const outputs=[];
 const prepared=[];
 for(const c of d.details.campaigns){
  const sourceIds=new Set(c.source_ids);
  const roster=d.rosters.actors.filter(a=>a.memberships[c.year]).map(a=>({...a,membership:a.memberships[c.year],memberships:undefined}));
  for(const a of roster)for(const s of a.sources)sourceIds.add(s);
  const evidence=c.year===1428||c.year===1444?d.evidence:null;
  const dossier={schema_version:1,kind:'campaign_design_review_not_native_scenario',campaign:c,roster,place_review:d.places.places.filter(p=>c.place_review_ids.includes(p.id)),historical_research:c.legacy_research_paths.map(p=>d.legacy[p]),valley_evidence:evidence,bibliography:d.rosters.sources.filter(s=>sourceIds.has(s.source_id)),legacy_source_catalogue:d.legacySources,native_adapter_blocked:true,native_files:[],ownership_assignments:[]};
  prepared.push({path:'campaign_'+c.year+'.json',bytes:Buffer.from(JSON.stringify(dossier,null,2)+'\n')});
 }
 // Validate everything before creating output; failed inputs cannot leave a partial apparently complete set.
 await mkdir(output,{recursive:true});
 for(const f of prepared){await writeFile(path.join(output,f.path),f.bytes);outputs.push({path:f.path,bytes:f.bytes.length,sha256:sha256(f.bytes)});}
 const receipt={schema_version:1,qualification:'offline_design_integrity_only',source_baseline:d.details.source_baseline,summary,required_input_count:REQUIRED_INPUTS.length,inputs:REQUIRED_INPUTS.map(p=>({path:p,bytes:inputBytes[p].length,sha256:sha256(inputBytes[p])})),outputs,native_observations:'not_run',legacy_python_regressions:'not_run_in_this_environment',receipt_guard_clearance:'unchanged_not_claimed'};
 await writeFile(path.join(output,'DESIGN-BUILD.json'),JSON.stringify(receipt,null,2)+'\n');
 return receipt;
}
if(typeof process!=='undefined'&&process.argv[1]&&import.meta.url===pathToFileURL(path.resolve(process.argv[1])).href){
 const [root,output]=process.argv.slice(2);
 if(!root||!output)throw new Error('Usage: node tools/build_campaign_design.mjs SOURCE_ROOT EMPTY_OUTPUT');
 const receipt=await buildDesign(root,output);
 console.log(JSON.stringify(receipt.summary));
}

