import re, csv, collections
S=r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data\world\maps\campaign\imperial_campaign\descr_strat.txt"
t=open(S,encoding='latin-1').read()
owner={}; cur=None; chars=collections.defaultdict(list)
for line in t.splitlines():
    l=line.split(';')[0]
    m=re.match(r'^faction\s+(\w+)',l)
    if m: cur=m[1]; continue
    m=re.match(r'^\s+region\s+(\S+)',l)
    if m and cur: owner[m[1]]=cur
    m=re.search(r'^character\s.*x\s+(\d+),\s*y\s+(\d+)',l)
    if m and cur: chars[cur].append((int(m[1]),int(m[2])))
rows=list(csv.DictReader(open('../claude-faction-placement-20261203/strip_owners.tsv'),delimiter='\t'))
diff=[(r['region'],r['owner'],owner.get(r['region'])) for r in rows if owner.get(r['region'])!=r['owner']]
print('strip regions',len(rows),'owner mismatches vs proposal',len(diff))
for d in diff[:15]: print('  ',d)
c=collections.Counter(owner.get(r['region']) for r in rows); print('owners on strip',c.most_common())
# factions whose characters stand on the strip (x>=2848 old edge?) 
print('regions total in strat', len(owner))
