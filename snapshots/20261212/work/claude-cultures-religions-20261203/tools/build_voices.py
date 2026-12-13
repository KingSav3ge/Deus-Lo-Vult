"""Voices stage: restore DLV 6.0's unit and strat-map voice additions on top of M2EX's base files, and remap faction accents by culture.
usage: python build_voices.py OUT
- export_descr_sounds_units_voice.txt / export_descr_sounds_stratmap_voice.txt: new mod files = M2EX base file + every unit / type
  block DLV 6.0 added (DLV's deletions are not carried, so base entries such as elephants and AS bombards stay). Insertions keep
  DLV's position (after the same preceding sibling block, inside the same accent/class/vocal or accent/type).
- descr_sounds_accents.txt (live): culture-led moves to the nearest of the 8 recorded accent sets.
DLV's sounds/Voice.dat, Voice.idx, audio.dat, audio.idx are 24-byte empty SND.PACK stubs with no samples, so nothing to restore.
"""
import sys, os, re, json, hashlib
LIVE = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
BASE = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\data'
DLV = r'C:\Users\ian_c\Documents\DLVA\Sources\DLV 6.0\DLV 6.0\data'
OUT = sys.argv[1]; CR = '\r\n'
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def rd(p): return open(p, encoding='latin-1', newline='').read().replace('\r\n', '\n').split('\n')

def parse(lines, leaf):
    """-> list of items: ('raw', line) or ('blk', key, [lines]); key = (path..., name). leaf = keyword opening a block that ends at
    the matching 'end' depth (unit blocks: header + event..end; type blocks: up to next type/accent)."""
    items = []; path = {}; i = 0
    while i < len(lines):
        l = lines[i]; s = l.strip(); w = s.split(' ', 1)[0] if s else ''
        if w in ('accent', 'class', 'vocal', 'type') and w != leaf:
            path[w] = s
            for k in {'accent': ('class', 'vocal', 'type'), 'class': ('vocal',), 'type': ('vocal',), 'vocal': ()}[w]: path.pop(k, None)
        if w == leaf:
            ind = len(l) - len(l.lstrip()); j = i + 1
            if leaf == 'unit':   # header, then event ... end
                while j < len(lines) and lines[j].strip() != 'end': j += 1
                j += 1
            else:                # type: until next line at same or lower indent that is type/accent
                while j < len(lines):
                    t = lines[j]; ts = t.strip()
                    if ts.split(' ', 1)[0] in ('type', 'accent', 'BANK:'): break   # DLV's Princess header is under-indented
                    j += 1
            ctx = tuple(path.get(k) for k in ('accent', 'class', 'type', 'vocal') if path.get(k) and not (leaf == 'type' and k in ('type', 'vocal')))
            blk = lines[i:j]
            if leaf == 'type': blk = [' ' * 18 + s] + blk[1:]   # normalise header indent to the file's 18
            items.append(('blk', ctx + (s,), blk)); i = j; continue
        items.append(('raw', l)); i += 1
    return items

def merge(name, leaf):
    b, d = rd(BASE + '/' + name), rd(DLV + '/' + name)
    bi, di = parse(b, leaf), parse(d, leaf)
    have = {it[1] for it in bi if it[0] == 'blk'}
    after = {}; prev = None; added = []
    for it in di:
        if it[0] != 'blk': continue
        k = it[1]
        if k not in have:
            anchor = prev if prev and prev[:-1] == k[:-1] else ('START',) + k[:-1]
            after.setdefault(anchor, []).append(it); added.append(k)
        prev = k
    out = []; started = set()
    def emit_after(k):
        for it in after.pop(k, []): out.extend(it[2]); emit_after(it[1])
    for it in bi:
        if it[0] == 'raw': out.append(it[1]); continue
        st = ('START',) + it[1][:-1]
        if st not in started: started.add(st); emit_after(st)
        out.extend(it[2]); emit_after(it[1])
    # anchors whose context has no base block at all: append at the end of the matching accent section is unsafe; report instead
    left = [it[1] for v in after.values() for it in v]
    return out, added, left

os.makedirs(OUT + '/data', exist_ok=True); rep = {}; new_files = []
for name, leaf in [('export_descr_sounds_units_voice.txt', 'unit'), ('export_descr_sounds_stratmap_voice.txt', 'type')]:
    if os.path.exists(LIVE + '/' + name): sys.exit('live already has ' + name)
    out, added, left = merge(name, leaf)
    if left: sys.exit('%s: %d additions without a base anchor: %s' % (name, len(left), left[:5]))
    open(OUT + '/data/' + name, 'w', encoding='latin-1', newline='').write(CR.join(out))
    new_files.append('/' + name)
    rep[name] = {'lines': len(out), 'base_lines': len(rd(BASE + '/' + name)), 'dlv_lines': len(rd(DLV + '/' + name)), 'blocks_added': len(added),
                 'added': sorted({' / '.join(k[-2:]) for k in added})}

# ---- accents: culture-led moves (nearest of the 8 recorded sets)
MOVE = {
 'Mongolian': ['cumans', 'qara_khitai', 'volga_bulgaria', 'sultan_shah'],          # steppe culture: Turkic/Kipchak/Khitan horse peoples
 'French': ['toulouse', 'brittany', 'hainaut', 'antioch', 'tripoli'],              # Occitan, Breton/French court, Picard, crusader Franks
 'Mediterranean': ['aragon', 'spain'],                                             # Iberian, with castile/leon/portugal/navarre
 'Scottish': ['wales'],                                                            # Celtic, with scotland/ireland
 'East_European': ['bulgaria', 'bohemia', 'sweden', 'iceland', 'kalmar_union', 'norse_greenland'],  # Slavic; Norse with denmark/norway
}
P = '/descr_sounds_accents.txt'
t = rd(LIVE + P); acc = None; moved = []
want = {f: a for a, fs in MOVE.items() for f in fs}
lines = []
for l in t:
    m = re.match(r'^accent\s+(\w+)', l)
    if m: acc = m.group(1)
    m = re.match(r'^(\s*factions\s+)(.*)$', l)
    if m:
        fl = [x.strip() for x in m.group(2).split(',') if x.strip()]
        keep = [f for f in fl if want.get(f, acc) == acc]
        moved += [(f, acc, want[f]) for f in fl if want.get(f, acc) != acc]
        keep += [f for f, a in want.items() if a == acc and f not in keep]
        seen = []; [seen.append(f) for f in keep if f not in seen]
        l = m.group(1) + ', '.join(seen)
    lines.append(l)
allf = [f for l in t if re.match(r'^\s*factions\s', l) for f in re.findall(r'\w+', l.split('factions', 1)[1])]
missing = [f for f in want if f not in allf]
if missing: sys.exit('accent moves name factions not in live file: %s' % missing)
lines.insert(2, '; Cultures thread %s: culture-led moves %s' % ('2026-12-05', ', '.join('%s %s->%s' % x for x in moved)))
open(OUT + '/data' + P, 'w', encoding='latin-1', newline='').write(CR.join(lines))
rep['accent_moves'] = moved
json.dump({'base': {P: sha(LIVE + P)}, 'new_files': new_files, 'report': rep}, open(OUT + '/BASE.json', 'w'), indent=1)
print(json.dumps({k: (v if k == 'accent_moves' else {x: y for x, y in v.items() if x != 'added'}) for k, v in rep.items()}, indent=1))
