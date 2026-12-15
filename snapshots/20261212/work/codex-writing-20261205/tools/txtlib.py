import hashlib,re
ENG=r"C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/text/english"
KEYRE=re.compile(r'^\{([^}]*)\}')
def load(path):
    b=open(path,'rb').read()
    assert b[:2]==b'\xff\xfe',path
    t=b[2:].decode('utf-16-le')
    nl='\r\n' if '\r\n' in t else '\n'
    lines=t.split('\n')
    # entries: key -> (start_idx, end_idx_exclusive)
    entries={}; dups=set(); cur=None
    for i,l in enumerate(lines):
        m=KEYRE.match(l)
        if m:
            if cur: entries.setdefault(cur[0],[]).append((cur[1],i))
            cur=(m.group(1),i)
        elif l.startswith('¬') or (l.strip()=='' ):
            if cur: entries.setdefault(cur[0],[]).append((cur[1],i)); cur=None
    if cur: entries.setdefault(cur[0],[]).append((cur[1],len(lines)))
    return lines,entries
def value(lines,span):
    s,e=span
    first=KEYRE.sub('',lines[s],count=1)
    parts=[first]+lines[s+1:e]
    parts=[p.rstrip('\r') for p in parts]
    return '\n'.join(parts)
def variants(v):
    out={}
    out['raw']=v
    out['lstriptab']=v[1:] if v.startswith('\t') else v
    out['strip']=v.strip()
    out['strip_join']=' '.join(x.strip() for x in v.split('\n')).strip()
    return out
def sha(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()
