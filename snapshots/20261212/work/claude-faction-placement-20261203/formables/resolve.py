import csv,re,sys,collections
R=list(csv.DictReader(open('../settlements-live-named.csv',encoding='utf-8')))
by=collections.defaultdict(list)
for r in R: by[r['sname'].lower()].append(r['region'])
G=sys.argv[1]; SRC=sys.argv[2]; OUT=sys.argv[3]
fac=set(re.findall(r'^\s*faction\s+(\w+)',open(G+'/descr_sm_factions.txt',encoding='latin-1').read(),re.M))
out=[];err=[];ids=set()
for ln in open(SRC,encoding='utf-8'):
    if ln.startswith('#') or not ln.strip(): continue
    p=ln.rstrip('\n').split('|'); ids.add(p[0])
    for f in p[3].split(',')+p[6].split(','):
        f=f.strip()
        if f and not f.startswith('@') and f not in fac: err.append(f"{p[0]}: unknown faction {f}")
    groups=[]
    for g in p[5].split(';'):
        lab,ss=g.split(':',1); regs=[]
        for s in ss.split(','):
            s=s.strip(); m=by.get(s.lower(),[])
            if len(m)!=1: err.append(f"{p[0]}: {s} -> {m}")
            regs.append(m[0] if m else '??'+s)
        groups.append(lab.strip()+': '+', '.join(regs))
    p[5]='; '.join(groups); out.append('|'.join(p))
for ln in out:
    for a in re.findall(r'@(\w+)',ln.split('|')[3]):
        if a not in ids|{'leon_y_castilla'}: err.append('bad @'+a)
open(OUT,'w',encoding='utf-8').write('\n'.join(out)+'\n')
print(len(out),'rows'); print('\n'.join(err) or 'no errors')
