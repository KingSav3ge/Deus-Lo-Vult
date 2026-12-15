"""Draft the PATHS table of unit_upgrades.nut. Reads export_descr_unit.txt and export_descr_buildings.txt, writes nothing.
usage: python build_upgrade_paths.py <mod>/data > paths.txt      Review the list by hand: it only compares statistics."""
import re,os,sys,collections
D=sys.argv[1]          # your mod's data folder
rd=lambda p: re.sub(r';.*','',open(os.path.join(D,p),encoding='latin-1').read())
U={}
for b in re.split(r'\n(?=type\s)',rd('export_descr_unit.txt')):
    g=lambda k:(re.search(r'^'+k+r'\s+(.+)',b,re.M) or [0,''])[1].strip()
    if not g('type'): continue
    U[g('type')]=dict(cat=g('category'),cls=g('class'),attr=g('attributes'),own=set(x.strip() for x in g('ownership').split(','))-{'slave'},men=g('soldier'),cost=int(g('stat_cost').split(',')[1]),pri=g('stat_pri'),sec=g('stat_sec'),arm=g('stat_pri_armour'),mental=g('stat_mental'),mount=g('mount'))
pools=collections.defaultdict(set)
for u,q in re.findall(r'recruit_pool\s+"([^"]+)"[^\n]*?requires factions\s*\{([^}]*)\}',rd('export_descr_buildings.txt')):
    pools[u]|=set(q.replace(',',' ').split())
ORDER=re.compile(r'templar|hospital|teutonic|santiago|calatrava|crusader|holy sep|montesa|gulay|naffat|siphon|elephant|carroc|merc',re.I)
num=lambda s:[float(x) if re.fullmatch(r'\s*-?\d+(\.\d+)?\s*',x) else x.strip() for x in s.split(',')]
def look(n,u):
    if u['cat'] not in('infantry','cavalry'): return None
    if 'general_unit' in u['attr'] or 'mercenary_unit' in u['attr']: return None
    p,s,a=num(u['pri']),num(u['sec']),num(u['arm']); mor=float(re.match(r'\s*(\d+)',u['mental'])[1])
    miss=p[2]; arm=a[0]+.5*a[1]*.6+.5*a[2]
    if miss=='no':
        kind='pike' if 'pike' in n.lower() or 'long_pike' in u['attr'] else 'melee'
        q=p[0]+.3*min(p[1],10)+arm+.8*mor
        if kind=='melee' and u['cat']=='infantry' and u['cls']=='spearmen': kind='spear'
    else:
        if re.search('bullet',miss): kind='gun'
        elif re.search('crossbow',miss): kind='crossbow'
        elif re.search('arrow',miss): kind='bow'
        elif re.search('javelin',miss): kind='javelin'
        else: return None
        q=2*p[0]+(p[3] if isinstance(p[3],float) else 0)/15+.6*arm+.6*mor+.3*(s[0] if s and isinstance(s[0],float) else 0)
    return ('horse ' if u['cat']=='cavalry' else 'foot ')+kind,q
L={n:look(n,u) for n,u in U.items()}; L={n:v for n,v in L.items() if v}
NEXT={'foot spear':['foot spear','foot melee'],'foot melee':['foot melee'],'foot pike':['foot pike'],'foot bow':['foot bow','foot crossbow'],'foot crossbow':['foot crossbow'],
 'foot javelin':['foot javelin'],'foot gun':['foot gun'],'horse melee':['horse melee'],'horse bow':['horse bow'],'horse javelin':['horse javelin','horse melee'],'horse crossbow':['horse crossbow'],'horse gun':['horse gun']}
P={};left=collections.Counter()
for n,(k,q) in L.items():
    got=collections.defaultdict(list)
    for f in U[n]['own']:
        c=[]
        for m,(k2,q2) in L.items():
            g=q2-q
            if m==n or k2 not in NEXT.get(k,[]) or f not in U[m]['own'] or f not in pools[m] or ORDER.search(m): continue
            if not(3<=g<=15) or not(.9*U[n]['cost']<=U[m]['cost']<=3.2*U[n]['cost']): continue
            c.append((0 if k2==k else 3,g,m))
        c.sort()
        for w,g,m in [(a+b,b,d) for a,b,d in c][:3]: got[m].append((w,g))
    if got: P[n]=[(m,2 if v[0][1]<7 else 4 if v[0][1]<11 else 6) for m,v in sorted(got.items(),key=lambda x:min(x[1]))]
rows=['    ["%s"] = [%s]'%(n,', '.join('["%s", %d]'%x for x in v)) for n,v in P.items()]
print(',\n'.join(rows))
