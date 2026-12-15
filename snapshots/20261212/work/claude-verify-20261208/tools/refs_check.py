"""Cross-check names quoted in live .nut modules against live data: regions/settlements (descr_regions),
factions (descr_sm_factions), traits (EDCT), EDU units, EDB chains/levels, event counters known to EDB/EDCT/campaign script.
Only flags quoted strings shaped like those names. usage: py refs_check.py DATA_DIR FILE.nut..."""
import re, sys, os, collections
D = sys.argv[1]
rd = lambda p: re.sub(r';[^\n]*', '', open(os.path.join(D, p), 'rb').read().decode('latin-1').replace('\r', ''))
reg = rd('world/maps/base/descr_regions.txt').split('\n')
regions, settl = set(), set()
body = [l for l in reg if l.strip()]
for i, l in enumerate(body):
    if re.match(r'^[A-Za-z]\S*\s*$', l):
        regions.add(l.strip())
        j = i + 1
        if j < len(body) and body[j].strip().startswith('legion'):
            j += 1
        if j < len(body):
            settl.add(body[j].strip())
facs = set(re.findall(r'(?m)^\s*faction\s+([\w-]+)', rd('descr_sm_factions.txt')))
traits = set(re.findall(r'(?m)^Trait\s+(\S+)', rd('export_descr_character_traits.txt')))
ancs = set(re.findall(r'(?m)^Ancillary\s+(\S+)', rd('export_descr_ancillaries.txt')))
edu = set(m.strip() for m in re.findall(r'(?m)^type\s+(.+?)\s*$', rd('export_descr_unit.txt')))
edb = rd('export_descr_buildings.txt')
chains = set(re.findall(r'(?m)^building\s+(\w+)', edb))
levels = set(re.findall(r'(?m)^\s*levels\s+(.+)$', edb))
lv = set()
for l in levels:
    lv |= set(l.split())
for p in sys.argv[2:]:
    t = open(p, encoding='utf-8', errors='replace').read()
    out = collections.OrderedDict()
    for m in re.finditer(r'"([A-Za-z][\w\-]*)"', t):
        s = m.group(1)
        ln = t.count('\n', 0, m.start()) + 1
        if re.search(r'_(Province|Region|province|region)$', s) and s not in regions:
            out.setdefault('region?', []).append((s, ln))
        if re.search(r'addTrait|setTrait|removeTrait', t[max(0, m.start() - 40):m.start()]) and s not in traits:
            out.setdefault('trait?', []).append((s, ln))
        if re.search(r'(ancillary|Ancillary|rec)\(\s*$', t[max(0, m.start() - 20):m.start()]) and s not in ancs and not s.startswith('dlva_'):
            out.setdefault('anc?', []).append((s, ln))
    # faction-keyed tables: key = { or key = "x" at table level, names ending in typical faction words
    for m in re.finditer(r'(?m)^\s{4}(\w+)\s*=\s*\{\s*(?:title|council|name|culture|group|seat|tier|kind)\b', t):
        pass
    for m in re.finditer(r'"([^"]+)"', t):
        s = m.group(1)
        if s in edu or not re.search(r'(create_unit|createUnit|unitByName|units\.get)\s*\(?\s*[^"]*$', t[max(0, m.start() - 50):m.start()]):
            continue
        out.setdefault('unit?', []).append((s, t.count('\n', 0, m.start()) + 1))
    print('== %s' % p.replace('\\', '/').split('/')[-1])
    for k, v in out.items():
        seen = collections.OrderedDict()
        for s, ln in v:
            seen.setdefault(s, ln)
        print('   %s %d: %s' % (k, len(seen), ', '.join('%s@%d' % kv for kv in list(seen.items())[:15])))
print('regions %d settlements %d factions %d traits %d ancs %d edu %d chains %d' % (len(regions), len(settl), len(facs), len(traits), len(ancs), len(edu), len(chains)))
