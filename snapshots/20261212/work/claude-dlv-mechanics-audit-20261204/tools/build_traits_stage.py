"""Build the traits/ancillaries stage (batches 2-4) from live:
  python build_traits_stage.py <live data dir> <out dir>
 2. patch_cities.py: 262 SettlementName references moved onto cities that exist.
 3. patch_training.py: field training for AI lords, 3-year window.
 4. Loseauthority's EffectsDescription keys point at the existing auth*_effects text."""
import sys, os, re, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
live, out = sys.argv[1], sys.argv[2]
py = [sys.executable, '-I']
subprocess.run(py + [os.path.join(HERE, 'lost_cities.py'), live, os.path.join(HERE, '..', 'lost_cities.json')], check=True, stdout=subprocess.DEVNULL)
subprocess.run(py + [os.path.join(HERE, 'patch_cities.py'), live, out], check=True)
edct = os.path.join(out, 'export_descr_character_traits.txt')
subprocess.run(py + [os.path.join(HERE, 'patch_training.py'), edct], check=True)
t = open(edct, 'rb').read().decode('latin-1')
t, k = re.subn(r'(EffectsDescription\s+auth\d)_effects_desc', r'\1_effects', t)
if k != 9: sys.exit('auth keys: %d' % k)
open(edct, 'wb').write(t.encode('latin-1'))
print('auth text keys:', k)
# 5. coronation, Seat of Power and the nobles for every faction (also writes text\ and text\english\ export_ancillaries.txt)
subprocess.run(py + [os.path.join(HERE, 'patch_regalia.py'), out, live, out], check=True)
