"""Move rebel settlements to existing factions on the LIVE descr_strat.
usage: move_owners.py LIVE_DATA OUT_DATA moves.txt [more moves files]   (moves: settlement display name|faction, # comments)
- settlement block cut from the slave section, appended after the target faction's last settlement (capital unchanged)
- rebel characters standing on that settlement tile are removed with their army lines (new owner starts ungarrisoned)
Writes OUT_DATA/world/maps/campaign/imperial_campaign/descr_strat.txt and OUT_DATA/../MOVES.json"""
import sys, re, csv, json, hashlib, os
L, O, *MF = sys.argv[1:]
P = '/world/maps/campaign/imperial_campaign/descr_strat.txt'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = {r['sname']: r for r in csv.DictReader(open(os.path.join(HERE, 'settlements-live-named.csv'), encoding='utf-8'))}
moves = []
for f in MF:
    for l in open(f, encoding='utf-8'):
        if l.strip() and not l.startswith('#'):
            s, fac = [x.strip() for x in l.split('|')[:2]]; moves.append((s, fac))
raw = open(L + P, 'rb').read(); txt = raw.decode('latin-1'); nl = '\r\n' if '\r\n' in txt else '\n'
lines = txt.split(nl)
def sections(lines):
    sec = {}; cur = None
    for i, l in enumerate(lines):
        m = re.match(r'^faction\s+(\w+)', l)
        if m: cur = m.group(1); sec[cur] = [i, None]
        if cur and ('start of regions section' in l): break
    keys = list(sec); 
    for a, b in zip(keys, keys[1:]): sec[a][1] = sec[b][0]
    return sec
def block_at(lines, i0, i1, region):
    for i in range(i0, i1):
        if lines[i].strip() == 'settlement' or lines[i].startswith('settlement'):
            j = i; depth = 0; seen = False; reg = None
            while True:
                j += 1; t = lines[j]
                depth += t.count('{') - t.count('}'); seen |= '{' in t
                m = re.match(r'^\s*region\s+(\S+)', t); reg = reg or (m and m.group(1))
                if seen and depth == 0: break
            if reg == region: return i, j + 1
    return None
log = []
for s, fac in moves:
    r = rows[s]; assert r['owner'] == 'slave', (s, r['owner'])
    sec = sections(lines); a, b = sec['slave']
    bl = block_at(lines, a, b, r['region']); assert bl, s
    blk = lines[bl[0]:bl[1]]; del lines[bl[0]:bl[1]]
    # remove rebel characters on the tile
    sec = sections(lines); a, b = sec['slave']; x, y = r['x'], r['y']; removed = []
    i = a
    while i < sec['slave'][1]:
        m = re.match(r'^character\s+([^,]+(?:,[^,]+)?),.*x\s+(\d+),\s*y\s+(\d+)', lines[i])
        if m and (m.group(2), m.group(3)) == (x, y):
            j = i + 1
            while j < len(lines) and not re.match(r'^(character|faction|settlement)\b', lines[j]) and lines[j].strip() != '' or (j < len(lines) and lines[j].startswith(('army', 'unit'))): j += 1
            removed.append(lines[i].strip()[:80]); del lines[i:j]; sec = sections(lines)
            continue
        i += 1
    # insert after target's last settlement
    sec = sections(lines); a, b = sec[fac]; last = None; i = a
    while i < b:
        if lines[i].startswith('settlement'):
            j = i; depth = 0; seen = False
            while True:
                j += 1; depth += lines[j].count('{') - lines[j].count('}'); seen |= '{' in lines[j]
                if seen and depth == 0: break
            last = j + 1; i = j
        i += 1
    at = last if last else a + 3
    lines[at:at] = [''] + blk
    log.append(dict(settlement=s, region=r['region'], to=fac, removed_rebel_characters=removed))
out = nl.join(lines).encode('latin-1')
os.makedirs(os.path.dirname(O + P), exist_ok=True); open(O + P, 'wb').write(out)
json.dump(dict(base=hashlib.sha256(raw).hexdigest(), stage=hashlib.sha256(out).hexdigest(), moves=log), open(os.path.join(O, '..', 'MOVES.json'), 'w'), indent=1)
print(len(log), 'moved; base', hashlib.sha256(raw).hexdigest()[:8], '-> stage', hashlib.sha256(out).hexdigest()[:8])
for m in log: print(m['settlement'], '->', m['to'], '| removed:', '; '.join(m['removed_rebel_characters']) or '-')
