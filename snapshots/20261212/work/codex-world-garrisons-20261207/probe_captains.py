import re,json,sys,collections
from pathlib import Path
p,w=map(Path,sys.argv[1:])
s=p.read_text('latin1'); fs={}
for b in re.split(r'(?m)(?=^faction[ \t]+)',s.split('; >>>> start of regions section')[0]):
 f=re.match(r'^faction\s+(\w+),',b)
 if not f:continue
 fs[f[1]]=re.findall(r'(?m)^character[ \t]+([^,\r\n]+), general, male, age (\d+), x \d+, y \d+[ \t]*\r?$',b)
for r in json.loads((w/'EMPTY-GARRISON-BINDINGS.json').read_text()):
 print(r['settlement'],r['owner'],collections.Counter(x[0] for x in fs[r['owner']]).most_common(3))
