"""Dump every faction's picker text + context for a rewrite handoff.
usage: dump_faction_text.py LIVE_DATA OUTDIR -> OUTDIR/factions.json, OUTDIR/factions-current.md"""
import sys, re, json, collections
L, OUT = sys.argv[1:3]
def rd(p):
    b = open(p, 'rb').read(); return b.decode('utf-16') if b[:2] in (b'\xff\xfe', b'\xfe\xff') else b.decode('latin-1')
def kv(p):
    return {m.group(1): m.group(2).rstrip('\r') for m in re.finditer(r'^\{([^}]+)\}(.*)$', rd(p), re.M)}
E = L + '/text/english/'
ex, cd, un = kv(E + 'expanded.txt'), kv(E + 'campaign_descriptions.txt'), kv(E + 'export_units.txt')
sm = open(L + '/descr_sm_factions.txt', encoding='latin-1').read()
fac = {}
for blk in re.split(r'\n(?=faction\s)', sm):
    m = re.match(r'faction\s+([^\s,]+)', blk)
    if not m: continue
    g = lambda k: (re.search(r'^\s*%s\s+(\S+)' % k, blk, re.M) or [None, None])[1]
    fac[m.group(1)] = {'culture': g('culture'), 'religion': g('religion')}
st = open(L + '/world/maps/campaign/imperial_campaign/descr_strat.txt', encoding='latin-1').read()
pl = set(re.search(r'playable(.*?)end', st, re.S).group(1).split())
for blk in re.split(r'\n(?=faction\s)', st):
    m = re.match(r'faction\s+([^\s,]+)\s*,\s*(\w+)\s+(\w+)', blk)
    if not m or m.group(1) not in fac: continue
    d = fac[m.group(1)]; d['ai'] = m.group(2) + ' ' + m.group(3)
    d['regions'] = re.findall(r'^\s*region\s+(\S+)', blk, re.M)
    lead = re.search(r'character\s+([^,]+),\s*named character,\s*(?:male|female)\s*,\s*leader\s*,\s*age\s+(\d+)', blk)
    d['leader'] = '%s (age %s)' % (lead.group(1).strip(), lead.group(2)) if lead else None
    d['family'] = [c.strip() for c in re.findall(r'character\s+([^,]+),\s*named character', blk)][:8]
edu = rd(L + '/export_descr_unit.txt'); units = collections.defaultdict(list)
for blk in re.split(r'\n(?=type\s)', edu):
    t = re.match(r'type\s+(.+)', blk); o = re.search(r'^ownership\s+(.+)$', blk, re.M); dn = re.search(r'^dictionary\s+(\S+)', blk, re.M)
    if not (t and o): continue
    owners = [x.strip() for x in o.group(1).split(',')]; name = (un.get(dn.group(1), t.group(1)) if dn else t.group(1)).strip()
    if re.search(r'merc|peasant|general|admiral|^ship', t.group(1), re.I): continue
    for f, d in fac.items():
        if f in owners or d['culture'] in owners: units[f].append(name)
rows = {}
for f, d in fac.items():
    U = f.upper()
    rows[f] = dict(d, playable=f in pl, title=cd.get('IMPERIAL_CAMPAIGN_%s_TITLE' % U), descr=cd.get('IMPERIAL_CAMPAIGN_%s_DESCR' % U),
                   strength=ex.get(U + '_STRENGTH'), weakness=ex.get(U + '_WEAKNESS'), units=sorted(set(units[f]))[:60],
                   keys={'title': 'campaign_descriptions.txt {IMPERIAL_CAMPAIGN_%s_TITLE}' % U, 'descr': 'campaign_descriptions.txt {IMPERIAL_CAMPAIGN_%s_DESCR}' % U,
                         'strength': 'expanded.txt {%s_STRENGTH}' % U, 'weakness': 'expanded.txt {%s_WEAKNESS}' % U})
json.dump(rows, open(OUT + '/factions.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
with open(OUT + '/factions-current.md', 'w', encoding='utf-8') as fh:
    fh.write('# Current faction picker text (live, dumped by tools/dump_faction_text.py)\n\n')
    for f, r in rows.items():
        fh.write('## %s%s\n%s | %s | %s | leader: %s | regions: %d\n\n' % (f, '' if r['playable'] else ' (not playable)', r['culture'], r['religion'], r.get('ai'), r.get('leader'), len(r.get('regions', []))))
        fh.write('- **Title:** %s\n- **Strength:** %s\n- **Weakness:** %s\n- **Description:** %s\n\n' % (r['title'] or 'MISSING', r['strength'] or 'MISSING', r['weakness'] or 'MISSING', (r['descr'] or 'MISSING').replace('\n', ' / ')))
print(len(rows), 'factions;', sum(not r['descr'] for r in rows.values()), 'no description;', sum(len(r['units']) == 0 for r in rows.values()), 'no units found')
