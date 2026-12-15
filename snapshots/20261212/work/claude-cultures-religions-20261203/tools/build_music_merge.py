"""Merge-plan step 5, music. Adds only. stage-music-merge/: 18 official Kingdoms tracks from VKU, 7 Aeranis (Broken Crescent soundtrack) tracks
from BCBuff's Music pack. Tsardoms music is not used: it is mostly commercial recordings. Built on LIVE descr_sounds_music.txt."""
import re, os, sys, json, struct, hashlib, shutil
S = r'C:\Users\ian_c\Documents\DLVA\Sources'; MOD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
VKU = S + r'\vanilla_kingdoms_uncompromised\data\sounds\music'; OUT = 'stage-music-merge'; h = lambda b: hashlib.sha256(b).hexdigest()
A = '(Americas_'; W = '(Aeranis_WI_'; me, am = 'middle_eastern', 'mesoamerican'
PLAN = [(am, 'MUSIC_STRATMAP_SUMMER', [A + 'Campaign)_Temple_Dreams_0%d.mp3' % i for i in range(1, 8)]),
 (am, 'MUSIC_BATTLE_TENSION', [A + 'Tension)_Lone_Wanderer.mp3']), (am, 'MUSIC_BATTLE_MOBILIZE', [A + 'Mobilize)_Eagle_Totem.mp3']),
 (am, 'MUSIC_BATTLE_BATTLE', [A + 'Battle)_Rip_Out_My_Beating_Heart.mp3']), (am, 'MUSIC_PREBATTLE_SCROLL', [A + 'Campaign_Battle)_Dream_Sky.mp3']),
 (am, 'MUSIC_CAMPAIGN_LOADING', [A + 'Loading)_Earth_And_Clay.mp3', A + 'Main_Menu)_Discovery.mp3'])]
for k in ('CLOSE', 'AVERAGE', 'CRUSHING'):
    for r in ('RESULT', 'RESULT_STRAT'):
        PLAN += [(am, 'MUSIC_%s_WIN_%s' % (r, k), [A + 'Win)_Shining_Sparrow.mp3']), (am, 'MUSIC_%s_LOSE_%s' % (r, k), [A + 'Lose)_Spirit_Passing.mp3'])]
PLAN += [(am, 'MUSIC_RESULT_DRAW', [A + 'Lose)_Spirit_Passing.mp3']), (am, 'MUSIC_RESULT_STRAT_DRAW', [A + 'Lose)_Spirit_Passing.mp3']),
 ('northern_european', 'MUSIC_CAMPAIGN_LOADING', ['(Britannia_Main_Menu)_Dream_of_Albion.mp3']), (me, 'MUSIC_CAMPAIGN_LOADING', ['(Crusades_Frontend)_Dry_Well.mp3']),
 ('northern_european', 'MUSIC_CREDITS2', ['(Kingdoms_Credits)_Lift_Thine_Eyes.mp3']),
 (me, 'MUSIC_STRATMAP_SUMMER', [W + 'Camp_Map_%d).mp3' % i for i in range(1, 5)]), (me, 'MUSIC_BATTLE_TENSION', [W + 'Tension).mp3']),
 (me, 'MUSIC_BATTLE_MOBILIZE', [W + 'Mobilize_1).mp3']), (me, 'MUSIC_BATTLE_BATTLE', [W + 'Battle_1).mp3'])]
p = MOD + r'\descr_sounds_music.txt'; raw = open(p, 'rb').read(); L = raw.decode('latin-1').splitlines(keepends=True); nl = '\r\n' if b'\r\n' in raw else '\n'
ins = {}
for typ, st, tr in PLAN:
    s = next(i for i, l in enumerate(L) if l.split(';')[0].split() == ['music_type', typ])
    q = next(i for i in range(s + 1, len(L)) if L[i].split(';')[0].split()[:2] == ['state', st])
    assert not any(L[i].split()[:1] == ['music_type'] for i in range(s + 1, q)), (typ, st)
    e = next(i for i in range(q + 1, len(L)) if L[i].split(';')[0].split() == ['end']); blk = L[q:e]
    assert sum(x.split()[:1] == ['event'] for x in blk) == 1 and any(x.split()[:1] == ['folder'] for x in blk) and not any(x.split()[:1] == ['state'] for x in blk[1:]), (typ, st)
    assert e not in ins; ins[e] = ['\t\t\t\t' + t + nl for t in tr]
new = []
for i, l in enumerate(L): new += ins.get(i, []) + [l]
added = [x for v in ins.values() for x in v]; b = ''.join(new).encode('latin-1')
need = sorted({x.strip() for x in added})
if os.path.isdir(OUT): shutil.rmtree(OUT)
os.makedirs(OUT + '/data/sounds/music')
bc = S + r'\BCBuff\data\sounds\Music'; ix = open(bc + '.idx', 'rb').read(); dat = open(bc + '.dat', 'rb'); pack = {}
for m in re.finditer(rb'data/sounds/music/([\x20-\x7e]+?\.mp3)', ix): pack[m[1].decode()] = struct.unpack('<2I', ix[m.start() - 24:m.start() - 16])
live = {f.lower() for f in os.listdir(MOD + r'\sounds\music')}
for t in need:
    assert t.lower() not in live, t
    if t.startswith(W): o, n = pack[t]; dat.seek(o); d = dat.read(n)
    else: d = open(VKU + '\\' + t, 'rb').read()
    assert d[:3] == b'ID3' or d[0] == 0xff, t
    open(OUT + '/data/sounds/music/' + t, 'wb').write(d)
open(OUT + '/data/descr_sounds_music.txt', 'wb').write(b)
json.dump({'base': {'/descr_sounds_music.txt': h(raw)}, 'new_files': ['/sounds/music/' + t for t in need]}, open(OUT + '/BASE.json', 'w'), indent=1)
open(OUT + '/CREDITS-MUSIC.md', 'w', encoding='utf-8').write('# Added music\n\n## Medieval II: Total War Kingdoms (official soundtrack, via VKU)\nRichard Vaughan, Jeff van Dyck, Angela van Dyck. Copyright Creative Assembly / SEGA.\n\n'
 + ''.join('- %s\n' % t for t in need if not t.startswith(W)) + '\n## Broken Crescent (via Buff and Shine 2.2)\nCredited there to Aeranis, "Official BC Musical Soundtrack". Terms not found: ask the Broken Crescent team before a public release.\n\n' + ''.join('- %s\n' % t for t in need if t.startswith(W)))
print('music', h(raw)[:8], '->', h(b)[:8], 'files', len(need), 'lines added', len(added), 'MB', sum(os.path.getsize(OUT + '/data/sounds/music/' + t) for t in need) // 2**20)
