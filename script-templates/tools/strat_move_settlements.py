"""TEMPLATE: move settlement blocks between factions in descr_strat.txt (DLVA ownership passes).
usage: python strat_move_settlements.py LIVE_descr_strat.txt OUT_descr_strat.txt cfg.json
cfg.json:
  {"move": {"<Region_Province>": "<new_owner_faction>", ...},
   "garrisons": [[x, y], ...],                     # rebel garrison stacks to delete at these tiles
   "relocate": {"<line number>|<text on that line>": [x, y], ...}}   # move a character off a lost town
Rules it keeps: the settlement block moves whole (buildings and all) to the end of the new owner's settlements;
characters standing on a moved town must be relocated (one army per settlement tile; a character left on a
foreign settlement fails the load). Run it on the LIVE file; if another tool changed descr_strat since, rebuild.
Prints the sha256 prefix of the output for the install receipt."""
import re, sys, json, hashlib
src, dst, cfg = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3]))
L = open(src, encoding='latin-1').read().split('\n')            # descr_strat is single-byte text
MOVE = cfg['move']; GARR = {tuple(p) for p in cfg.get('garrisons', [])}
RELOC = {k: tuple(v) for k, v in cfg.get('relocate', {}).items()}
end = next(i for i, l in enumerate(L) if re.match(r'^region\s', l))     # faction section ends at the regions section
fstart = [i for i, l in enumerate(L) if re.match(r'^faction\s', l) and i < end]
fname = lambda s: L[s].split()[1].rstrip(',')
def section_end(i):
    j = [s for s in fstart if s > i]; return j[0] if j else end
blocks, remove, i = {}, set(), 0
while i < end:                                                    # cut every settlement block that moves
    if L[i].strip() == 'settlement':
        k, depth = i + 1, 0
        while True:
            t = L[k].strip()
            if t == '{': depth += 1
            elif t == '}':
                depth -= 1
                if depth == 0: break
            k += 1
        body = L[i:k + 1]
        reg = next((re.match(r'\s+region\s+(\S+)', b).group(1) for b in body if re.match(r'\s+region\s', b)), None)
        if reg in MOVE:
            blocks[reg] = body; remove.update(range(i, k + 1))
            print(reg, fname([s for s in fstart if s < i][-1]), '->', MOVE[reg])
        i = k + 1
    else: i += 1
missing = set(MOVE) - set(blocks)
assert not missing, 'regions not found: %s' % missing
slave = [s for s in fstart if fname(s) == 'slave'][0]                # rebels
n = 0
for i in range(slave, section_end(slave)):
    m = re.match(r'^character\s.*x (\d+), y (\d+)', L[i])
    if m and (int(m.group(1)), int(m.group(2))) in GARR:
        assert L[i + 1].strip() == 'army'
        k = i + 2
        while k < len(L) and L[k].startswith('unit'): k += 1
        remove.update(range(i, k)); n += 1
print('rebel garrisons removed', n)
for key, (x, y) in RELOC.items():
    ln, old = key.split('|'); ln = int(ln) - 1
    assert old in L[ln], (key, L[ln])
    L[ln] = re.sub(r'x \d+, y \d+', 'x %d, y %d' % (x, y), L[ln]); print('moved', L[ln].strip()[:80])
ins = {}
for reg, f in MOVE.items():                                       # insert after the new owner's last settlement
    s = [x for x in fstart if fname(x) == f][0]; last = None
    for i in range(s, section_end(s)):
        if L[i].strip() == 'settlement':
            k = i
            while L[k].rstrip('\r') != '}': k += 1
            last = k
    assert last is not None, f + ' has no settlement to insert after'
    ins.setdefault(last, []).extend(blocks[reg])
out = []
for i, l in enumerate(L):
    if i not in remove: out.append(l)
    if i in ins: out.extend(ins[i])
open(dst, 'w', encoding='latin-1', newline='').write('\n'.join(out))
print(hashlib.sha256(open(dst, 'rb').read()).hexdigest()[:8])
