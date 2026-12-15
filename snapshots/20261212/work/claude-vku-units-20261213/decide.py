"""Factions' owners file -> decisions.csv (all 140 listed units) and owners.csv (what the build and installer read).
Edit owners.csv (or put a new Factions list in and re-run this) and run install.py --check: no other step is needed."""
import csv, os
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'claude-faction-merge-20261213', 'vku_owners_1180.csv')
LATER = {'Sabadar Militia': 'the Sarbadars are 14th century', 'Dog Soldiers': 'Cheyenne society, 18th-19th century', 'Koitsenko': 'Kiowa society, 18th-19th century',
 'Elephants': 'the VKU crew model and animation are matchlock gunners; an 1180 Ghurid version needs a bow or spear crew model',
 'Elephants Mercs': 'same crew as Elephants'}
HOLD = {'Hornet Throwers': 'its nest projectile needs new records in 4 global effect files (projectile, area effects, effect impacts, flaming projectiles)',
 'Bonnacht': 'the VKU model entry is missing from every VKU modeldb copy; also the same role as Galloglaich'}
SKIP = {'NEC Bodyguard': 'same model and role as NE Bodyguard, the live general for Antioch and Tripoli', 'Skythikon': 'live Skythikoi: same unit, same owner',
 'Latinkon': 'live Latinikon: same model, same owner', 'J Knights Templar': 'live Knights Templar: same model, same owners', 'A Knights Hospitaller': 'live Knights Hospitaller: same model, same owners',
 'Byzantine Guard Archers': 'same role as live Mourtatoi (palace guard archers) and Toxotae', 'Greek Firethrower': 'live Siphonatores: same role and owner',
 'Mangonel': 'same engine and crew as live NE Mangonel', 'Greek Mangonel': 'same engine as the live mangonels, only the crew coat differs', 'Ceitherne': 'the same word and troops as live Irish Kerns',
 'Lettish Crossbowmen': 'live Letts Crossbowmen: same unit', 'Supreme War Captain': 'same model and role as the live Aztec Bodyguard general', 'War Captain': 'same model and role as the live Aztec Bodyguard general',
 'Byzantine Infantry': 'live Castrophilakae: same model, same owner', 'Bulgarian Brigands': 'live Bulgarian Brigands Mercs', 'Welsh Longbowmen': 'live Welsh Longbowmen Mercs', 'Welsh Spearmen': 'live Welsh Spearmen Mercs',
 'Afghan Javelinmen': 'live Afghan Javelinmen Mercs: same model, already owned by the Ghurids', 'Ridire': 'live Irish unit of the same name (Irish Mounted Bodyguard)',
 'Saighdeoir': 'live Irish unit of the same name (Irish Archers)', 'Cliathairi': 'live Irish unit of the same name (Irish Spearmen)',
 'Welsh Hunters Mercs': 'twin of Helwyr: folded in, Ireland added to the Helwyr owners', 'Mercenary Frankish Swordsmen': 'twin of Frankish Swordsmen: folded in'}
# roster balance: generic extras move from full rosters to short culture-mates; identity units stay
BAL = {'SE Town Militia': ('cilicia, duklja, bulgaria', 'Byzantium is over the band; Cilicia and Duklja are short'),
 'Byzantine Spearmen': ('cilicia, duklja, bulgaria', 'as Town Militia'),
 'Byzantine Cavalry': ('cilicia, duklja', 'both lack missile cavalry; Byzantium keeps Skythikoi and gains Vardariotai'),
 'Dismounted Byzantine Lancers': ('duklja', 'Cilicia already has this model; Byzantium is over the band'),
 'L Cavalry Militia': ('semigallians, prussians, estonians', 'all three lack cavalry; Lithuania is over the band'),
 'Baltic Archers': ('semigallians, prussians, estonians', 'Lithuania is over the band'), 'Sudovian Tribesmen': ('prussians, slave', 'Lithuania is over the band'),
 'Giltines Chosen': ('lithuania', 'a Lithuanian goddess; keeps Semigallia and Prussia at the top of the band'),
 'Sodeer Archers': ('antioch, tripoli', 'Jerusalem is over the band'), 'Syrian Militia': ('antioch, tripoli', 'Jerusalem is over the band'), 'Maronites of Lebanon': ('tripoli', 'Mount Lebanon lay in Tripoli; Jerusalem is over the band'),
 'Frankish Axemen': ('tripoli, slave', 'Jerusalem is over the band'), 'Frankish Swordsmen': ('antioch, slave', 'Jerusalem is over the band'), 'Knights of Edessa': ('jerusalem', 'Joscelin of Courtenay and the Edessan Guard are at Jerusalem in DLVA'),
 'Kurdish Auxiliaries': ('zengids_aleppo, zengids_mosul, sinjar, inalids, ahlatshahs', 'the Ayyubids are over the band'), 'al Ashair': ('zengids_aleppo', 'the Ayyubids are over the band'),
 'Ostmen': ('ireland, iceland, norse_greenland', 'Norse of Dublin; the short Norse mates take the Thomond and Desmond share'),
 'Helwyr': ('wales, ireland', 'Factions gave Ireland the twin unit'), 'Welsh Militiamen': ('wales, slave', 'generic; Wales is over the band, so no recruitment line', 'rebels'),
 'Welsh Skirmishers': ('wales, slave', 'generic; Wales is over the band, so no recruitment line', 'rebels')}
if __name__ == '__main__':
    R = list(csv.DictReader(open(SRC, encoding='utf-8-sig'))); dec, own = [], []
    for r in R:
        u = r['unit']; d = {'unit': u, 'group': r['group'], 'factions_owners': r['owners_1180'], 'factions_gate': r['gate'], 'possible_duplicate': r['possible_duplicate']}
        for k, T in (('later batch', LATER), ('held', HOLD), ('duplicate', SKIP)):
            if u in T: dec.append(dict(d, decision=k, reason=T[u])); break
        else:
            b = BAL.get(u); o = b[0] if b else r['owners_1180']; g = b[2] if b and len(b) > 2 else r['gate']
            dec.append(dict(d, decision='build', reason=('owners balanced: ' + b[1]) if b else ('distinct from ' + r['possible_duplicate'] if r['possible_duplicate'] else '')))
            own.append({'unit': u, 'owners': o, 'gate': g, 'reason': b[1] if b else (r['note'] or 'as Factions')})
    for n, rows in (('decisions.csv', dec), ('owners.csv', own)):
        with open(os.path.join(HERE, n), 'w', newline='', encoding='utf-8-sig') as f: w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
    import collections; print(collections.Counter(x['decision'] for x in dec), collections.Counter(x['gate'] for x in own))
