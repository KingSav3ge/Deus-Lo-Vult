"""Stage the seven CC BY-SA 0 A.D. tracks (Omri Lahav) from EBII for DLVA's middle_eastern music (North Africa, Egypt,
the Near East): copies the mp3s as data/sounds/music/0AD_<name>.mp3 and adds them to the middle_eastern
MUSIC_STRATMAP_SUMMER event of the LIVE descr_sounds_music.txt. Nothing else from EBII (other tracks are barred).
usage: python tools/build_music_ebii.py   -> stage-music-ebii/ (+ BASE.json, CREDITS-EBII.md)"""
import hashlib, json, os, shutil
MOD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
SRC = r'C:\Users\ian_c\Documents\DLVA\Sources\ebii\data\sounds\music'
OUT = 'stage-music-ebii'
TRACKS = ['juno_protect_you', 'mediterranean_waves', 'peaks_of_atlas', 'the_road_ahead', 'valley_of_the_nile', 'ammon-ra', 'land_between_the_two_seas']
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()

os.makedirs(OUT + '/data/sounds/music', exist_ok=True)
new = []
for t in TRACKS:
    dst = '/sounds/music/0AD_' + t + '.mp3'
    assert not os.path.exists(MOD + dst), dst
    shutil.copyfile(os.path.join(SRC, t + '.mp3'), OUT + '/data' + dst); new.append(dst)

p = MOD + '/descr_sounds_music.txt'
t = open(p, encoding='latin-1', newline='').read(); nl = '\r\n'
assert '0AD_' not in t
me = t.index('music_type middle_eastern'); nxt = t.index('music_type mesoamerican')
seg = t[me:nxt]
s = seg.index('state MUSIC_STRATMAP_SUMMER'); e = seg.index('end', s)
add = ''.join('                                0AD_' + x + '.mp3' + nl for x in TRACKS)
line_start = seg.rfind('\n', 0, e) + 1
seg = seg[:line_start] + add + seg[line_start:]
t = t[:me] + seg + t[nxt:]
open(OUT + '/data/descr_sounds_music.txt', 'w', encoding='latin-1', newline='').write(t)

json.dump({'base': {'/descr_sounds_music.txt': sha(p)}, 'new_files': new}, open(OUT + '/BASE.json', 'w'), indent=1)
open(OUT + '/CREDITS-EBII.md', 'w', encoding='utf-8').write(
"""# Music credits: 0 A.D. tracks via Europa Barbarorum II

Seven tracks by **Omri Lahav**, composed for the game **0 A.D.** (Wildfire Games), released under the
**Creative Commons Attribution-ShareAlike (CC BY-SA)** licence, as stated in Europa Barbarorum II's
data/sounds/music/license.txt, item 1. DLVA uses them unchanged, renamed with a `0AD_` prefix:

- Juno Protect You (0AD_juno_protect_you.mp3)
- Mediterranean Waves (0AD_mediterranean_waves.mp3)
- Peaks of Atlas (0AD_peaks_of_atlas.mp3)
- The Road Ahead (0AD_the_road_ahead.mp3)
- Valley of the Nile (0AD_valley_of_the_nile.mp3)
- Ammon-Ra (0AD_ammon-ra.mp3)
- Land between the Two Seas (0AD_land_between_the_two_seas.mp3)

They play on the campaign map in regions with DLVA's middle_eastern music (North Africa, Egypt, the Near East).
Share-alike: these files stay under CC BY-SA in any DLVA release, with this credit in the release notes.
No other Europa Barbarorum II music is used: the rest is licensed to EB only (license.txt items 2-10).
""")
print('music', sha(p)[:8], '->', sha(OUT + '/data/descr_sounds_music.txt')[:8], 'tracks', len(new))
