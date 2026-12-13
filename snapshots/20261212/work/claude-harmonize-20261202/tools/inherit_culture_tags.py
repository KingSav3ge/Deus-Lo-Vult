"""Give each restored region the regional-culture tags (rcg_N, rcs_N) of the region it was split from.
usage: inherit_culture_tags.py DESCR_REGIONS RESTORE.json"""
import sys, re, json
P, RJ = sys.argv[1:3]
t = open(P, encoding='latin-1', newline='').read()
def entry(n):
    m = re.search(r'(?m)^%s[ \t]*\r?\n(?:[ \t][^\n]*\n)+' % re.escape(n), t); return m
done = []
for x in json.load(open(RJ))['restored']:
    k, r = entry(x['keeper']), entry(x['region'])
    if not k or not r: continue
    ls_k = k.group(0).split('\n'); tags = None
    for l in ls_k:
        if re.search(r'\brc[gs]_\d', l): tags = ', '.join(re.findall(r'rc[gs]_\d+', l))
    if not tags or re.search(r'\brc[gs]_\d', r.group(0)): continue
    ls = r.group(0).split('\n')
    # resource line = 7th line of the entry (name, legion, settlement, faction, rebels, colour, resources)
    i = 6 if ls[1].strip().startswith('legion') else 5
    cur = ls[i].rstrip('\r').strip()
    eol = '\r' if ls[i].endswith('\r') else ''
    ls[i] = '\t' + (tags if cur in ('', 'none') else cur + ', ' + tags) + eol
    t = t.replace(r.group(0), '\n'.join(ls), 1); done.append([x['region'], x['keeper'], tags])
open(P, 'w', encoding='latin-1', newline='').write(t)
print('culture tags inherited', len(done)); [print(' ', d) for d in done]
