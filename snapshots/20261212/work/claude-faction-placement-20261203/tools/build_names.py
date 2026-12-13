"""Build staged expanded.txt + campaign_descriptions.txt (both mirrors) from names/faction-names-1180.txt.
usage: build_names.py LIVE_DATA OUT_DATA"""
import sys, re, os, json, hashlib
L, O = sys.argv[1:3]
HERE = os.path.dirname(os.path.abspath(__file__))
rows = []
for l in open(os.path.join(HERE, '..', 'names', 'faction-names-1180.txt'), encoding='utf-8'):
    if l.strip() and not l.startswith('#'):
        p = [x.strip() for x in l.rstrip('\n').split('|')]; assert len(p) == 8, p; rows.append(p)
# native/endonym forms kept from the old picker titles (moved into the description's first line)
ENDO = {'scotland': 'Rìoghachd na h-Alba', 'france': 'Royaume de France', 'holy_roman_empire': 'Heiliges Römisches Reich',
        'venice': 'Repùblica de Venèsia', 'lombard_league': 'La Lega Lombarda', 'denmark': 'Danmarkar ríki',
        'almohads': 'al-Dawla al-Muwahhidiyya', 'byzantine_empire': 'Basileia ton Rhomaion', 'hungary': 'Magyar Királyság',
        'novgorod': 'Gospodin Velikii Novgorod', 'castile': 'Reino de Castilla', 'leon': 'Reino de León', 'champagne': 'Comté de Champagne et de Brie', 'burgundy': 'Duché de Bourgogne', 'savoy': 'Comté de Savoie', 'montferrat': 'Marchesato del Monferrato', 'brandenburg': 'Mark Brandenburg', 'wanka': 'Wanka (Xauxa)', 'cajamarca': 'Kasha Marka', 'chimor': 'Chimor (Chimú)', 'mexico': 'Imperio Mexicano', 'brazil': 'Império do Brasil', 'gran_colombia': 'República de Colombia', 'central_america': 'República Federal de Centro América', 'haiti': 'Empire d’Haïti', 'new_spain': 'Virreinato de Nueva España', 'peru': 'Virreinato del Perú', 'papal_states': 'Patrimonium Sancti Petri',
        'norway': 'Noregsveldi', 'cilicia': 'Kilikiayi Haykakan Ishkhanutyun', 'england': 'Royaume d\'Angleterre'}
UNITS = [('SPY', 'Spy'), ('ASSASSIN', 'Assassin'), ('DIPLOMAT', 'Minister'), ('ADMIRAL', 'Fleet'), ('GENERAL', 'Army'),
         ('NAMED_CHARACTER', 'Lord'), ('NAMED_GENERAL', None), ('PRINCESS', 'Princess'), ('MERCHANT', 'Merchant'), ('PRIEST', 'Priest'),
         ('VILLAGE', 'Village'), ('TOWN', 'Town'), ('LARGE_TOWN', 'Large Town'), ('CITY', 'City'), ('LARGE_CITY', 'Large City'),
         ('HUGE_CITY', 'Metropolis'), ('WOODEN_CASTLE', 'Motte and Bailey'), ('STONE_KEEP', 'Wooden Castle'), ('CASTLE', 'Castle'),
         ('LARGE_CASTLE', 'Fortress'), ('FORTRESS', 'Citadel'), ('STAR_FORT', 'Star Fort'), ('FORT', 'Fort'), ('PORT', 'Port'),
         ('DOCK', 'Docks'), ('FISHING_VILLAGE', 'Fishing Village'), ('WATCHTOWER', 'Watchtower')]
def keys_for(fid, short, formal, lt, ht, ln, hn, noble):
    U = fid.upper(); k = {}
    k[U] = short; k['ST_' + U] = '\t' + short
    for s, lab in UNITS: k[f'EMT_{U}_{s}'] = f"{lab or noble} - The {formal}"
    k[f'EMT_{U}_CAPITAL'] = f"Capital of the {formal}"
    k[f'EMT_{U}_FACTION_LEADER'] = f"The {lt}"; k[f'EMT_{U}_FACTION_LEADER_TITLE'] = lt
    k[f'EMT_{U}_FACTION_HEIR'] = f"The Heir of the {formal}"; k[f'EMT_{U}_FACTION_HEIR_TITLE'] = ht
    k[f'EMT_{U}_FACTION_LEADER_NAME'] = f"{ln} %S"; k[f'EMT_{U}_FACTION_HEIR_NAME'] = f"{hn} %S"
    k[f'EMT_{U}_FORMER_FACTION_LEADER_TITLE'] = lt.split(' of ')[0]
    for v, t in (('ATTACK_ARMY', 'Your forces attack an army of {}'), ('ATTACK_NAVY', 'Your forces attack a fleet of {}'),
                 ('AMBUSH_ARMY', 'Your forces ambush an army of {}'), ('ATTACKED_ARMY', 'Your forces are attacked by an army of {}'),
                 ('ATTACKED_NAVY', 'Your forces are attacked by a fleet of {}'), ('AMBUSHED_ARMY', 'Your forces are ambushed by an army of {}')):
        k[f'EMT_YOUR_FORCES_{v}_{U}'] = t.format(short)
    k[f'EMT_VICTORY_{U}'] = f"Victory for {short}"
    return k
def patch(text, kv, append_order):
    nl = '\r\n' if '\r\n' in text else '\n'; seen = set()
    def sub(m):
        key = m.group(1)
        if key in kv: seen.add(key); return '{' + key + '}' + kv[key]
        return m.group(0)
    out = re.sub(r'^\{(\w+)\}([^\r\n]*)', sub, text, flags=re.M)
    add = [k for k in append_order if k not in seen]
    if add:
        if not out.endswith(nl): out += nl
        out += '¬ DLVA 1180 faction naming (claude-faction-placement-20261203)' + nl + nl.join('{' + k + '}' + kv[k] for k in add) + nl
    return out, len(seen), len(add)
rd = lambda p: open(p, 'rb').read().decode('utf-16')
wr = lambda p, s: (os.makedirs(os.path.dirname(p), exist_ok=True), open(p, 'wb').write(b'\xff\xfe' + s.encode('utf-16-le')))
EX = {}; order = []
for r in rows:
    kk = keys_for(*r); EX.update(kk); order += list(kk)
rep = {}
for rel in ('text/expanded.txt', 'text/english/expanded.txt'):
    s, n, a = patch(rd(os.path.join(L, rel)), EX, order); wr(os.path.join(O, rel), s); rep[rel] = dict(replaced=n, added=a)
CD = {}; corder = []
for fid, short, formal, *_ in rows:
    CD[f'IMPERIAL_CAMPAIGN_{fid.upper()}_TITLE'] = formal
for rel in ('text/campaign_descriptions.txt', 'text/english/campaign_descriptions.txt'):
    t = rd(os.path.join(L, rel))
    for fid, e in ENDO.items():
        k = f'IMPERIAL_CAMPAIGN_{fid.upper()}_DESCR'
        t = re.sub(r'^(\{' + k + r'\})(?!' + re.escape(e) + ')', lambda m: m.group(1) + e + r'.\n\n', t, count=1, flags=re.M)
    # only replace titles that exist; never add picker entries
    t2 = re.sub(r'^\{(IMPERIAL_CAMPAIGN_\w+_TITLE)\}[^\r\n]*', lambda m: '{' + m.group(1) + '}' + CD[m.group(1)] if m.group(1) in CD else m.group(0), t, flags=re.M)
    wr(os.path.join(O, rel), t2); rep[rel] = dict(titles=len(re.findall(r'^\{IMPERIAL_CAMPAIGN_\w+_TITLE\}', t2, re.M)))
for rel in rep: rep[rel]['sha256'] = hashlib.sha256(open(os.path.join(O, rel), 'rb').read()).hexdigest(); rep[rel]['live_sha256'] = hashlib.sha256(open(os.path.join(L, rel), 'rb').read()).hexdigest()
json.dump(rep, open(os.path.join(O, '..', 'BUILD.json'), 'w'), indent=1); print(json.dumps(rep, indent=1))
