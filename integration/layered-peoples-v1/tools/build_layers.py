"""Layered peoples: patch a live dlva_culture_depth.nut with tools/layers/*.nut.
usage: py -3.13 -I build_layers.py LIVE_dlva_culture_depth.nut OUTPUT.nut
Reads the culture tables from the live file, so none of that data is kept here. Stops if any anchor
in the live file has changed. TAG = regional culture -> (rcg, rcs) tag pair, in the order of the RC table,
the same rule as the module's own builder. Run it on whatever is live before any install."""
import re, os, sys, hashlib
here = os.path.dirname(os.path.abspath(__file__))
src, dst = sys.argv[1:3]
raw = open(src, 'rb').read(); t = raw.decode('utf-8'); crlf = '\r\n' in t; t = t.replace('\r\n', '\n')
if 'dlvaLayers' in t: sys.exit('this file already has the layers')
b = t[t.index('local RC = {'):]; b = b[:b.index('\n}')]
order = re.findall(r'(?m)^    (\w+) = \{', b)
if (order.index('greek'), order.index('celtic'), order.index('basque')) != (27, 1, 15): sys.exit('the order of the RC table changed: check the tag rule')
TAG = 'local TAG = {\n' + ''.join('    %s = ["rcg_%d", "rcs_%d"],\n' % (k, i // 9 + 1, i % 9 + 1) for i, k in enumerate(order)) + '}\n'
rd = lambda n: open(os.path.join(here, 'layers', n), encoding='utf-8').read().replace('\r\n', '\n')
core, tick = rd('layers_core.nut'), rd('layers_tick.nut')
E = [
    ('local function rcOf(st) {', TAG + core + 'local function rcOf(st) {'),
    ('    return (n != null && n in REGION_RC) ? REGION_RC[n] : null\n}',
     '    local a = adoptedOf(n); if (a != null && a in RC) return a\n    return (n != null && n in REGION_RC) ? REGION_RC[n] : null\n}'),
    ('// ---------------------------------------------------------------- culture clash',
     tick + '\n// ---------------------------------------------------------------- culture clash'),
    ('    state.lastTurn = t\n', '    state.lastTurn = t\n    try { layersYear(t) } catch (e) { log("layers failed: " + e) }\n'),
]
for a, r in E:
    if t.count(a) != 1: sys.exit('anchor found %d times: %s' % (t.count(a), a[:60]))
    t = t.replace(a, r)
out = (t.replace('\n', '\r\n') if crlf else t).encode('utf-8')
open(dst, 'wb').write(out)
print(hashlib.sha256(raw).hexdigest()[:8], '->', hashlib.sha256(out).hexdigest()[:8], len(order), 'cultures')
