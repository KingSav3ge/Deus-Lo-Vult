"""gen_api.py API.d.nut OUT.nut : member table of every class, plus game/stratMap members and Enum values, for the strict mocks."""
import re,sys
out=['let A = {']; cur=None; d={}; en={}; ro={}; prev=''
for l in open(sys.argv[1],encoding='utf-8'):
    s=l.strip()
    if s.startswith('//'): prev+=s; continue
    m=re.match(r'class (\w+)',l) or re.match(r'::(game|stratMap|events) <- \{',l)
    if m: cur=m.group(1); d[cur]={}; prev=''; continue
    m=re.match(r'::Enum\.(\w+) <- \{',l)
    if m: cur='E.'+m.group(1); en[m.group(1)]=[]; prev=''; continue
    if re.match(r'\S',l) and not l.startswith('}'): cur=None
    m=re.match(r'\s+(function )?(\w+)\s*(=|\()\s*([-\w]*)',l)
    if m and cur:
        if cur[:2]=='E.': en[cur[2:]].append((m.group(2),m.group(4)))
        else: d[cur][m.group(2)]= 'f' if m.group(1) else ('r' if '(read-only)' in prev else 'w')
    prev=''
for c,v in d.items(): out.append('  %s = { %s }'%(c,', '.join('["%s"] = "%s"'%(k,x) for k,x in v.items())))
out.append('}'); out.append('let E = {')
for c,v in en.items(): out.append('  %s = { %s }'%(c,', '.join('["%s"] = %d'%(k,i) for i,(k,x) in enumerate(v))))
out.append('}'); out.append('return { A = A, E = E }')
open(sys.argv[2],'w').write('\n'.join(out)+'\n'); print(len(d),'classes',len(en),'enums')
