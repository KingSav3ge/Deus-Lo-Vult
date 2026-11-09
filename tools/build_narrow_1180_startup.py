"""Pinned, reversible 1180 startup source preparation. No runtime activation."""
import argparse
import base64
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
import re

NEGATIVE_RULE = "Seat_of_Power_teutons_02a"

NEGATIVE_SHA = "6c52759aed9e5e760a13831245d1cdd09246f201802b856e22db18efe29baee5"

THORN = re.compile(rb"^(Condition|and|or)\s+(not\s+)?(SettlementName|I_SettlementOwner)\s+Thorn(?:\s*=\s*([A-Za-z_]+))?$")

EDUCATION = ('Graduation_Day Become_Student Student_Trigger_m Student_Trigger_g Student_Trigger1 Student_Trigger2 '
 'No_Education_1 No_Education_2 No_Education_2a No_Education_3 No_Education_3a '
 'No_Education_Penalties_1 No_Education_Penalties_2 No_Education_Penalties_3 No_Education_Penalties_4').split()

NATIONS = ('Armenian Danish Egyptian English Flemish French Georgian Greek HRE Hungarian Irish Kievan Lithuanian '
 'Milanese Moorish Norwegian Polish Portuguese Russian Scottish Sicilian Spanish Turkish Venetian').split()

GROUPS = {'education':EDUCATION,
 'royal_references':['Royal_Relation_'+n+'_CharacterComesOfAge_Father' for n in NATIONS]+['princess_mom_was_bitch_'+str(n) for n in (1,2,3)],
 'bb_cleanup':['AI_General_Command_Adopted','AI_General_Authority_Adopted'],
 'ku_language':['agent63'], 'roc_fortification':['loyalty_check5','loyalty_check6','loyalty_check7']}

def need(ok, why):
    if not ok: raise ValueError(why)

def meta(raw): return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}

def active_lines(raw):
    return [line.split(b';',1)[0].strip() for line in raw.splitlines() if line.split(b';',1)[0].strip()]

def records(raw):
    starts=list(re.finditer(rb'(?m)^[ \t]*(Trait|Ancillary|Trigger)[ \t]+([^ \t\r\n;]+)',raw))
    result=[]
    for n,m in enumerate(starts):
        end=starts[n+1].start() if n+1<len(starts) else len(raw)
        result.append({'kind':m[1].decode(),'name':m[2].decode('ascii'), 'start':m.start(), 'end':end,'raw':raw[m.start():end]})
    return result

def source_namespace(defs,scene):
    starts=list(re.finditer(rb'(?m)^([A-Za-z][A-Za-z0-9_]*)[ \t]*\r?$',defs))
    regions={}; settlements={}
    for n,m in enumerate(starts):
        end=starts[n+1].start() if n+1<len(starts) else len(defs)
        lines=active_lines(defs[m.end():end]); lines=[s for s in lines if not s.startswith(b'legion:')]
        need(lines,'Definition has no settlement token')
        name=lines[0].decode('ascii'); region=m[1].decode()
        need(region not in regions,'Duplicate region definition')
        regions[region]=name; settlements.setdefault(name,[]).append(region)
    need(len(regions)==1813,'Current fixed native definition count changed')
    need(not any(s.casefold()=='thorn' for s in settlements),'Thorn now bound; restore/review instead')
    keys=re.findall(rb'(?m)^[ \t]*region[ \t]+([^ \t\r\n;]+)',scene)
    need(len(keys)==1613 and len(set(keys))==1613,'Optimized scene settlement namespace changed')
    need(all(key.decode() in regions for key in keys),'Scenario region does not resolve')
    starts=list(re.finditer(rb'(?m)^faction[ \t]+([a-z][a-z0-9_]*)[ \t]*,',scene))
    sections={m[1].decode():scene[m.start():starts[n+1].start() if n+1<len(starts) else len(scene)] for n,m in enumerate(starts)}
    need(len(sections)==93 and 'teutons' in sections,'Actor namespace changed')
    body=sections['teutons']
    need(re.search(rb'(?m)^dead_until_resurrected[ \t]*\r?$',body),'Teutonic reserve state changed')
    need(not re.search(rb'(?m)^[ \t]*(?:character|settlement)(?:[ \t,]|\r?$)',body),'Teutons active; review changed context')
    return {'native_region_definitions':len(regions),'settlement_name_tokens':len(settlements),
            'scenario_settlements':len(keys),'actors':len(sections),'Thorn_defined':False,
            'teutons':'dead_until_resurrected; no native actor or holding',
            'scoped_hanse_names':{name:len(settlements.get(name,[])) for name in ('London','Antwerp','Hamburg','Stettin','Thorn','Riga','Oslo')}}

def condition_review(raw):
    lines=active_lines(raw)
    need([s.split(None,1)[1] for s in lines if s.startswith(b'WhenToTest ')]==[b'CharacterTurnEnd'],'Unexpected event')
    cond=[s for s in lines if re.match(rb'^(?:Condition|and|or)\b',s)]
    need(cond and cond[0].startswith(b'Condition '),'Condition head required')
    need(all(s.startswith(b'and ') for s in cond[1:]),'Only a flat AND chain is qualified')
    need(not any(re.search(rb'\b(?:or|xor)\b|[()]',s,re.I) for s in cond),'Mixed expression needs review')
    refs=[(n,THORN.fullmatch(s)) for n,s in enumerate(cond) if re.search(rb'\b(?:SettlementName|I_SettlementOwner)\s+Thorn\b',s)]
    need(len(refs)==1 and refs[0][1] is not None,'One exact Thorn predicate required')
    n,m=refs[0]
    return {'predicate':m[3].decode(),'polarity':'negative' if m[2] else 'positive','operator':m[1].decode(),
            'conjunct_index':n,'conditions':[s.decode('ascii') for s in cond],'other_conjuncts':len(cond)-1}

def apply_ops(raw,ops):
    ops=sorted(ops,key=lambda op:op['start']); at=0; chunks=[]
    for op in ops:
        need(op['start']>=at and raw[op['start']:op['end']]==op['before'],'Edit overlap/preimage differs')
        chunks.extend([raw[at:op['start']],op['after']]);at=op['end']
    result=b''.join(chunks)+raw[at:]
    restored=[];at=0;delta=0
    for op in ops:
        start=op['start']+delta; end=start+len(op['after'])
        need(result[start:end]==op['after'],'Inverse candidate mismatch')
        restored.extend([result[at:start],op['before']]);at=end
        delta+=len(op['after'])-len(op['before'])
    need(b''.join(restored)+result[at:]==raw,'Whole-file inverse differs')
    return result

def mandatory_preservation(before,after):
    b={r['name']:r['raw'] for r in records(before) if r['kind']=='Trigger'}
    a={r['name']:r['raw'] for r in records(after) if r['kind']=='Trigger'}
    result={}
    for group,names in GROUPS.items():
        need(all(name in b and name in a and b[name]==a[name] for name in names),'Mandatory group changed: '+group)
        result[group]={'programs':len(names),'all_byte_exact':True}
    return result

def population(scene):
    headers=list(re.finditer(rb'(?m)^[ \t]*settlement(?:[ \t]+castle)?[ \t]*\r?$',scene));rows=[]
    for m in headers:
        start=scene.find(b'{',m.end());need(start>=0,'Settlement body absent')
        depth=0;end=None
        for n in range(start,len(scene)):
            if scene[n]==123:depth+=1
            elif scene[n]==125:
                depth-=1
                if depth==0:end=n+1;break
        need(end is not None,'Settlement body unterminated')
        block=scene[m.start():end]; values={}
        for key in ('region','level','population'):
            found=re.findall(rb'(?m)^[ \t]*'+key.encode()+rb'[ \t]+([^\r\n;]+)',block)
            need(len(found)==1,'Population field ambiguous');values[key]=found[0].strip().decode()
        rows.append(values)
    offenders=[r for r in rows if r['level']=='village' and int(r['population'])>1500]
    need(len(offenders)==1 and offenders[0]['region']=='Chilapan_Milli_province' and offenders[0]['population']=='1600','Population scope changed')
    before=sum(int(r['population']) for r in rows)
    return {'settlements':len(rows),'native_population_total_before':before,'native_population_total_after_1600_to_1500':before-100,
            'native_population_reduction':100,'village_offenders':offenders,'authoring_residual':100,
            'native_total_conserved':False,'residual_metadata_is_not_native_population':True,
            'other_1600_levels':dict(Counter(r['level'] for r in rows if r['population']=='1600')),
            'clock_tokens':[x.decode() for x in re.findall(rb'(?m)^timescale\s+([^\s;]+)',scene)]}

pin = meta

def piece_size(p):return p[2]-p[1] if p[0]=='original' else len(p[1])

def split_pieces(pieces,position):
 need(type(position)is int and position>=0,'Invalid split position')
 left=[];at=0
 for n,p in enumerate(pieces):
  size=piece_size(p)
  if position<=at+size:
   cut=position-at;right=[]
   if p[0]=='original':
    if cut:left.append(('original',p[1],p[1]+cut))
    if cut<size:right.append(('original',p[1]+cut,p[2]))
   else:
    if cut:left.append(('literal',p[1][:cut]))
    if cut<size:right.append(('literal',p[1][cut:]))
   return left,right+pieces[n+1:]
  left.append(p);at+=size
 need(position==at,'Split beyond current image');return left,[]

def apply_piece_edits(pieces,edits):
 for e in sorted(edits,key=lambda e:e['offset'],reverse=True):
  before=base64.b64decode(e['before_b64'],validate=True);after=base64.b64decode(e['after_b64'],validate=True)
  left,tail=split_pieces(pieces,e['offset']);discard,right=split_pieces(tail,len(before))
  pieces=left+([('literal',after)] if after else [])+right
 return pieces

def coalesced_spans(original,pieces):
 spans=[];at=0;pending=b''
 for p in pieces:
  if p[0]=='literal':pending+=p[1];continue
  start,end=p[1:];need(start>=at,'Original piece reordered')
  if pending or start>at:
   spans.append({'offset':at,'old_hex':original[at:start].hex(),'new_hex':pending.hex()})
  pending=b'';at=end
 if pending or at<len(original):spans.append({'offset':at,'old_hex':original[at:].hex(),'new_hex':pending.hex()})
 return spans

def replay(raw,spans):
 at=0;out=[]
 for s in sorted(spans,key=lambda s:s['offset']):
  old,new=bytes.fromhex(s['old_hex']),bytes.fromhex(s['new_hex']);offset=s['offset']
  need(offset>=at and raw[offset:offset+len(old)]==old,'Replay overlap/preimage')
  out.extend((raw[at:offset],new));at=offset+len(old)
 return b''.join(out)+raw[at:]

def inverse(spans):
 result=[];shift=0
 for s in sorted(spans,key=lambda s:s['offset']):
  result.append({'offset':s['offset']+shift,'old_hex':s['new_hex'],'new_hex':s['old_hex']})
  shift+=(len(s['new_hex'])-len(s['old_hex']))//2
 return result


TRAITS = 'data/export_descr_character_traits.txt'
ANCILLARIES = 'data/export_descr_ancillaries.txt'
SCENE = 'data/world/maps/campaign/imperial_campaign/descr_strat.txt'
DEFINITIONS = 'data/world/maps/base/descr_regions.txt'
FOUNDATION = 'f68466a898a38039d4e1220da4d51bda02cf48c539fc5b8e79590c99836cb4cb'
POLICY_SHA = 'aabee99c636a99c3bc846d8edbcc7464d5ab409a95301d430e1851707027539d'
CORE_COMPONENT_SHA = '1d5fb9995e672e185f129d56d537646f7e571742ab552b86b83021e6230ce07a'
BINDING_SHA = '059ea7c9b03e57965c275fefc7512eb096c35ffa13a23f9a24bb4d626064f469'
INPUTS = {
 TRAITS: {'bytes':1079022,'sha256':'3ded527b79edd2f0a27914ec9c2176fb6a022a35fba0e57b8eeb53b37c99aeaf'},
 ANCILLARIES: {'bytes':938257,'sha256':'20669b5898383ca3fa78c6da8669311a93898c111e9f90e967c60dc849a6179d'},
 SCENE: {'bytes':333089,'sha256':'602170967759d3e269d06ba1bbc77b0d5b288d74cd1b82e5ddf0e477a57cabdf'},
 DEFINITIONS: {'bytes':471404,'sha256':'aabd166ff943668975ea5555fa823da5bae3498f91edfcb676b1b5b8385a04bc'},
}
CORE_PIN = {'bytes':1079683,'sha256':'30d975e429f7c1d2c60b47df05b9b66bf54dc514a5617984641eaf3b7a774bb5'}
OUTPUTS = {
 TRAITS:{'bytes':1078837,'sha256':'f7fa8a3593470e0c97d864f23d1ea0e2c032e347834b4899849712781a22c96b'},
 ANCILLARIES:{'bytes':740729,'sha256':'037c5e3f5b03ca1d6525f2a1ba4f924209a917a767d9a49f000e1c72ecbb5a2e'},
 SCENE:{'bytes':333089,'sha256':'8f0cf417fb42589a253ebf02d667f7a6f0aef4c427722f7f298b18c330a30231'},
}


def narrow(raw, native_path, proposal):
    """Hold complete impossible positive programs; simplify only qualified cleanup."""
    selected={r['trigger']:r for r in proposal['positive_hold_rows'] if r['native_path']==native_path}
    expected_count=2 if native_path==TRAITS else 346
    need(len(selected)==expected_count,'Positive hold policy count changed')
    triggers={r['name']:r for r in records(raw) if r['kind']=='Trigger'}
    ops=[]; held=[]; distribution=Counter()
    for name,row in selected.items():
        need(name in triggers,'Pinned positive trigger missing: '+name)
        rec=triggers[name];payload=rec['raw'];need(meta(payload)==row['payload'],'Positive payload differs: '+name)
        review=condition_review(payload);need(review['polarity']=='positive','Positive guard polarity differs')
        distribution[review['predicate']+'|positive']+=1
        ops.append({'start':rec['start'],'end':rec['end'],'before':payload,'after':b''})
        held.append({'native_path':native_path,'trigger':name,'action':'hold_complete_unreachable_positive_rule',
          'source_offset':rec['start'],'payload':meta(payload),'payload_base64':base64.b64encode(payload).decode(),
          'condition':review,'restore':'Use exact inverse spans only on the matching postimage; no whole-file overwrite of later edits'})
    if native_path==TRAITS:
        spec=proposal['cleanup_simplification'];rec=triggers.get(NEGATIVE_RULE)
        need(rec is not None and meta(rec['raw'])==spec['before_rule'],'Qualified negative cleanup differs')
        review=condition_review(rec['raw'])
        need(review['predicate']=='SettlementName' and review['polarity']=='negative' and review['operator']=='and' and review['other_conjuncts']==4,'Negative cleanup grammar/context changed')
        removed=base64.b64decode(spec['exact_removed_conjunct_base64'],validate=True)
        need(removed==b'\tand not SettlementName Thorn\r\n' and meta(removed)==spec['removed_conjunct'],'Negative line differs')
        at=spec['relative_rule_offset'];need(rec['raw'][at:at+len(removed)]==removed and rec['raw'].count(removed)==1,'Negative line position differs')
        changed=rec['raw'][:at]+rec['raw'][at+len(removed):]
        need(meta(changed)==spec['after_rule'],'Negative cleanup postimage differs')
        remaining=[s.decode('ascii') for s in active_lines(changed) if re.match(rb'^(?:Condition|and|or)\b',s)]
        need(remaining==spec['guards_after'] and spec['effect_after'].encode() in active_lines(changed),'Remaining cleanup guards/effect changed')
        ops.append({'start':rec['start']+at,'end':rec['start']+at+len(removed),'before':removed,'after':b''})
        held.append({'native_path':native_path,'trigger':NEGATIVE_RULE,'action':'remove_true_negative_location_conjunct',
          'source_offset':rec['start'],'payload':meta(rec['raw']),'payload_base64':base64.b64encode(rec['raw']).decode(),
          'removed_span_offset':rec['start']+at,'removed_span':meta(removed),'removed_span_base64':base64.b64encode(removed).decode(),
          'after_rule':meta(changed),'condition':review})
    result=apply_ops(raw,ops)
    need(not any(THORN.fullmatch(s) for s in active_lines(result)),'Active Thorn predicate remains')
    before_defs=[(r['kind'],r['name'],r['raw']) for r in records(raw) if r['kind']!='Trigger']
    after_defs=[(r['kind'],r['name'],r['raw']) for r in records(result) if r['kind']!='Trigger']
    need(before_defs==after_defs,'Definition bytes changed')
    return result,held,ops


def repair_population(raw):
    evidence=population(raw);matches=[]
    for header in re.finditer(rb'(?m)^[ \t]*settlement(?:[ \t]+castle)?[ \t]*\r?$',raw):
        start=raw.find(b'{',header.end());depth=0;end=None
        for n in range(start,len(raw)):
            if raw[n]==123:depth+=1
            elif raw[n]==125:
                depth-=1
                if depth==0:end=n+1;break
        need(end is not None,'Unclosed settlement')
        block=raw[start:end]
        if re.search(rb'(?m)^[ \t]*region[ \t]+Chilapan_Milli_province[ \t]*\r?$',block):
            pm=list(re.finditer(rb'(?m)^[ \t]*population[ \t]+(1600)[ \t]*\r?$',block));need(len(pm)==1,'Population token changed')
            m=pm[0];matches.append({'start':start+m.start(1),'end':start+m.end(1),'before':b'1600','after':b'1500'})
    need(len(matches)==1,'Population region receiver changed')
    result=apply_ops(raw,matches)
    need(re.findall(rb'(?m)^timescale\s+([^\s;]+)',result)==[b'0.50'],'Calendar changed; quarterly activation is separate')
    return result,matches,evidence


def ops_spans(ops):
    return [{'offset':o['start'],'old_hex':o['before'].hex(),'new_hex':o['after'].hex()} for o in sorted(ops,key=lambda x:x['start'])]


def hex_edits(spans):
    return [{'offset':s['offset'],'before_b64':base64.b64encode(bytes.fromhex(s['old_hex'])).decode(),
             'after_b64':base64.b64encode(bytes.fromhex(s['new_hex'])).decode()} for s in spans]


def serialized(value):return (json.dumps(value,indent=2)+'\n').encode('utf-8')


def write_new(path,raw):
    need(not path.exists(),'Preserve existing output: '+str(path));path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as handle:need(handle.write(raw)==len(raw),'Short output write')
    need(path.read_bytes()==raw,'Readback differs: '+str(path))


def build(source_image, required_base, proposal_path, output):
    source_image,required_base,proposal_path,output=map(lambda p:Path(p).resolve(),(source_image,required_base,proposal_path,output))
    need(not output.exists(),'Preserve existing output directory')
    for protected in (source_image,required_base):
        need(not output.is_relative_to(protected) and not protected.is_relative_to(output),'Output overlaps an input')
    readset={};buffers={}
    def read(path,expected=None,sha=None):
        data=path.read_bytes();p=meta(data)
        if expected is not None:need(p==expected,'Input pin differs: '+str(path))
        if sha is not None:need(p['sha256']==sha,'Input hash differs: '+str(path))
        readset[str(path)]=p;buffers[path]=data;return data
    receipt_raw=read(source_image/'BUILD-RECEIPT.json',sha=FOUNDATION)
    foundation=json.loads(receipt_raw)['final_manifest']
    for name,p in INPUTS.items():need(foundation.get(name)==p,'Foundation manifest identity differs: '+name)
    src={name:read(source_image/name,p) for name,p in INPUTS.items()}
    namespace=source_namespace(src[DEFINITIONS],src[SCENE])
    proposal=json.loads(read(proposal_path,sha=POLICY_SHA))
    core_component=json.loads(read(required_base/'REQUIRED-CORE-EDCT-COMPONENT.json',sha=CORE_COMPONENT_SHA))
    binding=json.loads(read(required_base/'REQUIRED-BASE-BINDING-RECEIPT.json',sha=BINDING_SHA))
    core=read(required_base/'payload'/TRAITS,CORE_PIN)
    need(core_component['schema']=='dlva-byte-component/1' and len(core_component['targets'])==1,'Core component target contract differs')
    ct=core_component['targets'][0]
    need(ct['path']==TRAITS and ct['before']==INPUTS[TRAITS] and ct['after']==CORE_PIN,'Core pre/post binding differs')
    need(replay(src[TRAITS],ct['spans'])==core,'Core rebase does not reproduce physical receiver')
    need(len(binding['required_programs_preserved'])==48 and binding['core_has_player_toggles'] is False,'Required mechanics binding differs')
    finals={};archives=[];thorn_ops={};targets=[]
    for target,raw in ((TRAITS,core),(ANCILLARIES,src[ANCILLARIES])):
        finals[target],rows,thorn_ops[target]=narrow(raw,target,proposal);archives.extend(rows)
    preservation=mandatory_preservation(core,finals[TRAITS])
    core_programs={r['name']:r['raw'] for r in records(core) if r['kind']=='Trigger'}
    final_programs={r['name']:r['raw'] for r in records(finals[TRAITS]) if r['kind']=='Trigger'}
    for name,expected_sha in binding['required_programs_preserved'].items():
        need(name in core_programs and name in final_programs and meta(core_programs[name])['sha256']==expected_sha and final_programs[name]==core_programs[name],'Required program changed: '+name)
    finals[SCENE],pop_ops,population_evidence=repair_population(src[SCENE])
    pieces=apply_piece_edits([('original',0,len(src[TRAITS]))],hex_edits(ct['spans']))
    pieces=apply_piece_edits(pieces,hex_edits(ops_spans(thorn_ops[TRAITS])))
    spans={TRAITS:coalesced_spans(src[TRAITS],pieces),ANCILLARIES:ops_spans(thorn_ops[ANCILLARIES]),SCENE:ops_spans(pop_ops)}
    for target in (TRAITS,ANCILLARIES,SCENE):
        need(meta(finals[target])==OUTPUTS[target],'Golden postimage differs: '+target)
        need(replay(src[target],spans[target])==finals[target] and replay(finals[target],inverse(spans[target]))==src[target],'Whole original-preimage inverse differs: '+target)
        targets.append({'path':target,'before':meta(src[target]),'after':meta(finals[target]),'spans':spans[target]})
    need(sum(r['action'].startswith('hold_complete') for r in archives)==348,'Complete hold total differs')
    before_hanse=[r for r in records(src[ANCILLARIES]) if r['kind']=='Trigger' and r['name'].startswith('H_Hanse')]
    after_hanse=[r for r in records(finals[ANCILLARIES]) if r['kind']=='Trigger' and r['name'].startswith('H_Hanse')]
    need(len(before_hanse)==595 and len(after_hanse)==255,'Hanse scope changed')
    # Fixed namespace truth table; this is not observed engine missing-name semantics.
    need(all(all((g[0],not False,g[1],g[2],g[3]))==all(g) for g in itertools.product((False,True),repeat=4)),'Negative simplification proof differs')
    for path,data in buffers.items():need(path.read_bytes()==data,'Input drift before output: '+str(path))
    component={'schema':'dlva-byte-component/1','id':'narrow-startup-required-core-1180-01','targets':targets}
    restoration={'schema':'dlva-thorn-held-restoration/1','source_receipt_sha256':FOUNDATION,'policy_sha256':POLICY_SHA,
      'core_receiver':CORE_PIN,'rules':archives,'whole_source_inverse':{t['path']:inverse(t['spans']) for t in targets},
      'restore_warning':'Inverse requires exact component postimage; retain held bytes and re-review if Thorn or future scenarios change. No overwrite of unique edits.'}
    payloads={str(Path('payload')/name):data for name,data in finals.items()}
    payloads['STARTUP-COMPONENT.json']=serialized(component)
    payloads['HELD-THORN-RESTORATION.json']=serialized(restoration)
    output.mkdir(parents=True)
    for name,data in payloads.items():write_new(output/name,data)
    need(all((output/name).read_bytes()==data for name,data in payloads.items()),'Output changed before receipt')
    for path,data in buffers.items():need(path.read_bytes()==data,'Input drift after output')
    result={'schema':'dlva-narrow-startup-build/1','status':'SOURCE_POSTIMAGES_READBACK_VERIFIED_NATIVE_UNRUN',
      'source_receipt_sha256':FOUNDATION,'readset':readset,'outputs':{name:meta(data) for name,data in payloads.items()},
      'namespace':namespace,'positive_complete_program_holds':348,'negative_location_conjunct_simplifications':1,
      'required_programs_preserved':binding['required_programs_preserved'],'required_groups':preservation,
      'population':population_evidence,'calendar':'0.50 unchanged;0.25 must be separately admitted',
      'hanse_programs':{'before':595,'after':255,'held':340,'positive_guards_never_weakened':True},
      'title_limitation':'Three Thorn-dependent title-grant paths held; all700 ancillary definitions and remaining title behavior preserved. Features intent admission remains required.',
      'composition':'Replace separate Core EDCT with this net3ded-to-f7fa component. EDA starts206; root titlecase2spans disjoint. Scene starts60217; root resource insertion/contextEOF disjoint.',
      'native_test':False,'historical_completion':False,'global_consumer_audit':False,
      'not_included':['newtowns/aliases','other89 unmatched-name rewrite','quarterly calendar activation','resource insertion','context EOF loader','EDA titlecase corrections']}
    write_new(output/'BUILD-RECEIPT.json',serialized(result))
    return result


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source-image',type=Path,required=True)
    ap.add_argument('--required-base',type=Path,required=True)
    ap.add_argument('--policy',type=Path,default=Path(__file__).resolve().parents[1]/'integration/narrow-startup/THORN-POLICY.json')
    ap.add_argument('--output-new',type=Path,required=True)
    args=ap.parse_args();result=build(args.source_image,args.required_base,args.policy,args.output_new)
    print(json.dumps({'status':result['status'],'positive_holds':result['positive_complete_program_holds'],'outputs':result['outputs']}))


if __name__=='__main__':main()
