"""Regional rebel types, after BCBuff's descr_rebel_factions, built from units DLVA rebels can already use. Adds types, removes none.
usage: rebels.py OUT_DATA"""
import os, sys
exec(open('regs.py').read().split("if __name__")[0])
O = sys.argv[1]; S = seats(D)
RB = '/descr_rebel_factions.txt'; DR = '/world/maps/base/descr_regions.txt'; TX = '/text/english/rebel_faction_descr.txt'
# type: (text, units, region display names)
T = {
'Syrian_Rebels': ('Independent Syrian Emirs', ['ME Town Militia', 'ME Spear Militia', 'Saracen Militia', 'Arab Cavalry', 'Desert Archers', 'Turkomans'], 'Halab|Hamah|Hims|Biqa|Damascus|Palmyrene|Diyar Mudar|Raqqa'),
'Crusader_Rebels': ('Independent Crusader Lords', ['Peasants', 'Crusader Sergeants', 'Crusader Sergeants', 'Crossbow Militia', 'Mailed Knights', 'Turkopoles'], 'Principality of Antioch|Tortosa|County of Tripoli|Lordship of Sidon|Galilee|Kingdom of Jerusalem|Oultrejordain'),
'Kurdish_Rebels': ('Independent Kurdish Emirates', ['ME Levy Spearmen', 'ME Spear Militia', 'ME Peasant Archers', 'Saracen Militia', 'Arab Cavalry'], 'Diyar Bakr|Mosul|Sinjar|Shahrazur'),
'Iraqi_Rebels': ('Independent Iraqi Emirs', ['ME Town Militia', 'ME Spear Militia', 'Saracen Militia', 'Arab Cavalry', 'ME Peasant Archers', 'Bedouin Cavalry'], 'Upper Tigris|Hit|Iraq|Middle Euphrates|Wasit|Basra'),
'Bedouin_Rebels': ('Independent Bedouin Tribes', ['Bedouin Axemen', 'Bedouin Archers', 'Bedouin Camel Archers', 'Bedouin Horsemen', 'Bedouin Camel Riders'], 'Sinai|Tabuk|Wadi al-Qura|Jawf|Darb Zubayda|Al-Yamama|Al-Hasa'),
'Omani_Rebels': ('Independent Omani Tribes', ['ME Peasants', 'ME Levy Spearmen', 'Bedouin Axemen', 'Desert Archers', 'Bedouin Camel Riders'], 'Batinah|Tawam|Dhofar|Masirah'),
'Yemeni_Rebels': ('Independent Yemeni Tribes', ['Yemeni Highlanders', 'Yemeni Highlanders', 'Yemeni Archers', 'Yemeni Archers', 'Bedouin Axemen', 'Desert Cavalry'], "Najran|Saba|Sanaa|Tihama|Janad|Aden|Hadramawt|Hadramawt Coast|Western Socotra"),
'Azerbaijani_Rebels': ('Independent Azerbaijani Emirs', ['ME Town Militia', 'ME Spear Militia', 'Turkmen Tribesmen', 'Turkish Archers', 'Turkomans'], 'Mughan|Ardabil|Azarbayjan|Maragheh|Shirvan|Bab al-Abwab'),
'Georgian_Rebels': ('Independent Georgian Lords', ['Eri Militia', 'Eri Militia', 'Kartlian Spearmen', 'Kartlian Spearmen', 'Aghlumi'], 'Tskhumi|Imereti|Kakheti|Kartli'),
'Persian_Rebels': ('Independent Persian Lords', ['ME Peasants', 'ME Town Militia', 'ME Spear Militia', 'ME Peasant Archers', 'Ghulams', 'Turkomans'], 'Zanjan|Qazvin|Hamadan|Kermanshah|Rayy|Qom|Kashan|Isfahan|Yazd|Khuzestan|Upper Khuzestan'),
'Daylami_Rebels': ('Independent Lords of Tabaristan', ['ME Levy Spearmen', 'ME Levy Spearmen', 'Highland Javelinmen', 'ME Peasant Archers', 'Ghulams'], 'Amol|Gurgan'),
'Khorasani_Rebels': ('Independent Khorasani Emirs', ['ME Town Militia', 'ME Spear Militia', 'Ghazis', 'ME Peasant Archers', 'Ghulams', 'Turkomans'], 'Merv|Tus|Nishapur|Bayhaq|Herat|Tokharistan'),
'Khwarizmi_Rebels': ('Independent Khwarazmian Emirs', ['ME Town Militia', 'ME Spear Militia', 'Turkmen Tribesmen', 'Turkomans', 'Kwarizmian Cavalry'], 'Urgench|Khwarezm|Dihistan|Mangyshlak'),
'Fars_Rebels': ('Independent Lords of Fars', ['ME Peasants', 'ME Town Militia', 'ME Spear Militia', 'ME Peasant Archers', 'Arab Cavalry'], 'Istakhr|Shiraz|Siraf|Darabjird|Kish'),
'Kermani_Rebels': ('Independent Lords of Kerman', ['ME Town Militia', 'ME Spear Militia', 'Turkmen Tribesmen', 'ME Peasant Archers', 'Turkomans'], 'Kerman|Jiroft|Hormuz'),
'Baluchi_Rebels': ('Independent Baluchi Tribes', ['ME Peasants', 'ME Levy Spearmen', 'Afghan Javelinmen Mercs', 'Afghan Javelinmen Mercs', 'Bedouin Camel Riders'], 'Makran Coast'),
'Tajik_Rebels': ('Independent Chiefs of Ghor', ['ME Levy Spearmen', 'Afghan Javelinmen Mercs', 'Afghan Javelinmen Mercs', 'ME Peasant Archers', 'Ghazis'], 'Ghor'),
'Sistani_Rebels': ('Independent Lords of Sistan', ['ME Levy Spearmen', 'ME Spear Militia', 'Afghan Javelinmen Mercs', 'Ghazis', 'Turkomans'], 'Bust'),
'Qarakhanid_Rebels': ('Independent Qarakhanid Khans', ['ME Town Militia', 'ME Spear Militia', 'Turkmen Tribesmen', 'Turkomans', 'Turkomans', 'Ghulams'], 'Farab|Bukhara|Sogdia|Kashkadarya'),
'Turkish_Rebels': ('Independent Turkish Beyliks', ['Turkmen Tribesmen', 'Ghazis', 'Turkish Javelinmen', 'Turkish Archers', 'Turkomans', 'Akinjis'], 'Caesarea|Koloneia|Dazimon|Sebasteia|Melitene|Saltukid Lands|Mengujek Lands|Philomelion|Ankyra|Ikonion|Laranda|Dorylaion'),
'Cilician_Rebels': ('Independent Cilician Barons', ['Armenian Militia', 'Armenian Militia', 'Armenian Archers', 'Armenian Cavalry', 'SE Spear Militia'], 'Armenian Cilicia'),
'Kypchak_Rebels': ('Independent Kipchak Khans', ['Kipchak Tribal Horse Archers', 'Kipchak Tribal Horse Archers', 'Cuman Horse Archers', 'Turkmen Tribesmen'], 'Lugan|Medveditsa|Khopyor|Sarkel|Lower Don|Yeya Steppe|Lower Volga|Manych Steppe|Naryn Sands|Ilek|Syr Darya Steppe|Kimek Lands|Dniester Liman|Ingul|Lower Dnieper|Vorskla|Crimean Steppe|Dnieper Rapids|Donets|Samara River|Southern Bug|Western Crimea'),
'Circassian_Rebels': ('Independent Circassian Tribes', ['Circassian Foot', 'Circassian Foot', 'Highland Javelinmen', 'Alan Horse Archers', 'Alan Light Cavalry'], 'Kuban Coast|Lower Kuban|Upper Kuban|Terek Delta'),
'Nubian_Rebels': ('Independent Nubian Lands', ['Nubian Levy Spearmen', 'Nubian Levy Spearmen', 'Nile Bow Levy', 'Nile Bow Levy', 'Sudanese Levy Javelinmen', 'Saharan Horsemen'], 'Nobadia|Batn al-Hajar|Makuria|Butana|Gezira|Suakin|Kordofan|Darfur'),
'Ethiopian_Rebels': ('Independent Abyssinian Lands', ['Habesha Spearmen', 'Habesha Spearmen', 'Habesha Archers', 'Highland Javelinmen', 'Abbysini Tribesmen'], 'Dembiya|Tigray|Lasta|Damot|Hadiya|Bale'),
'African_Rebels': ('Independent African Communities', ['Sudanese Tribesmen', 'Sudanese Tribesmen', 'Sudanese Levy Javelinmen', 'Sudanese Javelinmen', 'Nubian Levy Spearmen'], None),
'Ural_Rebels': ('Independent Forest Peoples', ['Woodsmen', 'Woodsmen', 'Baltic Hunters', 'EE Peasant Archers'], 'Upper Pechora|Komi Land|Vyatka|Great Perm|Udmurtia|Sosva Yugra|Konda|Sibir|Middle Irtysh|Tobol|Trans-Ural|Tura'),
}
MOVE = {'Bari': 'Arab_Rebels', 'Madeira': 'Iberian_Rebels', 'Bilyar': 'Steppe_Rebels', 'Volga Bulgaria': 'Steppe_Rebels', 'Samara Steppe': 'Steppe_Rebels', 'Bashkiria': 'Steppe_Rebels', 'Southern Urals': 'Steppe_Rebels',
        'Troad': 'Greek_Rebels', 'Smyrna': 'Greek_Rebels', 'Lydia': 'Greek_Rebels', 'Bithynia': 'Greek_Rebels', 'Nicaea': 'Greek_Rebels', 'Optimatoi': 'Greek_Rebels', 'Pamphylia': 'Greek_Rebels', 'Rough Cilicia': 'Greek_Rebels', 'Paphlagonia': 'Greek_Rebels', 'Seleukeia': 'Greek_Rebels',
        'Semigallia': 'Livonian_Rebels', 'Vironia': 'Livonian_Rebels'}
t = open(D + DR, encoding='latin-1', newline='').read(); R = regs(t); N = names(); L = t.split('\n'); live = {r for r in S if r in R}
byname = {}
for r in live: byname.setdefault(N.get(r, r), []).append(r)
want = {}
for k, (_, _, rs) in T.items():
    if rs:
        for n in rs.split('|'): assert len(byname.get(n, [])) == 1, (k, n, byname.get(n)); assert byname[n][0] not in want, n; want[byname[n][0]] = k
for n, k in MOVE.items(): assert len(byname.get(n, [])) == 1, (n, byname.get(n)); want[byname[n][0]] = k
AF = [r for r in live if r not in want and R[r]['reb'] == 'Native_Rebels' and 1650 < S[r][0] < 2900 and S[r][1] < 500]
for r in AF: want[r] = 'African_Rebels'
for r, k in want.items():
    i = R[r]['line']; assert R[r]['reb'] in L[i]; L[i] = L[i].replace(R[r]['reb'], k)
e = open(D + '/export_descr_unit.txt', encoding='latin-1').read(); sl = set()
for b in re.split(r'(?m)^type\s+', e)[1:]:
    o = re.search(r'(?m)^ownership\s+(.*)', b)
    if o and re.search(r'\bslave\b', o[1]): sl.add(b.split('\n')[0].strip())
rb = open(D + RB, encoding='latin-1', newline='').read(); out = ''
for k, (tx, us, _) in T.items():
    assert not set(us) - sl, (k, set(us) - sl); assert not re.search(r'(?m)^rebel_type\s+%s\s' % k, rb), k
    out += 'rebel_type\t\t\t%s\r\ncategory\t\t\tpeasant_revolt \r\nchance\t\t\t\t3\r\ndescription\t\t\t%s\r\n' % (k, k) + ''.join('unit\t\t\t\t%s\r\n' % u for u in us * 2) + '\r\n'
tx = open(D + TX, encoding='utf-16', newline='').read(); tx = tx.rstrip() + '\r\n' + ''.join('{%s}\t%s\r\n' % (k, v[0]) for k, v in T.items())
for p, s, enc in ((RB, rb.rstrip() + '\r\n\r\n' + out, 'latin-1'), (DR, '\n'.join(L), 'latin-1'), (TX, tx, 'utf-16-le')):
    os.makedirs(os.path.dirname(O + p), exist_ok=True); open(O + p, 'wb').write((b'\xff\xfe' if 'utf' in enc else b'') + s.encode(enc))
from collections import Counter
print(len(want), 'regions;', Counter(want.values())); print(sorted(N.get(r, r) for r in AF))
types = set(re.findall(r'(?m)^rebel_type\s+(\S+)', open(O + RB, encoding='latin-1').read())); keys = set(re.findall(r'\{(\w+)\}', tx))
print('unknown types in regions', {v['reb'] for v in regs(open(O + DR, encoding='latin-1').read()).values()} - types, 'no text', types - keys)
