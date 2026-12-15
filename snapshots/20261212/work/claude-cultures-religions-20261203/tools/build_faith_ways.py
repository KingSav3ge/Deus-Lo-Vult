"""Faith ways stage: 4 traits (EDCT, before the first Trigger) + english VnVs text, on live.
usage: python tools/build_faith_ways.py   (writes stage-faith-ways/data + BASE.json; the nut is already in game-script)"""
import os, re, json, hashlib
MOD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
OUT = 'stage-faith-ways'
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
T = [  # name, [(level, effects, title, desc)]
 ('DLVA_Pilgrim', [('DLVA_Pilgrim_1', [('Piety', 2), ('Authority', 1)], 'Pilgrim', 'He has walked the pilgrim road and knelt at the shrine. The Church and his people remember it.')]),
 ('DLVA_SkyFavour', [('DLVA_SkyFavour_1', [('Command', 1), ('Authority', 1), ('TroopMorale', 1)], 'Favoured by the Sky', 'The shamans read a fair sky at the spring rites: Tengri favours him this year.')]),
 ('DLVA_PerkunasBlessing', [('DLVA_PerkunasBlessing_1', [('TroopMorale', 1), ('Command', 1)], 'Blessed by Perkunas', 'A sacrifice was made for him in the sacred grove. The thunder god rides with him until spring.')]),
 ('DLVA_SpiritGuide', [('DLVA_SpiritGuide_1', [('Piety', 1), ('Command', 1), ('Influence', 1)], 'Spirit Guide', 'He fasted alone in the wild until a spirit came to him in a vision. It walks with him still.')]),
]
os.makedirs(OUT + '/data/text/english', exist_ok=True)
p = MOD + '/export_descr_character_traits.txt'; t = open(p, encoding='utf-8', errors='surrogateescape', newline='').read()
nl = '\r\n' if '\r\n' in t else '\n'
assert 'Trait DLVA_Pilgrim' not in t
blk = ''
for name, levels in T:
    blk += 'Trait ' + name + nl + '    Characters family' + nl + nl
    for i, (lv, eff, _, _) in enumerate(levels):
        blk += '    Level ' + lv + nl + '        Description ' + lv + '_desc' + nl + '        EffectsDescription ' + lv + '_effects_desc' + nl + '        Threshold  ' + str(i + 1) + nl + nl
        for e, v in eff: blk += '        Effect ' + e + '  ' + str(v) + nl
        blk += nl
    blk += ';------------------------------------------' + nl
m = re.search(r'(?m)^Trigger\s', t); t = t[:m.start()] + blk + t[m.start():]
open(OUT + '/data/export_descr_character_traits.txt', 'w', encoding='utf-8', errors='surrogateescape', newline='').write(t)
v = MOD + '/text/english/export_VnVs.txt'; raw = open(v, 'rb').read(); assert raw[:2] == b'\xff\xfe'
vt = raw[2:].decode('utf-16-le'); assert '{DLVA_Pilgrim_1}' not in vt
add = ''
for name, levels in T:
    for lv, eff, title, desc in levels:
        ef = ', '.join(('%+d %s' % (val, e)) for e, val in eff)
        add += '{%s}\t%s\r\n{%s_desc}\t%s\r\n{%s_effects_desc}\t%s\r\n' % (lv, title, lv, desc, lv, ef)
vt = vt.rstrip() + '\r\n' + add
open(OUT + '/data/text/english/export_VnVs.txt', 'wb').write(b'\xff\xfe' + vt.encode('utf-16-le'))
json.dump({'base': {'/export_descr_character_traits.txt': sha(p), '/text/english/export_VnVs.txt': sha(v)}, 'new_files': []}, open(OUT + '/BASE.json', 'w'), indent=1)
print('traits', len(T), 'EDCT', sha(p)[:8], 'VnVs', sha(v)[:8])
