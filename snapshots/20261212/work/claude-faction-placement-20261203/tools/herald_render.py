"""Render accurate arms for factions that shared (recoloured) logo art, in Battle Balance style.
usage: herald_render.py CHARGES_DIR BASE_LOGO_DIR(bb_restyle out) OUT_DIR
Copies every BASE logo to OUT, then overwrites the factions in BLAZON with new art
(shield with rim and gloss + a banner of the same arms), and writes OUT/plan.json (from base, 'herald' for new),
OUT/herald-preview.png (old > new) and OUT/BLAZONS.md."""
import sys, os, json, math, shutil
from PIL import Image, ImageDraw, ImageFilter, ImageChops
CH = sys.argv[1] if __name__ == '__main__' else 'herald/charges'
T = {'or': (214, 172, 46), 'ar': (236, 234, 226), 'gu': (190, 28, 34), 'az': (28, 72, 168), 've': (26, 128, 58),
     'sa': (28, 28, 30), 'pu': (112, 40, 128), 'te': (204, 112, 30), 'sk': (64, 168, 200)}
NAME = {'or': 'Or', 'ar': 'Argent', 'gu': 'Gules', 'az': 'Azure', 've': 'Vert', 'sa': 'Sable', 'pu': 'Purpure', 'te': 'Tenné', 'sk': 'Bleu celeste'}
# id: (division, [tinctures], charge or None, charge tincture, note)
B = {
 'abbasids': ('plain', ['sa'], 'calligraphy', 'or', 'Abbasid black banner'),
 'ahmadilis': ('fess2', ['az', 'or'], 'crescent', 'ar', ''),
 'derbent': ('plain', ['ve'], 'tower', 'ar', 'the Caspian Gates fortress'),
 'hormuz': ('plain', ['az'], 'ship', 'or', 'sea-trade port'),
 'khuzestan': ('plain', ['gu'], 'bow', 'or', 'Turkmen bow tamga'),
 'kilwa': ('fess2', ['az', 've'], 'ship', 'ar', 'dhow of the Swahili coast'),
 'kish': ('plain', ['az'], 'roundels', 'ar', 'pearls of Kish'),
 'salghurids': ('plain', ['az'], 'lion_passant', 'or', 'Persian lion'),
 'shewa': ('plain', ['ve'], 'crescent_star', 'or', ''),
 'shirvan': ('plain', ['az'], 'lion', 'or', 'Shirvanshah palace lions'),
 'yazd': ('plain', ['or'], 'tower', 'sa', ''),
 'ahlatshahs': ('plain', ['ve'], 'lion2', 'ar', 'Ahlat lion reliefs'),
 'inalids': ('plain', ['ar'], 'tower', 'sa', 'walls of Amida'),
 'kerman_seljuks': ('plain', ['sk'], 'bow', 'sa', 'Seljuk (Kinik) bow and arrow'),
 'mengujekids': ('plain', ['ar'], 'eagle2', 'gu', 'double-headed eagle of Divrigi'),
 'saltuqids': ('plain', ['az'], 'crescent_star', 'or', ''),
 'sinjar': ('fess2', ['gu', 'or'], 'crescent', 'ar', ''),
 'bavandids': ('plain', ['ve'], 'mountain', 'ar', 'Tabaristan mountains'),
 'berbers': ('plain', ['ar'], 'crescent_star', 'sa', ''),
 'djenne': ('plain', ['or'], 'tower', 'gu', 'mud-brick towers of Djenne'),
 'fezzan': ('plain', ['gu'], 'eagle', 'or', "Qaraqush's Ayyubid eagle"),
 'ghana': ('plain', ['ve'], 'roundels', 'or', 'the land of gold'),
 'ghurids': ('plain', ['az'], 'tower', 'or', 'Minaret of Jam'),
 'hadramawt': ('plain', ['ar'], 'palm', 've', ''),
 'hamdanids': ('plain', ['sa'], 'star', 'or', ''),
 'kanem': ('plain', ['ve'], 'horse', 'ar', 'Kanem cavalry'),
 'manden': ('plain', ['ve'], 'lion', 'or', 'the Keita lion'),
 'nabhani': ('plain', ['gu'], 'swords', 'ar', 'Omani red with crossed swords'),
 'uyunids': ('pale2', ['ar', 'gu'], 'crescent', 'or', ''),
 'uyunids_qatif': ('fess2', ['gu', 'ar'], 'ship', 'sa', ''),
 'ancestral_pawnee_communities': ('plain', ['az'], 'star', 'ar', 'Morning Star'),
 'ancestral_pueblo_communities': ('plain', ['or'], 'spiral', 'sa', 'petroglyph spiral'),
 'ancestral_wichita_communities': ('plain', ['ve'], 'feather', 'ar', ''),
 'antioch': ('plain', ['gu'], 'cross_pattee', 'or', ''),
 'apachean': ('plain', ['ar'], 'mountain', 'sa', 'mountain spirits'),
 'caddo_communities': ('plain', ['ar'], 'spiral', 'gu', ''),
 'cahokia': ('plain', ['gu'], 'bird', 'or', 'falcon birdman'),
 'northern_plains_communities': ('plain', ['or'], 'bull', 'sa', 'bison'),
 'santarem': ('plain', ['te'], 'bird', 'sa', 'Tapajo vulture'),
 'tarascans': ('plain', ['az'], 'sun', 'or', 'Curicaueri, the sun-fire god'),
 'upper_mississippi_communities': ('plain', ['ar'], 'bird', 'gu', 'thunderbird'),
 'utes': ('plain', ['az'], 'mountain', 'ar', ''),
 'ancona': ('plain', ['az'], 'knight', 'ar', 'the Ancona knight'),
 'florence': ('plain', ['gu'], 'fleur', 'ar', 'white lily on red (before 1251)'),
 'genoa': ('plain', ['ar'], 'cross', 'gu', 'cross of St George'),
 'pisa': ('plain', ['gu'], 'cross_pomme', 'ar', 'Pisan cross'),
 'siena': ('fess2', ['ar', 'sa'], None, '', 'the balzana'),
 'austria': ('fess', ['gu', 'ar'], None, '', 'Babenberg red-white-red'),
 'brandenburg': ('plain', ['ar'], 'eagle', 'gu', 'red eagle of Brandenburg'),
 'carinthia': ('plain', ['or'], 'three_lions', 'sa', 'Spanheim lions'),
 'hainaut': ('chevronny', ['or', 'sa'], None, '', 'chevrony of Hainaut'),
 'benin': ('plain', ['gu'], 'lion_passant', 'ar', 'the Benin leopard'),
 'daju': ('plain', ['or'], 'mountain', 'gu', 'Jebel Marra'),
 'damot': ('plain', ['gu'], 'sun', 'or', ''),
 'duklja': ('plain', ['az'], 'eagle', 'or', ''),
 'gao': ('plain', ['az'], 'fish', 'ar', 'Sorko fishermen of the Niger'),
 'kano': ('plain', ['ar'], 'star8', 've', 'the Dagin Arewa knot'),
 'makuria': ('plain', ['ar'], 'cross_pattee', 'gu', 'Nubian cross'),
 'serbia': ('plain', ['gu'], 'eagle2', 'ar', 'Nemanjic white double-headed eagle'),
 'zagwe': ('plain', ['or'], 'cross_potent', 'gu', 'Lalibela cross'),
 'bosnia': ('bend', ['az', 'ar'], 'fleurs3', 'or', 'Kotromanic lilies'),
 'brazil': ('plain', ['ve'], 'lozenge', 'or', ''),
 'brazil_colony': ('plain', ['ar'], 'sphere', 'or', 'armillary sphere'),
 'savoy': ('plain', ['gu'], 'cross', 'ar', 'cross of Savoy'),
 'soso': ('plain', ['sa'], 'mountain', 'or', ''),
 'usa': ('paly_chief', ['gu', 'ar', 'az'], 'stars3', 'ar', 'Great Seal shield'),
 'brittany': ('ermine', ['ar'], None, '', 'ermine'),
 'champagne': ('bend', ['az', 'ar'], None, '', 'bend of Champagne'),
 'haiti': ('fess2', ['az', 'gu'], 'palm', 'or', ''),
 'toulouse': ('plain', ['gu'], 'cross_occitan', 'or', 'cross of Toulouse'),
 'cajamarca': ('plain', ['pu'], 'mountain', 'or', ''),
 'chimor': ('plain', ['az'], 'crescent', 'or', 'Si, the Chimu moon'),
 'cihuatan': ('plain', ['ve'], 'bird', 'or', 'quetzal'),
 'cundiboyacense_communities': ('plain', ['or'], 'sun', 'gu', 'Sue, the Muisca sun'),
 'marajoara_chiefdoms': ('plain', ['or'], 'spiral', 'gu', 'Marajoara pottery'),
 'mayapan': ('plain', ['ve'], 'serpent', 'or', 'Kukulkan'),
 'miskito': ('plain', ['az'], 'ship', 'ar', ''),
 'sierra_nevada_communities': ('plain', ['or'], 'bird', 'gu', 'Tairona gold'),
 'sinu_san_jorge_chiefdoms': ('plain', ['ve'], 'fish', 'or', 'Zenu fish goldwork'),
 'taino_chiefdoms': ('plain', ['az'], 'turtle', 'or', ''),
 'timucua_communities': ('plain', ['or'], 'feather', 'gu', ''),
 'wanka': ('plain', ['gu'], 'mountain', 'ar', ''),
 'central_america': ('fess', ['az', 'ar'], None, '', ''),
 'gran_colombia': ('tierced_fess', ['or', 'az', 'gu'], None, '', ''),
 'leon': ('plain', ['ar'], 'lion', 'pu', 'purple lion of Leon'),
 'mexico': ('tierced_pale', ['ve', 'ar', 'gu'], 'eagle', 'sa', ''),
 'navarre': ('plain', ['gu'], 'escarbuncle', 'or', 'escarbuncle of Navarre'),
 'new_granada': ('fess2', ['gu', 'or'], None, '', ''),
 'new_spain': ('plain', ['ar'], 'saltire_ragged', 'gu', 'Cross of Burgundy'),
 'peru': ('pale', ['gu', 'ar'], None, '', ''),
 'west_indies_colony': ('plain', ['ve'], 'ship', 'ar', ''),
 'cenel_neogain': ('plain', ['ar'], 'hand', 'gu', "the Red Hand of the O'Neills"),
 'thomond': ('plain', ['gu'], 'three_lions', 'ar', "O'Brien lions"),
 'chernihiv': ('plain', ['ar'], 'eagle', 'sa', ''),
 'etowah': ('plain', ['ar'], 'cross_circle', 'sa', 'Mississippian cross-in-circle'),
 'moundville': ('plain', ['or'], 'hand_eye', 'sa', 'hand-and-eye'),
 'iceland': ('plain', ['az'], 'bird', 'ar', 'Icelandic falcon'),
 'norse_greenland': ('plain', ['az'], 'bear', 'ar', 'polar bear'),
 'sweden': ('plain', ['az'], 'three_crowns', 'or', 'three crowns'),
 'north_america_colony': ('plain', ['ar'], 'tree', 've', 'pine tree'),
 'estonians': ('plain', ['sa'], 'ship', 'ar', 'Oeselian raiders'),
 'halych': ('plain', ['az'], 'bird', 'sa', 'Galician jackdaw'),
 'mordvins': ('plain', ['gu'], 'tree', 'ar', ''),
 'pereyaslavl': ('plain', ['az'], 'tower', 'ar', ''),
 'perm': ('plain', ['gu'], 'bear', 'ar', 'bear of Perm'),
 'prussians': ('plain', ['sa'], 'horse', 'ar', ''),
 'semigallians': ('plain', ['ve'], 'star', 'ar', ''),
 'turov_pinsk': ('plain', ['az'], 'bow', 'ar', ''),
 'volhynia': ('plain', ['gu'], 'cross_pattee', 'ar', 'cross of Volhynia'),
 'tripoli': ('plain', ['gu'], 'cross_occitan', 'ar', 'Toulouse line of Tripoli'),
 'karaman': ('plain', ['az'], 'star6', 'or', ''),
 'persians': ('plain', ['or'], 'lion_passant', 'gu', ''),
 'zengids_aleppo': ('plain', ['ve'], 'lion_passant', 'or', ''),
 'zengids_mosul': ('plain', ['or'], 'eagle2', 'sa', 'Mosul double-headed eagle'),
 'polotsk': ('plain', ['gu'], 'knight', 'or', 'the Pahonia rider'),
 'smolensk': ('plain', ['or'], 'bird', 'sa', 'gamayun bird'),
 'vladimir': ('plain', ['gu'], 'lion', 'or', 'lion of Vladimir'),
 'nishapur': ('plain', ['sk'], 'crescent', 'ar', 'Nishapur turquoise'),
 'qara_khitai': ('plain', ['az'], 'dragon', 'or', 'Khitan dragon'),
 'sultan_shah': ('plain', ['ve'], 'horse', 'or', ''),
 'volga_bulgaria': ('plain', ['ve'], 'crescent', 'ar', ''),
 'montferrat': ('chief', ['ar', 'gu'], None, '', 'Argent, a chief gules'),
 'moscow': ('plain', ['ar'], 'knight', 'gu', 'St George'),
 'pomerania': ('plain', ['ar'], 'winged_lion', 'gu', 'griffin of Pomerania'),
 'alania': ('plain', ['ar'], 'tamga', 'gu', 'Alan tamga'),
 'ilkhanate': ('plain', ['gu'], 'tamga', 'or', ''),
 'abenaki_communities': ('plain', ['te'], 'sun', 'ar', 'people of the dawn'),
 'ancestral_anishinaabe_communities': ('plain', ['ve'], 'turtle', 'or', 'Turtle Island'),
 'ancestral_innu_communities': ('plain', ['sk'], 'bear', 'sa', ''),
 'cholula': ('plain', ['or'], 'pyramid', 'gu', 'Great Pyramid of Cholula'),
 'cree_communities': ('plain', ['ar'], 'feather', 've', ''),
 'culhuacan': ('plain', ['az'], 'mountain', 'or', 'the curved hill'),
 'iroquoian_communities': ('plain', ['ve'], 'tree', 'ar', 'Tree of Peace'),
 'mexica': ('plain', ['ve'], 'eagle', 'or', 'eagle of Tenochtitlan'),
 'mikmaq_communities': ('plain', ['ar'], 'star8', 'gu', "Mi'kmaq eight-point star"),
 'mixtec': ('plain', ['or'], 'serpent', 've', 'feathered serpent'),
 'ottawa_valley_communities': ('plain', ['te'], 'fish', 'ar', ''),
 'tututepec': ('plain', ['or'], 'lion_passant', 'sa', 'jaguar'),
 'zapotecs': ('plain', ['ve'], 'pyramid', 'ar', 'Monte Alban'),
 # --- the 48 that kept BB painted art or round-logo conversions, redrawn in the same style ---
 'england': ('plain', ['gu'], 'three_lions_passant', 'or', 'Plantagenet lions'),
 'france': ('plain', ['az'], 'fleurs3', 'or', 'Capetian lilies'),
 'holy_roman_empire': ('plain', ['or'], 'eagle', 'sa', 'imperial eagle'),
 'castile': ('plain', ['gu'], 'castle', 'or', 'castle of Castile'),
 'venice': ('plain', ['az'], 'winged_lion', 'or', 'lion of St Mark'),
 'sicily': ('plain', ['or'], 'triskele', 'gu', 'Trinacria'),
 'lombard_league': ('chief', ['ar', 'az'], 'cross', 'gu', 'carroccio cross of the League'),
 'scotland': ('plain', ['or'], 'lion', 'gu', 'lion of William the Lion'),
 'byzantine_empire': ('plain', ['gu'], 'eagle2', 'or', 'Komnenian double-headed eagle'),
 'novgorod': ('plain', ['ar'], 'bear', 'sa', 'bears of the veche'),
 'almohads': ('checky', ['ar', 'sa'], None, '', 'Almohad chequered banner'),
 'rum': ('plain', ['az'], 'eagle2', 'or', 'Seljuk double-headed eagle'),
 'ayyubids': ('plain', ['or'], 'eagle', 'gu', 'eagle of Saladin'),
 'denmark': ('plain', ['or'], 'three_lions', 'az', 'lions of the Valdemars'),
 'portugal': ('plain', ['ar'], 'roundels', 'az', 'quinas'),
 'poland': ('plain', ['gu'], 'eagle', 'ar', 'white eagle of the Piasts'),
 'hungary': ('plain', ['gu'], 'cross_patriarchal', 'ar', 'double cross of Bela III'),
 'papal_states': ('plain', ['gu'], 'keys', 'or', 'keys of St Peter'),
 'mongols': ('plain', ['sk'], 'tamga', 'ar', 'Tengri blue, Borjigin tamga'),
 'georgia': ('plain', ['ar'], 'cross_potent', 'gu', 'cross of St George of Georgia'),
 'slave': ('plain', ['sa'], 'swords', 'ar', 'rebels'),
 'flanders': ('plain', ['or'], 'lion', 'sa', 'lion of Flanders'),
 'kyiv': ('plain', ['az'], 'tamga', 'or', 'Rurikid trident'),
 'ireland': ('plain', ['az'], 'harp', 'or', 'harp'),
 'lithuania': ('plain', ['gu'], 'knight', 'ar', 'Vytis'),
 'teutonic_order': ('plain', ['ar'], 'cross', 'sa', 'Teutonic cross'),
 'jerusalem': ('plain', ['ar'], 'cross_potent', 'or', 'Jerusalem cross'),
 'cilicia': ('fess2', ['gu', 'az'], 'lion', 'or', 'Rubenid lion'),
 'hejaz': ('plain', ['gu'], 'crescent', 'ar', 'red banner of the Sharifs'),
 'norway': ('plain', ['gu'], 'lion_passant', 'or', "Sverre's lion"),
 'aragon': ('paly', ['or', 'gu'], None, '', 'pales of Aragon'),
 'barons_alliance': ('fess', ['or', 'gu'], None, '', 'FitzWalter fess'),
 'bohemia': ('plain', ['gu'], 'lion2', 'ar', 'double-tailed lion'),
 'bulgaria': ('plain', ['gu'], 'lion', 'ar', 'Asen lion'),
 'burgundy': ('bendy', ['or', 'az'], None, '', 'bendy of Burgundy'),
 'chichimeca': ('plain', ['te'], 'bow', 'sa', 'hunters of the north'),
 'cumans': ('plain', ['az'], 'horse', 'or', 'Cuman horsemen'),
 'desmond': ('saltire', ['ar', 'gu'], None, '', 'FitzGerald saltire'),
 'ife': ('plain', ['or'], 'crown', 'gu', 'beaded crown of the Ooni'),
 'kalmar_union': ('plain', ['or'], 'cross', 'gu', 'Union banner'),
 'khwarezm': ('plain', ['sa'], 'horse', 'or', 'Khwarazmian cavalry'),
 'mayans': ('plain', ['ve'], 'pyramid', 'or', 'Maya temple'),
 'spain': ('quarterly', ['gu', 'ar'], None, '', 'Castile and Leon quartered'),
 'timurids': ('plain', ['sa'], 'roundels', 'or', 'three rings of Timur'),
 'tlaxcalans': ('plain', ['ar'], 'bird', 'or', 'golden eagle of Tlaxcala'),
 'wales': ('plain', ['ve'], 'dragon', 'gu', 'red dragon'),
 'ryazan': ('plain', ['or'], 'knight', 'gu', 'Ryazan prince'),
 'russia': ('plain', ['ar'], 'eagle2', 'sa', 'Russian double-headed eagle'),
}
SW, SH = 168, 228  # 4x shield

def shield_mask(w=SW, h=SH):
    m = Image.new('L', (w, h), 0); d = ImageDraw.Draw(m)
    pts = []
    for i in range(41):  # top edge slight arch
        x = i / 40 * w; pts.append((x, 10 - 8 * math.sin(math.pi * i / 40)))
    for i in range(41):  # right side then curve to tip
        t = i / 40; pts.append((w - 2 - (w / 2 - 2) * (t ** 2.2), 10 + (h - 12) * (0.45 + 0.55 * t) if t > 0 else 10))
    for i in range(40, -1, -1):
        t = i / 40; pts.append((2 + (w / 2 - 2) * (t ** 2.2), 10 + (h - 12) * (0.45 + 0.55 * t) if t > 0 else 10))
    d.polygon(pts, fill=255); return m

def field(div, cs, w, h):
    im = Image.new('RGB', (w, h), T[cs[0]]); d = ImageDraw.Draw(im); c = [T[x] for x in cs]
    if div == 'fess2': d.rectangle((0, h // 2, w, h), fill=c[1])
    elif div == 'pale2': d.rectangle((w // 2, 0, w, h), fill=c[1])
    elif div == 'fess': d.rectangle((0, h * 0.36, w, h * 0.64), fill=c[1])
    elif div == 'pale': d.rectangle((w * 0.33, 0, w * 0.67, h), fill=c[1])
    elif div == 'chief': d.rectangle((0, 0, w, h * 0.32), fill=c[1])
    elif div == 'bend': d.polygon([(0, 0), (w * 0.28, 0), (w, h * 0.8), (w, h), (w * 0.72, h), (0, h * 0.2)], fill=c[1])
    elif div == 'tierced_fess': d.rectangle((0, h / 3, w, 2 * h / 3), fill=c[1]); d.rectangle((0, 2 * h / 3, w, h), fill=c[2])
    elif div == 'tierced_pale': d.rectangle((w / 3, 0, 2 * w / 3, h), fill=c[1]); d.rectangle((2 * w / 3, 0, w, h), fill=c[2])
    elif div == 'chevronny':
        for k in range(-2, 9):
            y = k * h / 5
            if k % 2: d.polygon([(0, y + h * 0.35), (w / 2, y), (w, y + h * 0.35), (w, y + h * 0.35 + h / 10), (w / 2, y + h / 10), (0, y + h * 0.35 + h / 10)], fill=c[1])
    elif div == 'paly_chief':
        for k in range(13):
            if k % 2: d.rectangle((k * w / 13, 0, (k + 1) * w / 13, h), fill=c[1])
        d.rectangle((0, 0, w, h * 0.34), fill=c[2])
    elif div == 'ermine':
        for y in range(18, h, 48):
            for x in range(14 + (24 if (y // 48) % 2 else 0), w, 48):
                d.polygon([(x, y), (x - 8, y + 22), (x + 8, y + 22)], fill=T['sa']); d.ellipse((x - 4, y - 8, x + 4, y), fill=T['sa'])
                d.ellipse((x - 12, y - 4, x - 4, y + 4), fill=T['sa']); d.ellipse((x + 4, y - 4, x + 12, y + 4), fill=T['sa'])
    elif div == 'checky':
        n = 6
        for i in range(n):
            for j in range(n * h // w + 1):
                if (i + j) % 2: d.rectangle((i * w / n, j * w / n, (i + 1) * w / n, (j + 1) * w / n), fill=c[1])
    elif div == 'paly':
        for k in range(9):
            if k % 2: d.rectangle((k * w / 9, 0, (k + 1) * w / 9, h), fill=c[1])
    elif div == 'bendy':
        for k in range(-6, 8):
            if k % 2: d.polygon([(k * w / 3, 0), ((k + 1) * w / 3, 0), ((k + 1) * w / 3 + h, h), (k * w / 3 + h, h)], fill=c[1])
    elif div == 'quarterly':
        d.rectangle((w / 2, 0, w, h / 2), fill=c[1]); d.rectangle((0, h / 2, w / 2, h), fill=c[1])
    elif div == 'saltire':
        t = w * 0.2; d.line((0, 0, w, h), fill=c[1], width=int(t)); d.line((w, 0, 0, h), fill=c[1], width=int(t))
    return im

def charge_layer(name, tinct, w, h, box):
    """box = (cx, cy, size) in layer px; returns RGBA charge with dark outline."""
    m = Image.open('%s/%s.png' % (CH, name)).convert('L')
    bb = m.getbbox(); m = m.crop(bb); cx, cy, sz = box
    k = sz / max(m.size); m = m.resize((max(1, int(m.width * k)), max(1, int(m.height * k))), Image.LANCZOS)
    full = Image.new('L', (w, h), 0); full.paste(m, (int(cx - m.width / 2), int(cy - m.height / 2)))
    col = T[tinct]; lum = sum(col) / 3
    edge = (52, 34, 20) if lum > 90 else (150, 128, 96)  # Religious War ink accent
    out = Image.new('RGBA', (w, h), edge + (0,)); out.putalpha(full.filter(ImageFilter.MaxFilter(5)))
    top = Image.new('RGBA', (w, h), col + (0,)); top.putalpha(full)
    out.alpha_composite(top); return out

def arms(bz, w, h, kind):
    div, cs, ch, ct, _ = bz
    im = field(div, cs, w, h).convert('RGBA')
    if ch:
        if div == 'paly_chief': box = (w / 2, h * 0.17, h * 0.26)
        elif div == 'bend': box = (w * 0.27, h * 0.62, w * 0.42)
        elif kind == 'shield': box = (w / 2, h * 0.44, w * 0.66)
        else: box = (w / 2, h * 0.45, w * 0.78)
        cl = charge_layer(ch, ct, w, h, box); o = max(1, int(w * 0.018))
        sh = Image.new('RGBA', (w, h), (0, 0, 0, 0)); sh.putalpha(cl.getchannel('A').point(lambda v: int(v * 0.45)).filter(ImageFilter.GaussianBlur(o)))
        im.alpha_composite(sh, (o, o)); im.alpha_composite(cl)
        # painted modelling on the charge: light from top-left
        a = cl.getchannel('A'); inner = a.filter(ImageFilter.MinFilter(3))
        hi = ImageChops.subtract(inner, ImageChops.offset(inner, o, o)).point(lambda v: int(v * 0.5))
        lo = ImageChops.subtract(inner, ImageChops.offset(inner, -o, -o)).point(lambda v: int(v * 0.4))
        for col, m in (((255, 250, 230), hi), ((20, 14, 10), lo)):
            L = Image.new('RGBA', (w, h), col + (0,)); L.putalpha(m.filter(ImageFilter.GaussianBlur(o / 2))); im.alpha_composite(L)
    return im

def shade(im, mask):
    w, h = im.size
    g = Image.new('L', (w, h)); gp = g.load()
    for y in range(h):
        for x in range(w):
            gp[x, y] = int(255 * max(0.62, min(1.18, 1.14 - 0.42 * (0.55 * x / w + 0.45 * y / h))) / 1.18)
    lit = ImageChops.multiply(im.convert('RGB'), Image.merge('RGB', (g, g, g)))
    lit = Image.blend(lit, ImageChops.screen(lit, Image.new('RGB', (w, h), (40, 40, 40))), 0.5)
    import random; rnd = random.Random(7)
    nz = Image.effect_noise((w, h), 40).filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: 128 + (v - 128) // 3)
    lit = ImageChops.overlay(lit, Image.merge('RGB', (nz, nz, nz)))
    out = lit.convert('RGBA'); out.putalpha(mask)
    edge = mask.filter(ImageFilter.GaussianBlur(7))
    bh = ImageChops.subtract(mask, ImageChops.offset(edge, 5, 5)).point(lambda v: int(v * 0.35))
    bl = ImageChops.subtract(mask, ImageChops.offset(edge, -5, -5)).point(lambda v: int(v * 0.45))
    for col, m in (((255, 245, 220), bh), ((10, 6, 4), bl)):
        L = Image.new('RGBA', (w, h), col + (0,)); L.putalpha(ImageChops.multiply(m, mask)); out.alpha_composite(L)
    # Religious War rim: double embossed bronze (outer ~w/22, inner half width, inset 3x), varnish on the field
    import numpy as np
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fe-palette-20261205'))
    import faiths as FA
    var = Image.new('RGBA', (w, h), (120, 92, 52, 0)); var.putalpha(mask.point(lambda v: int(v * 0.10))); out.alpha_composite(var)
    rw = max(2, w // 22)
    outer = ImageChops.subtract(mask, mask.filter(ImageFilter.MinFilter(2 * rw + 1)))
    i1 = mask.filter(ImageFilter.MinFilter(6 * rw + 1)); i2 = i1.filter(ImageFilter.MinFilter(2 * max(1, rw // 2) + 1))
    rimm = ImageChops.lighter(outer, ImageChops.subtract(i1, i2))
    br = FA.emboss(np.asarray(rimm, np.float32) / 255.0, depth=6.0, blur=1.5)
    out.alpha_composite(Image.fromarray(br.astype(np.uint8), 'RGBA'))
    inner = mask.filter(ImageFilter.MinFilter(2 * rw + 1))
    gl = Image.new('L', (w, h), 0); ImageDraw.Draw(gl).ellipse((w * 0.08, h * 0.02, w * 0.62, h * 0.36), fill=70)
    gl = ImageChops.multiply(gl.filter(ImageFilter.GaussianBlur(10)), inner)
    gw = Image.new('RGBA', (w, h), (255, 255, 255, 0)); gw.putalpha(gl); out.alpha_composite(gw)
    return out

def banner(bz, w=27, h=46):
    W4, H4 = w * 4, (h - 6) * 4
    a = arms(bz, W4, H4, 'banner').resize((w, h - 6), Image.LANCZOS)
    cloth = Image.new('RGBA', (w, h), (0, 0, 0, 0)); cloth.paste(a, (0, 3)); px = cloth.load()
    for x in range(w):
        k = 0.84 + 0.16 * math.cos((x / w) * math.pi * 3) - 0.22 * (abs(x - w / 2) / (w / 2)) ** 3
        for y in range(h):
            r, g, b, al = px[x, y]
            if al: px[x, y] = (min(255, int(r * k)), min(255, int(g * k)), min(255, int(b * k)), al)
    m = Image.new('L', (w * 4, h * 4), 0); d = ImageDraw.Draw(m); hem = h * 4 - 1; top = 12; body = (h - 7) * 4
    d.polygon([(0, top), (w * 4, top), (w * 4, body), (w * 10 // 3, hem - 8), (w * 8 // 3, body), (w * 2, hem), (w * 4 // 3, body), (w * 2 // 3, hem - 8), (0, body)], fill=255)
    cloth.putalpha(ImageChops.multiply(cloth.getchannel('A'), m.resize((w, h), Image.LANCZOS)))
    d = ImageDraw.Draw(cloth); d.rectangle((0, 1, w - 1, 3), fill=(96, 66, 32, 255)); d.line((0, 1, w - 1, 1), fill=(214, 172, 104, 255))
    for x in (0, w - 2): d.rectangle((x, 0, x + 1, 4), fill=(240, 214, 156, 255))
    return cloth

def fit(im, size):
    bb = im.getbbox(); im = im.crop(bb) if bb else im; im = im.copy(); im.thumbnail(size, Image.LANCZOS)
    c = Image.new('RGBA', size, (0, 0, 0, 0)); c.alpha_composite(im, ((size[0] - im.width) // 2, (size[1] - im.height) // 2)); return c

def render(bz):
    mask = shield_mask(); sh = shade(arms(bz, SW, SH, 'shield'), mask)
    s = sh.resize((41, 56), Image.LANCZOS)
    Wd = Image.new('RGBA', (70, 60), (0, 0, 0, 0)); Wd.alpha_composite(banner(bz), (40, 7))
    shadow = Image.new('RGBA', s.size, (0, 0, 0, 0)); shadow.putalpha(s.getchannel('A').point(lambda v: v * 0.75))
    Wd.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(0.8)), (3, 3)); Wd.alpha_composite(s, (1, 1))
    return fit(Wd, (68, 76)), fit(sh, (32, 32))

if __name__ == '__main__':
    BASE, OUT = sys.argv[2:4]; os.makedirs(OUT, exist_ok=True)
    plan = json.load(open(BASE + '/plan.json'))
    for f in plan:
        for s in ('big', 'small'): shutil.copy2('%s/%s_%s.png' % (BASE, f, s), '%s/%s_%s.png' % (OUT, f, s))
    miss = [f for f in B if f not in plan]; assert not miss, miss
    sig = {}
    for f, bz in B.items():
        k = (bz[0], tuple(bz[1]), bz[2], bz[3]); assert k not in sig, (f, sig.get(k)); sig[k] = f
    for f, bz in sorted(B.items()):
        b, s = render(bz); b.save('%s/%s_big.png' % (OUT, f)); s.save('%s/%s_small.png' % (OUT, f)); plan[f] = 'herald'
    json.dump(plan, open(OUT + '/plan.json', 'w'), indent=0)
    ids = sorted(B); cols = 6; cw, ch = 190, 100
    P = Image.new('RGBA', (cols * cw, ((len(ids) + cols - 1) // cols) * ch), (66, 56, 46, 255)); d = ImageDraw.Draw(P)
    for i, f in enumerate(ids):
        x, y = (i % cols) * cw, (i // cols) * ch
        P.alpha_composite(Image.open('%s/%s_big.png' % (BASE, f)).convert('RGBA'), (x + 4, y + 4)); d.text((x + 76, y + 36), '>', fill=(230, 210, 160))
        P.alpha_composite(Image.open('%s/%s_big.png' % (OUT, f)).convert('RGBA'), (x + 86, y + 4))
        P.alpha_composite(Image.open('%s/%s_small.png' % (OUT, f)).convert('RGBA'), (x + 156, y + 26)); d.text((x + 4, y + 84), f[:28], fill='white')
    P.save(OUT + '/herald-preview.png')
    with open(OUT + '/BLAZONS.md', 'w', encoding='utf-8') as fh:
        fh.write('# New arms for factions that shared logo art\n\n| faction | arms | note |\n|---|---|---|\n')
        for f in ids:
            div, cs, chg, ct, note = B[f]
            fh.write('| %s | %s %s%s | %s |\n' % (f, div, '/'.join(NAME[c] for c in cs), (', %s %s' % (chg.replace('_', ' '), NAME[ct])) if chg else '', note))
    print(len(B), 'new arms')
