"""Byzantium: tie Andronikos Komnenos (Manuel's first cousin, emperor 1183) into the Komnenos tree through
Isaakios (sebastokrator, d. c.1152) and Alexios I (d. 1118), so Manuel's line has two adult men besides
the boy Alexios II. Alexios I takes 'Aleksios Komnenos'; the boy Alexios II becomes 'Aleksios Porfyrogennitos'
(born in the purple), a new surname key. usage: byz_family.py LIVE_DATA OUT_DATA"""
import re, sys, os
L, O = sys.argv[1:3]
C = '/world/maps/campaign/imperial_campaign/descr_strat.txt'
t = open(L + C, encoding='latin-1', newline='').read(); nl = '\r\n' if '\r\n' in t else '\n'
lines = t.split(nl)
a = next(i for i, l in enumerate(lines) if re.match(r'faction\s+byzantine_empire,', l))
b = next(i for i in range(a + 1, len(lines)) if lines[i].startswith('faction'))
blk = lines[a:b]
assert any(l.startswith('character\tAndronikos Komnenos, named character') for l in blk)
for nm in ('Eirini Doukas', 'Isaakios Komnenos', 'Eirini Bagrationi', 'Aleksios Porfyrogennitos'):
    assert not any(re.match(r'character(_record)?\t(sub_faction \w+, )?%s,' % re.escape(nm), l) for l in lines), nm
n = 0
for i in range(a, b):
    if lines[i].startswith('character_record\tAleksios Komnenos, male, age 10'):
        lines[i] = lines[i].replace('Aleksios Komnenos', 'Aleksios Porfyrogennitos'); n += 1
    if lines[i].startswith('relative\tManouil Komnenos,'):
        assert lines[i].count('Aleksios Komnenos') == 1
        lines[i] = lines[i].replace('Aleksios Komnenos', 'Aleksios Porfyrogennitos'); n += 1
assert n == 2
anchor = next(i for i in range(a, b) if lines[i].startswith('character_record\tMaria Porfyrogenniti,'))
lines[anchor + 1:anchor + 1] = [
    'character_record\tAleksios Komnenos, male, age 90, dead 62, never_a_leader',     # Alexios I, d. 1118
    'character_record\tEirini Doukas, female, age 90, dead 47, never_a_leader',       # Irene Doukaina, d. c.1133
    'character_record\tIsaakios Komnenos, male, age 90, dead 28, never_a_leader',     # sebastokrator, d. after 1152
    'character_record\tEirini Bagrationi, female, age 90, dead 30, never_a_leader']   # Kata of Georgia, called Irene
k = next(i for i in range(a, b + 4) if lines[i].startswith('relative\tIoannis Komnenos, Eirini, Manouil Komnenos'))
lines[k + 1:k + 1] = ['relative\tIsaakios Komnenos, Eirini Bagrationi, Andronikos Komnenos, end',
                      'relative\tAleksios Komnenos, Eirini Doukas, Ioannis Komnenos, Isaakios Komnenos, end']
os.makedirs(os.path.dirname(O + C), exist_ok=True)
open(O + C, 'w', encoding='latin-1', newline='').write(nl.join(lines))
# surname key
dn = open(L + '/descr_names.txt', encoding='latin-1', newline='').read()
fa = dn.index('faction: byzantine_empire')
m = re.compile(r'(\r\n|\r|\n)([ \t]*)Porfyrogenniti(?=[ \t]*(\r\n|\r|\n))').search(dn, fa)
assert m and m.start() < dn.index('faction:', fa + 10)
dn = dn[:m.end()] + m.group(1) + m.group(2) + 'Porfyrogennitos' + dn[m.end():]
open(O + '/descr_names.txt', 'w', encoding='latin-1', newline='').write(dn)
nb = open(L + '/text/english/names.txt', 'rb').read(); assert nb[:2] == b'\xff\xfe'
nt = nb[2:].decode('utf-16-le'); assert '{Porfyrogennitos}' not in nt
nt = nt.rstrip('\r\n') + '\r\n{Porfyrogennitos}Porfyrogennitos\r\n'
os.makedirs(O + '/text/english', exist_ok=True)
open(O + '/text/english/names.txt', 'wb').write(b'\xff\xfe' + nt.encode('utf-16-le'))
print('ok')
