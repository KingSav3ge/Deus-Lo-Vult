"""Butana to Alwa; proper leader/heir names for Shanga and Alwa. usage: post_newfac4.py STAGE_DATA"""
import re, sys
D = sys.argv[1]; SP = D + '/world/maps/campaign/imperial_campaign/descr_strat.txt'
t = open(SP, encoding='latin-1', newline='').read()
assert '\r\n' not in t
# --- Butana (Eser_Province) from slave to alwa ---
sl = re.search(r'(?ms)^faction[ \t]+slave,.*?(?=^faction[ \t]+\w+,)', t)
s = sl.group(0)
p = re.search(r'(?m)^[ \t]+region[ \t]+Eser_Province[ \t]*$', s)
a = s.rfind('\nsettlement\n', 0, p.start()) + 1; b = s.index('\n}\n', p.end()) + 3
block = s[a:b]; s2 = s[:a] + s[b:]
reb = re.search(r'(?m)^character[ \t]+sub_faction makuria, Zacharias, general[^\n]*x 2985, y 501\n(?:(?:traits|army|unit)\b[^\n]*\n)+', s2)
units = re.findall(r'(?m)^unit[ \t]+(.+?)[ \t]+exp', reb.group(0)); s2 = s2[:reb.start()] + s2[reb.end():]
block = re.sub(r'(?m)^([ \t]*faction_creator[ \t]+)\w+', r'\1alwa', block)
t = t[:sl.start()] + s2 + t[sl.end():]
al = re.search(r'(?ms)^faction alwa,.*?\n}\n', t)   # first settlement block of alwa
t = t[:al.end()] + block + t[al.end():]
cap = 'character\tZacharias, general, male, age 30, x 2985, y 501\ntraits GoodCommander 2 , LoyaltyStarter 1 , ReligionStarter 1\narmy\n' + \
      ''.join('unit\t\t%s\t\texp 0 armour 0 weapon_lvl 0\n' % u for u in ['Nubian Archers', 'ME Spear Militia', 'ME Spear Militia']) + '\n'
h = re.search(r'(?ms)^character\tAlwa_Deputy.*?\n\n', t); t = t[:h.end()] + cap + t[h.end():]
# --- names ---
REN = {'Shanga_Elder': 'Hasan of_Shanga', 'Shanga_Deputy': 'Ali of_Shanga',
       'Alwa_Elder': 'Basileios of_Alwa', 'Alwa_Deputy': 'Dawit of_Alwa'}
for o, n in REN.items(): t = t.replace('character\t' + o + ',', 'character\t' + n + ',')
open(SP, 'w', encoding='latin-1', newline='').write(t)
NP = D + '/descr_names.txt'; dn = open(NP, encoding='latin-1', newline='').read(); nl = '\r\n' if '\r\n' in dn else '\n'
def pool(f, sec, names):
    global dn
    m = re.search(r'(?m)^faction:\s*' + f + r'\s*$', dn); assert m, f
    e = re.search(r'(?m)^faction:', dn[m.end():]); end = m.end() + (e.start() if e else len(dn) - m.end())
    body = dn[m.end():end]; sm = re.search(r'(?m)^\s*' + sec + r'\s*$', body); assert sm, (f, sec)
    have = {x.strip() for x in body.split(nl)}
    add = ''.join('\t\t%s%s' % (x, nl) for x in names if x not in have)
    q = m.end() + sm.end() + len(nl); dn = dn[:q] + add + dn[q:]
pool('shanga', 'characters', ['Hasan', 'Ali', 'Sulayman', 'Muhammad', 'Abu_Bakr', 'Daud', 'Uthman', 'Yusuf'])
pool('shanga', 'surnames', ['of_Shanga', 'of_Pate', 'of_Manda'])
pool('alwa', 'characters', ['Basileios', 'Dawit', 'Georgios', 'Zacharias', 'Mikael', 'Iesou', 'Kyriakos', 'Marianos'])
pool('alwa', 'surnames', ['of_Alwa', 'of_Soba'])
open(NP, 'w', encoding='latin-1', newline='').write(dn)
TP = D + '/text/english/names.txt'; nt = open(TP, 'rb').read().decode('utf-16')
have = set(re.findall(r'\{([^}]+)\}', nt)); add = []
for k in ['Hasan', 'Ali', 'Sulayman', 'Muhammad', 'Abu_Bakr', 'Daud', 'Uthman', 'Yusuf', 'of_Shanga', 'of_Pate', 'of_Manda',
          'Basileios', 'Dawit', 'Georgios', 'Zacharias', 'Mikael', 'Iesou', 'Kyriakos', 'Marianos', 'of_Alwa', 'of_Soba']:
    if k not in have: add.append(k)
NL = '\r\n'; nt = nt.rstrip(NL) + NL + ''.join('{%s}%s%s' % (k, k.replace('_', ' '), NL) for k in add)
open(TP, 'wb').write(bytes([255, 254]) + nt.lstrip('﻿').encode('utf-16-le'))
print('butana units were', units, '; names added', add)
