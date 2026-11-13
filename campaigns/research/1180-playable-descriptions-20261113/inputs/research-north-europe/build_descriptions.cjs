const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const crypto = require('node:crypto');
const root = __dirname;
const text = fs.readFileSync(path.join(root, 'build_descriptions.py'), 'utf8');
const authoring = text.slice(text.indexOf("add('denmark'"), text.indexOf('\ndef main():'))
  .replace(/'''([\s\S]*?)'''/g, (_, s) => JSON.stringify(s));
const rows = [];
const context = {
  source: (id, url, title, evidence_scope, access='relevant_text_read') => ({id,url,title,evidence_scope,access}),
  claim: (claim, ids, confidence='high') => ({claim,source_ids:ids.split(' '),confidence}),
  add: (actor_id, body, leadership_summary, sources, claims, uncertainties=[]) => rows.push({
    actor_id, body:body.trim(),leadership_summary,sources,claims,uncertainties,
    status:'AUTHORED_1180_RESEARCH_READY_WITH_STATED_CAVEATS'
  })
};
vm.runInNewContext(authoring, context, {timeout:1000});
const expected=['denmark','portugal','poland','hungary','timurids','ireland','lit','norway','aragon','wales','kingdom_of_leon','kingdom_of_navarre','sweden','bohemia','serbia','bosnia','iceland'];
if (JSON.stringify(rows.map(r=>r.actor_id)) !== JSON.stringify(expected)) throw Error('Actor coverage/order');
const checks=rows.map(r=>{
  const words=r.body.match(/\S+/g).length;
  const paragraphs=r.body.split('\n\n').length;
  const ids=new Set(r.sources.map(s=>s.id));
  if (!r.claims.every(c=>c.source_ids.every(i=>ids.has(i)))) throw Error('Source reference '+r.actor_id);
  if (words<140 || words>190 || paragraphs!==3) throw Error(`${r.actor_id}: ${words} words, ${paragraphs} paragraphs`);
  return {actor_id:r.actor_id,words,paragraphs,claim_sources_resolve:true};
});
function write(file, data) { fs.writeFileSync(path.join(root,file),JSON.stringify(data,null,2)+'\n','utf8'); }
write('DESCRIPTIONS.json',rows);
write('REVIEW-NOTES.json',{
  schema:'dlva.playable-description-research-notes.v1',opening:'SUMMER1180',opening_day:null,actor_ids:expected,
  scope:'Player prose and supporting research only; no source-owner, native, UI, library or save edits.',
  prior_contract:'C:\\Users\\ian_c\\Documents\\Codex\\2026-11-02\\task\\fp-history-admission-contract-1180-20261110',
  interpretation:'Third paragraphs are authored strategic inference, not claims about mechanics, modifiers or predetermined later history.',
  conflicts:rows.filter(r=>r.uncertainties.length).map(r=>({actor_id:r.actor_id,uncertainties:r.uncertainties}))
});
const artifacts=['DESCRIPTIONS.json','REVIEW-NOTES.json'].map(file=>{
  const b=fs.readFileSync(path.join(root,file));
  return {file,sha256:crypto.createHash('sha256').update(b).digest('hex'),bytes:b.length};
});
const validation={
  schema:'dlva.playable-description-validation.v1',result:'PASS',checks,
  source_access:'Source access is described separately per source. Indexed passages are never represented as full-text access.',
  historical_validation:'Manual date/title review with material uncertainty retained. Not whole-entry certification or runtime testing.',
  artifacts
};
write('VALIDATION.json',validation);
process.stdout.write(JSON.stringify(validation,null,2)+'\n');
