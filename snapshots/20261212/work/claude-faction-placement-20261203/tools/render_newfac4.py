"""Render house-style arms for the 4 factions from Codex proposals (12-08); checks uniqueness against herald_render.B."""
import sys, os, json
sys.argv = [sys.argv[0], 'herald/charges'] + sys.argv[1:]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import herald_render as HR
N = {
 'shanga': ('plain', ['te'], 'ship', 'ar', 'dhow of the Lamu Archipelago'),
 'calos': ('plain', ['az'], 'fish', 'or', 'estuary fisheries of Mound Key'),
 'kuelap': ('plain', ['te'], 'castle', 'ar', 'the walls of Kuelap'),
 'alwa': ('plain', ['pu'], 'cross_pattee', 'or', 'Nubian cross of Soba'),
}
sig = {(b[0], tuple(b[1]), b[2], b[3]): f for f, b in HR.B.items()}
for f, b in N.items():
    k = (b[0], tuple(b[1]), b[2], b[3]); assert k not in sig, (f, sig[k]); sig[k] = f
OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
for f, b in N.items():
    big, small = HR.render(b); big.save('%s/%s_big.png' % (OUT, f)); small.save('%s/%s_small.png' % (OUT, f))
json.dump({f: 'herald' for f in N}, open(OUT + '/plan.json', 'w'), indent=0); print(len(N), 'rendered')
