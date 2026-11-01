import assert from 'node:assert/strict';
import {readFile,writeFile,mkdir,mkdtemp} from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import {pathToFileURL} from 'node:url';
import {validateDesign,loadDesign,buildDesign,REQUIRED_INPUTS} from '../tools/build_campaign_design.mjs';

export async function runDesignTests(root,artifactDirectory){
 const base=await loadDesign(root), results=[];
 const run=async(name,fn)=>{await fn();results.push({name,outcome:'PASS'});};
 const reject=async(name,mutate)=>run(name,()=>{const d=structuredClone(base.data);mutate(d);assert.throws(()=>validateDesign(d));});
 await run('valid accepted nine-design dataset',()=>assert.equal(validateDesign(base.data).campaigns,9));
 await reject('1415 cannot replace accepted1428',d=>{d.details.campaigns[7].year=1415;});
 await reject('missing campaign rejected',d=>d.details.campaigns.pop());
 await reject('duplicate campaign identity rejected',d=>{d.details.campaigns[1].id=d.details.campaigns[0].id;});
 await reject('date cannot silently become selected',d=>{d.details.campaigns[0].exact_start_date='1066-01-01';});
 await reject('unverified engine season rejected',d=>{d.details.campaigns[0].engine_start_season='summer';});
 await reject('native promotion rejected',d=>{d.details.native_adapter_blocked=false;});
 await reject('unresearched starting ruler rejected',d=>{d.rosters.actors[0].starting_state.ruler='invented';});
 await reject('unresearched native army rejected',d=>{d.details.campaigns[0].native_starting_state.armies=[];});
 await reject('deleted actor rejected',d=>d.rosters.actors.pop());
 await reject('duplicate actor rejected',d=>{d.rosters.actors[1].actor_id=d.rosters.actors[0].actor_id;});
 await reject('unsafe actor identity rejected',d=>{d.rosters.actors[0].actor_id='../escape';});
 await reject('unknown role rejected',d=>{d.rosters.actors[0].memberships[1066].role='verified';});
 await reject('deleted membership rejected',d=>{delete d.rosters.actors[0].memberships[1066];});
 await reject('unknown spotlight actor rejected',d=>d.details.campaigns[0].spotlight_actor_ids.push('missing'));
 await reject('constituent without parent rejected',d=>{const a=d.rosters.actors.find(a=>Object.values(a.memberships).some(m=>m.role==='Constituent'));Object.values(a.memberships).find(m=>m.role==='Constituent').group_id=null;});
 await reject('crown cycle rejected',d=>{d.rosters.actors.find(a=>a.actor_id==='england').memberships[1066].group_id='england';});
 await reject('unknown source rejected',d=>d.details.campaigns[0].source_ids.push('missing'));
 await reject('duplicate bibliography identity rejected',d=>{d.rosters.sources[1].source_id=d.rosters.sources[0].source_id;});
 await reject('preferred option must exist',d=>{d.details.campaigns[0].preferred_opening_option_id='missing';});
 await reject('unsafe option rejected',d=>{d.details.campaigns[0].opening_options[0].id='../escape';});
 await reject('six research fields required',d=>{delete d.details.campaigns[0].starting_state_research.armies;});
 await reject('blank research prompt rejected',d=>{d.details.campaigns[0].starting_state_research.rulers='';});
 await reject('unknown place review rejected',d=>d.details.campaigns[0].place_review_ids.push('missing'));
 await reject('unknown region rejected',d=>{d.places.places[0].candidates[0].region_id='missing';});
 await reject('coordinate mismatch rejected',d=>{d.places.places[0].candidates[0].city_game_xy=[0,0];});
 await reject('uncertified semantic promotion rejected',d=>{d.places.places[0].semantic_identity_verified=true;});
 await reject('automatic geographic assignment rejected',d=>{d.places.places[0].automatic_assignment=true;});
 await reject('native event effect rejected',d=>d.details.campaigns[0].event_policy.effects.push('transfer_town'));
 await reject('date-only historical victory rejected',d=>{d.details.campaigns[0].event_policy.date_only_historical_outcomes=true;});
 await reject('invented persistence contract rejected',d=>{d.details.campaigns[0].event_policy.persistent_state='verified';});
 await reject('missing new claim source rejected',d=>{d.evidence.claims[0].source_ids=['missing'];});
 await reject('reversed chronology rejected',d=>{d.evidence.claims[0].date.earliest_year=1430;});
 await reject('claim cannot assign native state',d=>{d.evidence.claims[0].automatic_assignment=true;});
 await reject('contradiction cannot be silently resolved',d=>{d.evidence.contradictions[0].disposition='settled';});
 await reject('missing contradiction rejected',d=>{d.evidence.contradictions=[];});
 await reject('deleted required legacy packet rejected',d=>{delete d.legacy[Object.keys(d.legacy)[0]];});
 await reject('research inventory cannot shrink',d=>{d.details.campaigns[0].legacy_research_paths=[];});
 await reject('whole-entry source certification rejected',d=>{d.evidence.sources[0].whole_entry_certified=true;});
 const temp=await mkdtemp(path.join(os.tmpdir(),'dlva-design-inputs-'));
 for(const p of REQUIRED_INPUTS){await mkdir(path.dirname(path.join(temp,p)),{recursive:true});await writeFile(path.join(temp,p),base.inputBytes[p]);}
 for(const p of REQUIRED_INPUTS){
  await run('required input cannot disappear: '+p,async()=>{
   // Rename only the exact newly created fixture file; preserve evidence and restore after probe.
   const old=base.inputBytes[p];
   const {unlink}=await import('node:fs/promises');
   await unlink(path.join(temp,p));
   await assert.rejects(loadDesign(temp),/missing required input/);
   await writeFile(path.join(temp,p),old);
  });
 }
 await mkdir(artifactDirectory,{recursive:true});
 const a=path.join(artifactDirectory,'build-a'),b=path.join(artifactDirectory,'build-b');
 const ra=await buildDesign(root,a),rb=await buildDesign(root,b);
 await run('exactly nine generated dossier names',()=>assert.deepEqual(ra.outputs.map(o=>o.path),[1066,1096,1185,1220,1280,1337,1378,1428,1444].map(y=>'campaign_'+y+'.json')));
 await run('nine dossiers reproduce byte identically',async()=>{
  for(const o of ra.outputs)assert.deepEqual(await readFile(path.join(a,o.path)),await readFile(path.join(b,o.path)));
  assert.deepEqual(await readFile(path.join(a,'DESIGN-BUILD.json')),await readFile(path.join(b,'DESIGN-BUILD.json')));
 });
 await run('builder refuses nonempty output',()=>assert.rejects(buildDesign(root,a),/not empty/));
 await run('builder refuses canonical data output',()=>assert.rejects(buildDesign(root,path.join(root,'data')),/unsafe output/));
 const report={qualification:'new_design_tool_regressions_only',passed:results.length,failed:0,results,required_input_count:REQUIRED_INPUTS.length,generated_output_count:ra.outputs.length,build:ra,fixture_directory:temp,legacy_python_tests:'not_run',native_tests:'not_run',guard_clearance:'not_claimed'};
 await writeFile(path.join(artifactDirectory,'design-test-results.json'),JSON.stringify(report,null,2)+'\n');
 return report;
}
if(typeof process!=='undefined'&&process.argv[1]&&import.meta.url===pathToFileURL(path.resolve(process.argv[1])).href){
 const root=process.argv[2]||process.cwd();
 const output=process.argv[3]||await mkdtemp(path.join(os.tmpdir(),'dlva-design-tests-'));
 const r=await runDesignTests(root,output);console.log(JSON.stringify({passed:r.passed,failed:r.failed,output}));
}

