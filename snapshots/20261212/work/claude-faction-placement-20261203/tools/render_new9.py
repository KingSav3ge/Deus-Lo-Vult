"""Render house-style arms for the 9 community factions added 12-06/07; checks uniqueness against herald_render.B."""
import sys, os, json
sys.argv = [sys.argv[0], 'herald/charges'] + sys.argv[1:]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import herald_render as HR
N = {
 'upemba_communities': ('plain', ['sa'], 'cross_pattee', 'te', 'Kisalian copper cross ingots'),
 'mowachaht_yuquot': ('plain', ['sa'], 'fish', 'ar', 'Nuu-chah-nulth whalers of Yuquot'),
 'igbo_ukwu_communities': ('plain', ['ve'], 'spiral', 'or', 'Igbo-Ukwu bronze spirals'),
 'ntusi_communities': ('plain', ['ve'], 'bull', 'ar', 'cattle herds of Ntusi'),
 'haida_communities': ('plain', ['gu'], 'bird', 'sa', 'Raven'),
 'musqueam_communities': ('plain', ['ve'], 'fish', 'ar', 'Fraser river salmon'),
 'aztalan_communities': ('plain', ['te'], 'tower', 'sa', 'palisaded town of Aztalan'),
 'guayabo_communities': ('plain', ['sk'], 'roundels', 'or', 'stone spheres and causeways'),
 'upper_xingu_communities': ('plain', ['ve'], 'tree', 'or', 'garden towns of Kuhikugu'),
}
sig = {(b[0], tuple(b[1]), b[2], b[3]): f for f, b in HR.B.items()}
for f, b in N.items():
    k = (b[0], tuple(b[1]), b[2], b[3]); assert k not in sig, (f, sig[k]); sig[k] = f
OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
for f, b in N.items():
    big, small = HR.render(b); big.save('%s/%s_big.png' % (OUT, f)); small.save('%s/%s_small.png' % (OUT, f))
json.dump({f: 'herald' for f in N}, open(OUT + '/plan.json', 'w'), indent=0); print(len(N), 'rendered')
