"""Guild batch 2: cultural guilds on existing trees (no new trees).
usage: python build_cultural_guilds.py OUT
- EDB: merchants, masons and theologians guild levels open to mesoamerican and nativeindian.
- EDG: scoring triggers for the buildings those cultures actually build (markets, palaces, ball courts, temples).
- Text (root + english export_buildings): per-culture names for mesoamerican, nativeindian, african, steppe.
- Art: guild pictures for mesoamerican and nativeindian copied from the vanilla middle_eastern set (new files only).
"""
import sys, os, re, json, shutil, hashlib
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
V = r'C:\Users\ian_c\Documents\DLVA\tests\native-20261113-installed650-01\game\data'
OUT = sys.argv[1]; CR = chr(13) + chr(10)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
EDB_P, EDG_P = '/export_descr_buildings.txt', '/export_descr_guilds.txt'
TXT_P = ['/text/export_buildings.txt', '/text/english/export_buildings.txt']
TREES = {'guild_merchants_guild': 'merchants_guild', 'guild_masons_guild': 'masons_guild', 'guild_theologians_guild': 'theologians_guild'}
ADD = ['mesoamerican', 'nativeindian']

# culture -> guild -> [(name, description) for the three levels]
NAMES = {
 'mesoamerican': {
  'merchants_guild': [("Pochteca Lodge", "Long-distance traders who carry cacao, feathers and obsidian between the altepetl, and bring back word of what they saw. Their caravans travel armed and their elders answer to the ruler."),
                      ("Pochteca Brotherhood", "The merchant brotherhood has its own gods, feasts and courts. Its caravans reach far beyond the borders, and the ruler sends them ahead of his armies."),
                      ("Great Pochteca House", "The greatest merchant house of the land, with its own temple and its own judges. Every long road of trade passes through its hands.")],
  'masons_guild':    [("Stonecutters' Calpulli", "A ward of stonecutters and plasterers who raise platforms, causeways and stairways for the temples and palaces."),
                      ("Master Builders", "Master builders who lay out whole ceremonial centres and know the old measures of the ancestors."),
                      ("Royal Builders", "The builders of the ruler, who raise pyramids, ball courts and palaces in a single reign.")],
  'theologians_guild': [("Calmecac", "A school where the sons of nobles learn the calendar, the sacred books and the duties owed to the gods."),
                        ("Great Calmecac", "A great priestly school whose teachers keep the count of days and read the painted books."),
                        ("High Calmecac of the Priests", "The highest school of the priesthood, where the keepers of the calendar and the codices are trained.")]},
 'nativeindian': {
  'merchants_guild': [("Trade Lodge", "Traders who carry copper, shell, chert and salt along the rivers and between the towns."),
                      ("Great Trade Lodge", "A lodge of traders whose canoes and trails reach the Gulf, the Great Lakes and the plains."),
                      ("Great Exchange of the Mounds", "The greatest trading centre of the river valleys, where copper from the north meets shell from the Gulf.")],
  'masons_guild':    [("Mound Builders", "Families who raise earthen mounds and palisades basket by basket."),
                      ("Master Mound Builders", "Builders who plan great platform mounds, plazas and timber walls around the town."),
                      ("Great Mound Builders", "The builders of the great mounds, whose works can be seen across the whole valley.")],
  'theologians_guild': [("Medicine Lodge", "Healers and keepers of sacred bundles who guard the ceremonies of the people."),
                        ("Great Medicine Lodge", "A great lodge of priests and healers who keep the sacred fire and the old stories."),
                        ("Lodge of the Sun Priests", "The priests of the sun, who keep the sacred fire burning on the great mound and lead the ceremonies of the year.")]},
 'african': {
  'merchants_guild': [("Wangara Traders", "Mande merchants who carry gold north to the salt caravans and bring salt, cloth and copper south."),
                      ("Wangara Merchant House", "A merchant house with agents in every market town of the Sahel and on the caravan roads to the north."),
                      ("Great Wangara House", "The greatest merchant house of the gold trade, trusted by kings and caravan masters alike.")],
  'masons_guild':    [("Builders' Compound", "Builders in stone, mud brick and timber who raise walls, mosques and royal compounds."),
                      ("Master Builders", "Master builders who can cut churches from the living rock or raise great mud-brick mosques."),
                      ("Royal Builders", "The builders of kings, whose works stand for centuries in rock, stone and brick.")],
  'theologians_guild': [("Scholars' Circle", "Teachers and copyists who gather students around them and keep books of law and faith."),
                        ("House of Scholars", "A house of learning that draws students from distant towns and trades in manuscripts."),
                        ("Great House of Learning", "A great centre of learning whose scholars are consulted by kings and judges across the land.")]},
 'steppe': {
  'merchants_guild': [("Caravan Partners", "Merchants who travel with the herds and the caravans, trading horses, furs and slaves for silk and silver."),
                      ("Ortoq Partnership", "A partnership of merchants who trade with the khan's silver and share their profits with him."),
                      ("Ortoq Company of the Khan", "The khan's own merchant company, whose caravans cross the whole steppe under his protection.")],
  'masons_guild':    [("Builders' Camp", "Craftsmen who raise felt halls, timber forts and the walls of the few steppe towns."),
                      ("Master Builders", "Master builders brought from the cities to raise palaces and walls for the khan."),
                      ("Khan's Builders", "The builders of the khan, who can raise a walled capital on the open steppe.")],
  'theologians_guild': [("Circle of Holy Men", "Shamans, mullahs and monks who travel with the camps and speak to the spirits and to God."),
                        ("Brotherhood of Holy Men", "A brotherhood of holy men whose blessing the clans seek before war and migration."),
                        ("Council of Holy Men", "The council of the great holy men, whose word can bind the clans to a khan.")]},
}
LEVELS = lambda g: [g, 'm_' + g, 'gm_' + g]

TRIGGERS = [  # (name, building level, [(guild, scope, points)])
 ('marketplace', [('merchants_guild', 's', 30), ('merchants_guild', 'o', 3)]),
 ('plaza', [('merchants_guild', 's', 50), ('merchants_guild', 'o', 4)]),
 ('great_plaza', [('merchants_guild', 's', 70), ('merchants_guild', 'o', 6)]),
 ('palace', [('masons_guild', 's', 30), ('masons_guild', 'o', 3)]),
 ('palace_complex', [('masons_guild', 's', 50), ('masons_guild', 'o', 4)]),
 ('acropolis', [('masons_guild', 's', 70), ('masons_guild', 'o', 6)]),
 ('ball_court', [('masons_guild', 's', 30)]),
 ('great_ball_court', [('masons_guild', 's', 50), ('masons_guild', 'o', 4)]),
 ('pyramid', [('theologians_guild', 's', 30), ('masons_guild', 's', 20)]),
 ('great_pyramid', [('theologians_guild', 's', 50), ('masons_guild', 's', 30), ('theologians_guild', 'o', 4)]),
 ('high_temple', [('theologians_guild', 's', 70), ('masons_guild', 's', 40), ('theologians_guild', 'o', 6)]),
 ('pyramid_sp', [('theologians_guild', 's', 30), ('masons_guild', 's', 20)]),
 ('great_pyramid_sp', [('theologians_guild', 's', 50), ('masons_guild', 's', 30), ('theologians_guild', 'o', 4)]),
 ('high_temple_sp', [('theologians_guild', 's', 70), ('masons_guild', 's', 40), ('theologians_guild', 'o', 6)]),
]
report = {}; base = {}; new_files = []

# ---- EDB
edb = open(D + EDB_P, encoding='utf-8', errors='surrogateescape', newline='').read()
blocks = re.split(r'(?m)^(?=building\s)', edb); n = 0
for i, b in enumerate(blocks):
    m = re.match(r'building\s+(\S+)', b)
    if not m or m.group(1) not in TREES: continue
    def add(mm):
        global n
        who = [x.strip() for x in mm.group(2).split(',') if x.strip()]
        if any(c in who for c in ADD): sys.exit('already open: ' + m.group(1))
        n += 1
        return mm.group(1) + ' '.join(x + ',' for x in who + ADD) + ' ' + mm.group(3)
    blocks[i] = re.sub(r'(?m)^(\s{8}\w+\s+city\s+requires\s+factions\s*\{\s*)([^}]*)(\})', add, b)
if n != 9: sys.exit('expected 9 levels opened, got %d' % n)
report['edb_levels_opened'] = n
os.makedirs(OUT + '/data/text/english', exist_ok=True)
open(OUT + '/data' + EDB_P, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(''.join(blocks)); base[EDB_P] = sha(D + EDB_P)

# ---- EDG
edg = open(D + EDG_P, encoding='utf-8', errors='surrogateescape', newline='').read()
have = set(re.findall(r'SettlementBuildingFinished\s*=\s*(\w+)', edg))
if have & {t for t, _ in TRIGGERS}: sys.exit('triggers already present: %s' % sorted(have & {t for t, _ in TRIGGERS}))
out = []
for k, (lv, pts) in enumerate(TRIGGERS):
    body = ['Trigger %04d_DLVA_Build_%s' % (900 + k, lv.title().replace('_', '_')), '    WhenToTest BuildingCompleted', '',
            '    Condition SettlementBuildingFinished = ' + lv, '']
    body += ['    Guild %s %s  %d' % p for p in pts]
    out.append(CR.join(body) + CR + CR + ';------------------------------------------' + CR + CR + CR)
edg = edg.rstrip(CR) + CR + CR + ''.join(out)
open(OUT + '/data' + EDG_P, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(edg); base[EDG_P] = sha(D + EDG_P)
report['edg_triggers'] = len(TRIGGERS)

# ---- text
for p in TXT_P:
    raw = open(D + p, 'rb').read(); assert raw[:2] == b'\xff\xfe', p
    t = raw[2:].decode('utf-16-le'); add = []
    for c, gs in NAMES.items():
        for g, lv3 in gs.items():
            for lv, (name, desc) in zip(LEVELS(g), lv3):
                key = '%s_%s' % (lv, c)
                if '{' + key + '}' in t: sys.exit('text key exists: ' + key)
                add += ['{%s}%s' % (key, name), '{%s_desc}%s' % (key, desc), '{%s_desc_short}%s' % (key, desc.split('. ')[0].rstrip('.') + '.')]
    t = t.rstrip(CR) + CR + CR.join(add) + CR
    open(OUT + '/data' + p, 'wb').write(b'\xff\xfe' + t.encode('utf-16-le')); base[p] = sha(D + p)
    report['text_lines'] = len(add)

# ---- art
for c in ADD:
    for g in TREES.values():
        for lv in LEVELS(g):
            for sub, suf in [('buildings', ''), ('buildings', '_constructed'), ('buildings/construction', '')]:
                rel = '/ui/%s/%s/#%s_%s%s.tga' % (c, sub, c, lv, suf)
                if os.path.exists(D + rel): continue
                src = None
                for root in (D, V):
                    q = os.path.join(root, 'ui', 'middle_eastern', *sub.split('/'), '#middle_eastern_%s%s.tga' % (lv, suf))
                    if os.path.exists(q): src = q; break
                if src is None: continue
                os.makedirs(os.path.dirname(OUT + '/data' + rel), exist_ok=True); shutil.copy2(src, OUT + '/data' + rel); new_files.append(rel)
report['art_files'] = len(new_files)
json.dump({'base': base, 'new_files': new_files, 'report': report}, open(OUT + '/BASE.json', 'w'), indent=1)
print(report)
