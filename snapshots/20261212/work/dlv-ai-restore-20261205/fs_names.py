import sys,re,collections
p=sys.argv[1]; live=set(open(sys.argv[2]).read().split())
rels=set('catholic orthodox islam judaism pagan heretic shia oriental tengriism spirit sun protestant african ibadi nestorian'.split())
t=open(p,encoding='latin-1').read().replace('\r','')
fac=collections.Counter(); rel=collections.Counter(); bld=collections.Counter(); sett=collections.Counter(); other=collections.Counter()
for line in t.split('\n'):
    s=line.split(';')[0]; w=s.split()
    if not w: continue
    if w[0]=='FactionStanding':
        m=re.search(r'\{([^}]*)\}',s)
        if m:
            for n in m.group(1).replace(',',' ').split(): fac[n]+=1
        if len(w)>2 and w[1]=='religion': rel[w[2]]+=1
    for i,x in enumerate(w):
        if x in('TargetFactionType','FactionType') and i+1<len(w): fac[w[i+1]]+=1
        if x in('TargetFactionReligion','FactionReligion') and i+1<len(w): rel[w[i+1]]+=1
        if x=='BuildingName' and i+2<len(w): bld[w[i+2]]+=1
        if x=='SettlementName' and i+1<len(w): sett[w[i+1]]+=1
        if x=='DiplomaticStanceFactions' : other[' '.join(w[i:i+4])]+=1
miss=sorted(k for k in fac if k not in live)
print('factions referenced',len(fac),'missing',len(miss),miss)
print('religions',dict(rel),'unknown',[r for r in rel if r not in rels])
print('buildings',sorted(bld)); print('settlements',dict(sett)); print('dipstance',dict(other))
