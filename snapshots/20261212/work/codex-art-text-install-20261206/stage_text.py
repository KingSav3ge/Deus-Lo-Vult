from pathlib import Path
import csv, re, hashlib, json, collections
W=Path.home()/'Documents/DLVA/work'
S=Path(__file__).parent
M=Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180')
E=M/'data/text/english'
I=W/'codex-writing-20261205/in'
A=W/'codex-handoff-unit-building-text-20261205'
def rows(p,sep=','):
    with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f,delimiter=sep))
def hash_(b): return hashlib.sha256(b).hexdigest()
cache={}
holds=collections.Counter()
changes=collections.defaultdict(dict)
def read(n):
    if n not in cache:
        b=(E/n).read_bytes()
        assert b.startswith(b'\xff\xfe'),n
        t=b[2:].decode('utf-16-le')
        lines=t.splitlines(keepends=True); entries=collections.defaultdict(list)
        for j,l in enumerate(lines):
            m=re.fullmatch(r'([ \t]*\{([^{}\r\n]+)\})([ \t]*)([^\r\n]*)(\r\n|\n|\r)?',l)
            if m: entries[m[2]].append((j,m))
        cache[n]=(b,lines,entries)
    return cache[n]
def norm(s): return ' '.join(s.split())
def tokens(s): return re.findall(r'\\[a-zA-Z]|%[-+#0-9.$]*[a-zA-Z]|</?[^<>]+>|#[A-Za-z0-9]{6}\b',s)
def add(n,k,v,group,expected,exact_hash=False):
    b,lines,entries=read(n)
    if len(entries.get(k,[]))!=1 or sum(x.casefold()==k.casefold() for x in entries)!=1:
        holds[group,'missing or ambiguous key']+=1;return
    j,m=entries[k][0]; old=m[4]
    if old==v: holds[group,'already current']+=1;return
    if j+1<len(lines) and lines[j+1].strip() and not lines[j+1].lstrip().startswith(('{','¬',';','//')): 
        holds[group,'physical multiline value']+=1;return
    if exact_hash:
        ok=expected and expected in {hash_(s.encode()) for s in (old,old.strip(),m[3]+old)}
    else: ok=expected is not None and norm(expected)==norm(old)
    if not ok: holds[group,'installed value differs from handoff']+=1;return
    if not v.strip() or re.search(r'[\r\n{}\x00\uFFFD]',v) or tokens(old)!=tokens(v):
        holds[group,'unsafe formatting or token change']+=1;return
    if j in changes[n]: raise ValueError((n,k))
    changes[n][j]=(m[1]+m[3]+v+(m[5] or ''),k,group)
for r in rows(I/'picker/dlva-faction-picker-all-187.tsv','\t'):
    if r['status'] not in {'DRAFT','DRAFT_OPENING','REVIEW'} or not r['export_value_utf8_sha256']:
        holds['faction picker','explicit review hold']+=1;continue
    add(r['file'],r['key'],r['new_text'],'faction picker',r['export_value_utf8_sha256'],True)
units=collections.defaultdict(set)
for r in rows(A/'UNITS.csv'):
    d=r['dictionary']

    for k,c in [(d,'current_name'),(d+'_descr','current_descr'),(d+'_descr_short','current_short')]: units[k].add(r[c])
units_holds={r['dictionary'].casefold() for r in rows(I/'recovered/unit-description-review.tsv','\t')}
sig_hold={r['dictionary'].casefold() for r in rows(I/'drafts/signature-unit-review-20261205.tsv','\t')}
for p in ['recovered/unit-description-touch-up.csv','drafts/codex-signature-unit-text-20261205.csv','drafts/codex-unit-text-20261205.csv']:
    for r in rows(I/p):
        k=r['key']; unit=re.sub(r'_descr(?:_short)?$','',k)
        if unit.casefold() in units_holds|sig_hold or k==unit or 'codex-unit-text' in p:
            holds['unit descriptions','name, equipment, or period hold']+=1;continue
        add('export_units.txt',k,r['text'],'unit descriptions',next(iter(units[k])) if len(units[k])==1 else None)
builds=collections.defaultdict(set)
for r in rows(A/'BUILDINGS.csv'):
    lev=r['level']; families=re.findall(r'\{([^}]+)\}',r['keys'])
    for k,old in [(lev+'_desc',r['current_desc']),(lev+'_desc_short',r['current_short'])]:
        if k in families: builds[k].add(old)
hold_f=set()
for p in ['recovered/building-description-review.tsv','drafts/building-binding-review-20261205.tsv']:
    for r in rows(I/p):
        if (r.get('review') or r.get('status') or '') not in {'REVIEW_PUBLIC_LABEL','VERIFY_LABEL'}: hold_f.add((r.get('key_or_family') or r.get('level') or '').strip('{}').casefold())
seen={}
for p in ['recovered/building-description-touch-up.csv','drafts/codex-building-text-20261205.csv']:
    for r in rows(I/p):
        k=r['key']; v=r['text']; seen.setdefault(k,set()).add(v)
for k,vs in seen.items():
    fam=re.sub(r'_desc(?:_short)?$','',k)
    old=builds.get(k,set())
    if len(vs)!=1 or len(old)!=1 or k==fam or fam.casefold() in hold_f or not re.fullmatch(r'(?:DO NOT TRANSLATE|placeholder|todo|tbd)',next(iter(old),''),re.I):
        holds['building descriptions','not an exact audited generic placeholder or requires review']+=1;continue
    add('export_buildings.txt',k,vs.pop(),'building descriptions',next(iter(old)))
out=[]; counts=collections.Counter()
for n,cs in changes.items():
    b,lines,entries=read(n); after=lines.copy()
    for i,(val,k,g) in cs.items(): after[i]=val; counts[g]+=1
    assert {i for i,(x,y) in enumerate(zip(lines,after)) if x!=y}==set(cs)
    assert [re.match(r'^\s*\{[^}]+\}',x)[0] for x in after if re.match(r'^\s*\{[^}]+\}',x)]==[re.match(r'^\s*\{[^}]+\}',x)[0] for x in lines if re.match(r'^\s*\{[^}]+\}',x)]
    rel='data/text/english/'+n
    q=S/'stage'/rel;q.parent.mkdir(parents=True,exist_ok=True)
    d=b'\xff\xfe'+''.join(after).encode('utf-16-le');q.write_bytes(d)
    out.append(dict(path=rel,before=hash_(b),after=hash_(d),keys=[k for _,k,_ in cs.values()]))
report={'target':str(M),'counts':counts,'holds':{g+' | '+why:n for (g,why),n in holds.items()},'files':out}
(S/'TEXT-PLAN.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({'counts':counts,'holds':report['holds'],'files':[(f['path'],len(f['keys'])) for f in out]},indent=2))
