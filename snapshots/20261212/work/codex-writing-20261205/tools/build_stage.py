"""Build a stage of the Codex 12-05 writing pass on the LIVE english text files.
Usage: py -3.13 build_stage.py   -> writes ../stage/files/*.txt, ../stage/MANIFEST.json, ../stage/report/*.tsv"""
import csv,os,re,json,hashlib,shutil,collections
from txtlib import ENG,load,value,sha,KEYRE
HERE=os.path.dirname(os.path.abspath(__file__)); IN=os.path.join(HERE,'..','in'); ST=os.path.join(HERE,'..','stage')
def rd(p,d): return list(csv.DictReader(open(os.path.join(IN,p),encoding='utf-8-sig',newline=''),delimiter=d))
SIG_HOLD={r['dictionary'] for r in rd('drafts/signature-unit-review-20261205.tsv','\t')}
rows=[]  # (pkg,file,key,new,expected_hash or None,hold_reason or '')
for r in rd('copyedits.tsv','\t'): rows.append(('copyedits',r['file'],r['key'],r['new_text'],r['expected_value_utf8_sha256'],''))
for r in rd('iface/english-interface-and-events-reviewed.tsv','\t'):
    rows.append(('interface',r['file'],r['key'],r['new_text'],r['source_value_utf8_sha256'],'' if r['status']=='DRAFT' else r['status']))
for r in rd('picker/dlva-faction-picker-all-187.tsv','\t'):
    hold=r['status'] if r['status'].startswith('HOLD') else ('HOLD_REVIEW_STATUS_FACTIONS_LEFT_LIVE_TEXT' if r['status'] in ('REVIEW_AUTHORITY_OR_LAYOUT','DRAFT_OPENING_HISTORICAL_REVIEW') else '')
    rows.append(('picker',r['file'],r['key'],r['new_text'],r['export_value_utf8_sha256'] or None,hold))
for r in rd('recovered/unit-description-touch-up.csv',','): rows.append(('units_recovered','export_units.txt',r['key'],r['text'],None,''))
for r in rd('drafts/codex-unit-text-20261205.csv',','): rows.append(('units_new','export_units.txt',r['key'],r['text'],None,''))
for r in rd('drafts/codex-signature-unit-text-20261205.csv',','):
    base=re.sub(r'_descr(_short)?$','',r['key'])
    rows.append(('units_signature','export_units.txt',r['key'],r['text'],None,'HOLD_SIGNATURE_REVIEW' if base in SIG_HOLD else ''))
for r in rd('recovered/building-description-touch-up.csv',','): rows.append(('buildings_recovered','export_buildings.txt',r['key'],r['text'],None,''))
for r in rd('drafts/codex-building-text-20261205.csv',','): rows.append(('buildings_draft','export_buildings.txt',r['key'],r['text'],None,''))
for r in rd('../in2/DLVA-MENU-ADVICE-TRAITS-MAP-20261205/DELTA.tsv','\t'):
    st=r['status']
    rows.append(('menu_advice_traits',r['file'],r['key'],r['new_value_with_source_whitespace'].strip(),r['source_value_utf8_sha256'],('HOLD_VOICED_ADVICE_KEEP_TEXT_MATCHING_AUDIO' if r['file']=='export_advice.txt' else '') if st=='READY_FOR_SOURCE_REVIEW' else 'HOLD_'+st))
for r in rd('drafts/codex-character-and-court-text-20261205.tsv','\t'):
    rows.append(('character_court',r['file'],r['key'],r['new_text'],None,'' if r['status']=='DRAFT' else r['status']))
MECH=re.compile(r'happiness|happy|loyal|law\b|trade|income|growth|grow|convert|health|movement|speed|priest|imam|agent|retrain|mercenar|recruit|upkeep|unrest|public order|population|[+-]\s?\d|\d\s?%',re.I)
BR=chr(92)+'n'+chr(92)+'n'   # literal backslash-n pair as used in the game text
def stat_prefix(t):
    i=t.find(BR)
    if 0<i<=200 and ':' in t[:i] and re.search(r'[+-]\d',t[:i]): return t[:i]
    return None
def lint(t):
    t=re.sub(r'  +',' ',t); t=re.sub(r' +([.,;:!?])',lambda m:m.group(1),t); return t.strip()
def refine(pkg,k,cur,new):
    why=''
    if pkg.startswith('buildings') and k.endswith('_desc_short') and MECH.search(cur): return cur,'KEEP_LIVE'
    if pkg=='units_signature':
        m=stat_prefix(cur)
        if m and not stat_prefix(new): new=m+BR+new; why='kept stat line'
    n2=lint(new) if pkg!='advice_restore' else new
    if n2!=new: new=n2; why=(why+'; ' if why else '')+'whitespace lint'
    return new,why
TOK=re.compile(r'%[A-Za-z]|\n|\{[^}]*\}')
files={}; out=collections.defaultdict(list); applied=collections.defaultdict(dict)
# Ian 12-07: voiced advice keeps its original text so it matches the recorded voice.
# Rows from the first install that reworded export_advice are restored from that install's backup.
_bk=os.path.join(HERE,'..','backup-20261207T204155Z','export_advice.txt')
_bl,_be=load(_bk)
for i,(pkg,f,k,new,h,hold) in enumerate(rows):
    if f=='export_advice.txt' and pkg in ('copyedits','interface') and not hold:
        orig=value(_bl,_be[k][-1]); orig=orig[1:] if orig.startswith(('\t',' ')) else orig
        rows[i]=('advice_restore',f,k,orig,None,'')
for pkg,f,k,new,h,hold in rows:
    rec=dict(pkg=pkg,file=f,key=k,new_text=new)
    if hold: out['held'].append(rec|{'reason':hold}); continue
    p=os.path.join(ENG,f)
    if not os.path.exists(p): out['skipped'].append(rec|{'reason':'NO_LIVE_FILE'}); continue
    if f not in files: files[f]=load(p)
    lines,ent=files[f]
    if k not in ent: out['skipped'].append(rec|{'reason':'KEY_NOT_IN_LIVE_FILE'}); continue
    spans=ent[k]; cur=value(lines,spans[-1])
    if cur.strip()==new.strip(): out['unchanged'].append(rec); continue
    multi=any(e-s>1 for s,e in spans)
    if multi and pkg.startswith('buildings') and len(spans)==1 and not re.search(r'%[A-Za-z]',cur): pass
    elif multi: out['mismatch'].append(rec|{'reason':'LIVE_VALUE_SPANS_SEVERAL_LINES','live':cur[:300]}); continue
    if h and sha(cur)!=h: out['mismatch'].append(rec|{'reason':'HASH_DIFFERS','live':cur[:300]}); continue
    if '\n' in new or '\r' in new or '\t' in new: out['skipped'].append(rec|{'reason':'RAW_CONTROL_CHAR'}); continue
    curv=cur[1:] if cur.startswith(('\t',' ')) else cur
    if collections.Counter(re.findall(r'%[A-Za-z]',curv))!=collections.Counter(re.findall(r'%[A-Za-z]',new)):
        out['mismatch'].append(rec|{'reason':'SUBSTITUTION_TOKENS_DIFFER','live':cur[:300]}); continue
    new2,why=refine(pkg,k,curv,new)
    if why=='KEEP_LIVE': out['refined'].append(rec|{'action':'kept live text (gameplay effects)','live':curv[:300]}); continue
    if why: out['refined'].append(rec|{'action':why,'final':new2[:300]}); new=new2
    if (f,k) in applied and applied[(f,k)]!=new: out['mismatch'].append(rec|{'reason':'CONFLICTING_DUPLICATE_ROW'}); continue
    if curv==new: out['unchanged'].append(rec); continue
    applied[(f,k)]=new
    for s,e in spans:
        l=lines[s]; cr='\r' if l.endswith('\r') else ''
        m=KEYRE.match(l); rest=l[m.end():]
        sep=rest[0] if rest[:1] in ('\t',' ') else ''
        lines[s]='{'+k+'}'+sep+new+cr
        for i in range(s+1,e): lines[i]=None
    out['merged'].append(rec|{'old':curv[:300],'collapsed_lines':str(sum(e-s-1 for s,e in spans))})
if os.path.exists(ST): shutil.rmtree(ST)
os.makedirs(os.path.join(ST,'files')); os.makedirs(os.path.join(ST,'report'))
man={'live_dir':ENG,'files':{}}
touched={r['file'] for r in out['merged']}
for f in sorted(touched):
    lines,_=files[f]; p=os.path.join(ENG,f); lines=[l for l in lines if l is not None]
    data=b'\xff\xfe'+'\n'.join(lines).encode('utf-16-le')
    open(os.path.join(ST,'files',f),'wb').write(data)
    # re-parse check
    l2,e2=load(os.path.join(ST,'files',f)); l1,e1=load(p)
    assert set(e1)==set(e2),f
    man['files'][f]={'live_sha256':hashlib.sha256(open(p,'rb').read()).hexdigest(),'stage_sha256':hashlib.sha256(data).hexdigest(),'merged':sum(1 for r in out['merged'] if r['file']==f)}
for kind,lst in out.items():
    cols=list(dict.fromkeys(c for r in lst for c in r))
    with open(os.path.join(ST,'report',kind+'.tsv'),'w',encoding='utf-8',newline='') as fh:
        w=csv.DictWriter(fh,cols,delimiter='\t'); w.writeheader(); w.writerows(lst)
summ={k:collections.Counter(r['pkg'] for r in v) for k,v in out.items()}
man['summary']={k:dict(v) for k,v in summ.items()}
json.dump(man,open(os.path.join(ST,'MANIFEST.json'),'w'),indent=1)
for k,v in summ.items(): print(k,sum(v.values()),dict(v))
for f,d in man['files'].items(): print(f,d['merged'],d['live_sha256'][:8],'->',d['stage_sha256'][:8])
