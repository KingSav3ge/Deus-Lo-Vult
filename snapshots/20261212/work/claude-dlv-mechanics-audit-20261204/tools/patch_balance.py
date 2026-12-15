"""Ancillary balance pass (Claude, 2026-12-04). Edits in place:
  python patch_balance.py <dir holding EDAN plus text and text/english export_ancillaries.txt>
Caps the outliers found in the review of 709 ancillaries; everything else is within DLV's normal ranges.
 - MovementPoints (1 = 5%): at most 6 (+30%). Ten ancillaries gave +40-50%: Sword of Mstislav, the black
   stallion, the navigator and the royal banners of Poland, Novgorod, Kyiv, Lithuania, Hejaz, the Mongols, Georgia.
 - HitPoints: at most 2. Six gave +4 or +5 (apothecary, custom armour, holy grail, Winkelried, Paracelsus, Faust),
   which made a general nearly unkillable.
 - Trading: at most 20. The crown of Venice gave +30.
 - TroopMorale: at most 3. Three royal banners gave +4.
The effects text of each capped ancillary is corrected to match (DLV's movement text was wrong anyway)."""
import sys, os, re
CAPS = {'MovementPoints': 6, 'HitPoints': 2, 'Trading': 20, 'TroopMorale': 3}

def main(d):
    p = os.path.join(d, 'export_descr_ancillaries.txt')
    t = open(p, 'rb').read().decode('latin-1')
    n, keys = {}, {}
    def blk(m):
        body = m.group(0); hit = set()
        def cap(e):
            k, v = e.group(2), int(e.group(3))
            if k in CAPS and v > CAPS[k]:
                n[k] = n.get(k, 0) + 1; hit.add(k)
                return e.group(1) + str(CAPS[k])
            return e.group(0)
        body = re.sub(r'(Effect\s+(\w+)\s+)(-?\d+)', cap, body)
        if hit:
            ed = re.search(r'EffectsDescription\s+(\S+)', body)
            if ed: keys[ed.group(1)] = hit
        return body
    t = re.sub(r'(?ms)^Ancillary\s+\S+.*?(?=^Ancillary\s|^Trigger\s|\Z)', blk, t)
    if not n: sys.exit('nothing to cap (already applied?)')
    open(p, 'wb').write(t.encode('latin-1'))
    fixed = 0
    for sub in ('text', os.path.join('text', 'english')):
        q = os.path.join(d, sub, 'export_ancillaries.txt')
        b = open(q, 'rb').read(); s = b[2:].decode('utf-16-le')
        def fix(m):
            nonlocal fixed
            k, line = m.group(1), m.group(2)
            hit = keys.get(k)
            if not hit: return m.group(0)
            if 'HitPoints' in hit: line = re.sub(r'\+\s*[3-9] to your general', '+2 to your general', line)
            if 'Trading' in hit: line = re.sub(r'\+\s*30 Trading', '+20 Trading', line)
            if 'TroopMorale' in hit: line = re.sub(r'\+\s*4 Morale', '+3 Morale', line)
            if 'MovementPoints' in hit: line = re.sub(r'\+\s*\d+\s*%\s*(to )?[Mm]ovement( [Pp]oints)?', '+30% Movement', line)
            fixed += line != m.group(2)
            return '{%s}%s' % (k, line)
        s = re.sub(r'(?m)^\{([^}]+)\}([^\r\n]*)', fix, s)
        open(q, 'wb').write(b[:2] + s.encode('utf-16-le'))
    print('balance caps:', n, '- effects text lines fixed:', fixed)

if __name__ == '__main__':
    main(sys.argv[1])
