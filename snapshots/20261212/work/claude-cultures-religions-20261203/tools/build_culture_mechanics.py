"""Culture mechanics stage: 8 traits (EDCT, before the first Trigger) + english VnVs text, on live.
usage: python tools/build_culture_mechanics.py   (writes stage-culture-mechanics/data + BASE.json; the nut is already in game-script)"""
import os, re, json, hashlib
MOD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
OUT = 'stage-culture-mechanics'
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
T = [  # name, [(level, effects, title, desc)]
 ('DLVA_Tourney', [('DLVA_Tourney_1', [('Chivalry', 1), ('Command', 1)], 'Champion of the Lists', 'He rode in his lord\'s tournament and came away with honour, a prize and a name men remember.')]),
 ('DLVA_Porphyrogennetos', [('DLVA_Porphyrogennetos_1', [('Authority', 2), ('Influence', 1)], 'Born in the Purple', 'Born in the porphyry chamber of the palace while his father reigned, he is the court\'s rightful hope.')]),
 ('DLVA_CourtSchemer', [('DLVA_CourtSchemer_1', [('Loyalty', -2), ('Influence', 1)], 'Court Schemer', 'Eunuchs and courtiers whisper his name in the corridors of the palace. He listens.')]),
 ('DLVA_Muqta', [('DLVA_Muqta_1', [('Finance', 1), ('Loyalty', -1)], 'Iqta Holder', 'He holds the revenues of his province as an iqta, a grant for service. It pays well, and it makes a man think of the land as his own.')]),
 ('DLVA_Hajji', [('DLVA_Hajji_1', [('Piety', 3), ('Influence', 2), ('Authority', 1)], 'Hajji', 'He made the pilgrimage to Mecca in such state that the price of gold fell in every city he passed.')]),
 ('DLVA_GriotFame', [('DLVA_GriotFame_1', [('Authority', 1)], 'Sung by the Griots', 'The griots have begun to sing of his conquests.'),
                     ('DLVA_GriotFame_2', [('Authority', 2), ('Influence', 1)], 'Hero of the Epic', 'His deeds are woven into the epic the griots sing at every court.'),
                     ('DLVA_GriotFame_3', [('Authority', 3), ('Influence', 2)], 'Lion of the Songs', 'Generations will learn his name from the griots, as they learned Sundiata\'s.')]),
 ('DLVA_Solomonic', [('DLVA_Solomonic_1', [('Authority', 2), ('Piety', 1)], 'Heir of Solomon', 'He claims descent from Solomon and the Queen of Sheba, and the Church of Ethiopia upholds the claim.')]),
]
os.makedirs(OUT + '/data/text/english', exist_ok=True)
p = MOD + '/export_descr_character_traits.txt'; t = open(p, encoding='utf-8', errors='surrogateescape', newline='').read()
nl = '\r\n' if '\r\n' in t else '\n'
assert 'Trait DLVA_Tourney' not in t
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
vt = raw[2:].decode('utf-16-le'); assert '{DLVA_Tourney_1}' not in vt
add = ''
for name, levels in T:
    for lv, eff, title, desc in levels:
        ef = ', '.join(('%+d %s' % (val, e)) for e, val in eff)
        add += '{%s}\t%s\r\n{%s_desc}\t%s\r\n{%s_effects_desc}\t%s\r\n' % (lv, title, lv, desc, lv, ef)
vt = vt.rstrip() + '\r\n' + add
open(OUT + '/data/text/english/export_VnVs.txt', 'wb').write(b'\xff\xfe' + vt.encode('utf-16-le'))
json.dump({'base': {'/export_descr_character_traits.txt': sha(p), '/text/english/export_VnVs.txt': sha(v)}, 'new_files': []}, open(OUT + '/BASE.json', 'w'), indent=1)
print('traits', len(T), 'EDCT', sha(p)[:8], 'VnVs', sha(v)[:8])
