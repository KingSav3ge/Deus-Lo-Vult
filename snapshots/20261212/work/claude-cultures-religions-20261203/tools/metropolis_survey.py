"""Read-only survey for the metropolis tag: full EDB conditions, donor cities, live regions with display name, tier, owner."""
import re, sys, glob, os
M = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
def regions(p):
    L = [l.split(';')[0].rstrip() for l in open(p, encoding='latin-1').read().splitlines()]
    out = []; i = 0
    while i < len(L):
        if L[i] and not L[i][0].isspace():
            blk = [L[i].strip()]; j = i + 1
            while j < len(L) and (not L[j] or L[j][0].isspace()):
                if L[j].strip(): blk.append(L[j].strip())
                j += 1
            f = [x for x in blk[1:] if not x.startswith('legion')]
            if len(f) >= 5: out.append((blk[0], f[0], f[4]))
            i = j
        else: i += 1
    return out
def strat(p):
    t = open(p, encoding='latin-1').read(); st = {}; fac = None; cur = None
    for l in t.splitlines():
        l = l.split(';')[0]
        m = re.match(r'faction\s+(\w+)', l)
        if m: fac = m[1]
        if re.match(r'\s*settlement\b', l): cur = {'castle': 'castle' in l, 'fac': fac}
        m = re.match(r'\s*level\s+(\w+)', l)
        if m and cur is not None and 'level' not in cur: cur['level'] = m[1]
        m = re.match(r'\s*region\s+(\S+)', l)
        if m and cur is not None and 'region' not in cur: cur['region'] = m[1]; st[m[1]] = cur
        m = re.match(r'\s*population\s+(\d+)', l)
        if m and cur is not None and 'pop' not in cur: cur['pop'] = int(m[1])
    return st
def names():
    d = {}
    for f in glob.glob(M + r'\text\english\*regions_and_settlement_names.txt'):
        b = open(f, 'rb').read(); t = b.decode('utf-16') if b[:2] in (b'\xff\xfe', b'\xfe\xff') else b.decode('utf-8', 'replace')
        for m in re.finditer(r'(?m)^\{([^}]+)\}([^\r\n]*)', t): d[m[1]] = m[2].strip()
    return d
if __name__ == '__main__':
    for i, l in enumerate(open(M + r'\export_descr_buildings.txt', encoding='latin-1'), 1):
        if 'metropolis' in l and i > 10: print(i, re.sub(r'factions \{[^}]*\}', 'F', l.strip()))
    for p in glob.glob(r'C:\Users\ian_c\Documents\DLVA\Sources\DLV 6.0\**\descr_regions.txt', recursive=True):
        print('DONOR', p, '\n', sorted(c for r, c, t in regions(p) if 'metropolis' in t))
    sp = glob.glob(M + r'\world\maps\campaign\imperial_campaign\descr_strat.txt')[0]; st = strat(sp); nm = names()
    rs = regions(M + r'\world\maps\base\descr_regions.txt'); print('live regions', len(rs), 'strat settlements', len(st), 'names', len(nm))
    for r, c, t in rs:
        s = st.get(r, {})
        if s.get('level') in ('city', 'large_city', 'huge_city') or s.get('pop', 0) >= 9000:
            print(r, '|', c, '|', nm.get(c), '|', 'castle' if s.get('castle') else 'city', s.get('level'), s.get('pop'), s.get('fac'))
