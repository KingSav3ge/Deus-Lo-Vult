"""Do the tags the builder derives match the live map's own hidden resources?"""
import re,sys
t=open(sys.argv[1],encoding='utf-8').read()
tag=dict((a,(b,c)) for a,b,c in re.findall(r'(?m)^    (\w+) = \["(rcg_\d+)", "(rcs_\d+)"\]',t[t.index('local TAG'):]))
rc=dict(re.findall(r'\["([^"]+)"\]\s*=\s*"(\w+)"',t[t.index('local REGION_RC'):t.index('local TAG')]))
if len(rc)<800: rc.update(re.findall(r'(?m)^    (\w+_Province)\s*=\s*"(\w+)"',t))
reg={}; cur=None
for l in open(sys.argv[2],encoding='utf-8',errors='replace'):
    if re.match(r'^\S',l) and not l.startswith(';'): cur=l.split(';')[0].strip()
    elif 'rcg_' in l and cur: reg[cur]=(re.search(r'rcg_\d+',l).group(0),re.search(r'rcs_\d+',l).group(0) if 'rcs_' in l else None)
bad=[(r,tag.get(c),reg.get(r)) for r,c in rc.items() if r in reg and tag.get(c)!=reg[r]]
print(len(tag),'tags',len(rc),'regions in script',len(reg),'tagged on the map',sum(r in reg for r in rc),'compared',len(bad),'differ',bad[:6])
