"""Three bounded source-name additions. No actor creation, receiver edit or installation."""
from pathlib import Path
import hashlib
import json
import re

ROOT=Path(__file__).resolve().parent
PLAN='22ddfbad8e6620729015d872cd02f83fb000bd86ecc694b3e56e42f762e5ceeb'
TOKENS={'Ranulf':'Ranulf','de_Glanvill':'de Glanvill','fitz_Ralph':'fitz Ralph'}
PATHS=['data/descr_names.txt','data/text/english/names.txt','data/text/names.txt']

def pin(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def english_bounds(raw):
    ms=list(re.finditer(rb'^faction:[ \t]+england[ \t]*\n',raw,re.M))
    if len(ms)!=1:raise ValueError('English faction block must be unique')
    start=ms[0].start();m=re.search(rb'^faction:',raw[ms[0].end():],re.M)
    if not m:raise ValueError('Next name-pool faction boundary missing')
    return start,ms[0].end()+m.start()

def name_spans(raw):
    if b'\r' in raw:raise ValueError('Expected exact source LF format')
    start,end=english_bounds(raw);block=raw[start:end]
    headings={}
    for heading in ['characters','surnames','women']:
        found=list(re.finditer(rb'^[ \t]+'+heading.encode()+rb'[ \t]*\n',block,re.M))
        if len(found)!=1:raise ValueError('Ambiguous English name category')
        headings[heading]=found[0]
    if not headings['characters'].end()<headings['surnames'].start()<headings['women'].start():
        raise ValueError('Unexpected category order')
    existing={line.strip().replace(b' ',b'_').lower() for line in block.splitlines()}
    if any(t.encode().lower() in existing for t in TOKENS):raise ValueError('New English name already present')
    return [dict(offset=start+headings['surnames'].start(),old_hex='',new_hex=b'\t\tRanulf\n\n'.hex()),
            dict(offset=start+headings['women'].start(),old_hex='',new_hex=b'\t\tde Glanvill\n\t\tfitz Ralph\n\n'.hex())]

def localization_span(raw):
    if not raw.startswith(b'\xff\xfe') or len(raw)%2:raise ValueError('Expected exact UTF-16LE source')
    text=raw[2:].decode('utf-16le')
    keys=[key.casefold() for key in re.findall(r'^\{([^}\r\n]+)\}',text,re.M)]
    if any(t.casefold() in keys for t in TOKENS):raise ValueError('New localization key already present')
    prefix='' if text.endswith('\r\n') else '\r\n'
    added=prefix+''.join('{'+k+'}'+v+'\r\n' for k,v in TOKENS.items())
    return [dict(offset=len(raw),old_hex='',new_hex=added.encode('utf-16le').hex())]

def forward(raw,spans):
    result=raw
    offsets=[s['offset'] for s in spans]
    if len(offsets)!=len(set(offsets)):raise ValueError('Duplicate byte span')
    for s in sorted(spans,key=lambda s:s['offset'],reverse=True):
        pos=s['offset'];old=bytes.fromhex(s['old_hex']);new=bytes.fromhex(s['new_hex'])
        if type(pos) is not int or pos<0 or pos+len(old)>len(raw):raise ValueError('Byte span outside source')
        if result[pos:pos+len(old)]!=old:raise ValueError('Byte beforeimage mismatch')
        result=result[:pos]+new+result[pos+len(old):]
    return result

def inverse(raw,spans):
    converted=[];delta=0
    for s in sorted(spans,key=lambda s:s['offset']):
        old=bytes.fromhex(s['old_hex']);new=bytes.fromhex(s['new_hex'])
        converted.append(dict(offset=s['offset']+delta,old_hex=s['new_hex'],new_hex=s['old_hex']))
        delta+=len(new)-len(old)
    return forward(raw,converted)

def make_component(names,localization,plan):
    bases={PATHS[0]:names,PATHS[1]:localization,PATHS[2]:localization}
    targets=[];after={}
    for path,raw in bases.items():
        if pin(raw)!=plan['expected_manifest'][path]:raise ValueError('Source name provider differs from exact selected plan')
        spans=name_spans(raw) if path==PATHS[0] else localization_span(raw)
        post=forward(raw,spans)
        if inverse(post,spans)!=raw:raise ValueError('Inverse does not restore source')
        targets.append(dict(path=path,before=pin(raw),after=pin(post),spans=spans));after[path]=post
    component=dict(schema='dlva-byte-component/1',id='1180-three-site-name-dependencies-v1',targets=targets)
    return component,bases,after

def state(files,component):
    if (component.get('schema')!='dlva-byte-component/1' or len(component['targets'])!=3 or
        set(files)!=set(PATHS) or {t['path'] for t in component['targets']}!=set(PATHS)):
        raise ValueError('Exact three-provider component required')
    statuses=[]
    for target in component['targets']:
        actual=pin(files[target['path']])
        statuses.append('BEFORE' if actual==target['before'] else 'AFTER' if actual==target['after'] else 'UNKNOWN')
    if len(set(statuses))!=1 or statuses[0]=='UNKNOWN':raise ValueError('Partial or changed name-provider state')
    return statuses[0]

def compose(files,component,reverse=False):
    current=state(files,component);wanted='BEFORE' if reverse else 'AFTER'
    if current==wanted:return dict(files),'ALREADY_COMPLETE'
    output={}
    for target in component['targets']:
        result=(inverse if reverse else forward)(files[target['path']],target['spans'])
        if pin(result)!=target['before' if reverse else 'after']:raise ValueError('Byte span output does not match declared pin')
        output[target['path']]=result
    if state(output,component)!=wanted:raise ValueError('Name provider composition incomplete')
    return output,'COMPOSED_SOURCE_ONLY'

def load():
    receipt=json.loads((ROOT/'SOURCE-RECEIPT.json').read_bytes())
    for row in receipt['files']:
        b=(ROOT/row['capture']).read_bytes()
        if pin(b)!=dict(bytes=row['bytes'],sha256=row['sha256']):raise ValueError('Captured input changed')
    planb=(ROOT/'inputs/CONTROL-PLAN.json').read_bytes()
    if pin(planb)['sha256']!=PLAN:raise ValueError('Wrong selected source plan')
    return (ROOT/'inputs/descr_names.txt').read_bytes(),(ROOT/'inputs/names.txt').read_bytes(),json.loads(planb)

def build(out):
    component,before,after=make_component(*load());out=Path(out)
    if out.exists():raise ValueError('Refusing existing output')
    out.mkdir(parents=True)
    for path,raw in after.items():
        target=out/'native'/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
    (out/'COMPONENT.json').write_text(json.dumps(component,indent=2)+'\n',encoding='utf-8')
    manifest=dict(status='SOURCE_NAME_SUPPORT_COMPLETE_NOT_NATIVE_QUALIFICATION',source_plan_sha256=PLAN,
                  targets={t['path']:dict(before=t['before'],after=t['after']) for t in component['targets']},
                  new_tokens=TOKENS,new_English_given_name_entries=1,new_English_surname_entries=2,
                  added_localization_keys_per_provider=3,original_entries_duplicates_and_order_preserved=True,
                  faction_keys_unchanged=True,actors_armies_bodyguards_and_family_records_changed=False,
                  English_generated_name_pool_may_now_select_new_entries=True,
                  compiled_localization_cache_and_effective_provider='UNQUALIFIED; no cache paths guessed or deleted',
                  frozen_profile_support='NEW_DISTINCT_PROFILE_AND_PLAN_REQUIRED; do not refresh BASIC650/towns2 pins',
                  installed_target=None,native_execution=False)
    (out/'RECEIPT.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    return manifest

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True)
    print(json.dumps(build(ap.parse_args().out),indent=2))
