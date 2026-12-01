"""Give the 21 playable Americas factions their own recruitable units.

Six new unit types are cloned from existing Mesoamerican units (same models,
stats and animations) under neutral names, owned only by the Americas
factions. Recruitment: village levies, spear warriors and bowmen from the
core settlement building (palisade to stone wall), plus copies of each
Mexica pool line in the palace, temple and ball-court chains with the new
unit. Battle-model textures, unit cards and unit text are copied from Mexica.

Reads the installed mod (read-only) and writes new copies into --output-new:
export_descr_unit.txt, export_descr_buildings.txt, battle_models.modeldb,
export_units.txt (UTF-16LE), CARDS.json and REPORT.json.
Uses M2EX Studio's modeldb reader unmodified.
"""
import argparse, copy, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'Medieval 2 Total War Modding', 'tools', 'M2EX-Studio'))

AMERICAS = ['abenaki_communities', 'ottawa_valley_communities', 'northern_plains_communities', 'caddo_communities',
            'cahokia', 'cree_communities', 'upper_mississippi_communities', 'iroquoian_communities',
            'ancestral_innu_communities', 'mikmaq_communities', 'ancestral_anishinaabe_communities',
            'ancestral_pawnee_communities', 'ancestral_pueblo_communities', 'taino_chiefdoms', 'timucua_communities',
            'ancestral_wichita_communities', 'marajoara_chiefdoms', 'mayans', 'cundiboyacense_communities',
            'sierra_nevada_communities', 'sinu_san_jorge_chiefdoms']

# base type, base dictionary, new type, new dictionary, display, short, long
UNITS = [
    ('Aztec Peasants', 'Aztec_Peasants', 'Americas Village Levy', 'DLVA_Americas_Levy', 'Village Levy',
     'Farmers and hunters called out to defend their community.',
     'When raiders threaten, every able household sends its men. They carry clubs, simple spears and hunting weapons and wear no armour. They are cheap and plentiful but will not stand long against trained warriors.'),
    ('Aztec Spearmen', 'Aztec_Spearmen', 'Americas Spear Warriors', 'DLVA_Americas_Spearmen', 'Spear Warriors',
     'Warriors with spears and shields, the backbone of a war party.',
     'Experienced fighting men armed with long spears and carrying hide or wicker shields. They hold a line well and can protect bowmen from a charge, but wear little armour.'),
    ('Aztec Archers', 'Aztec_Archers', 'Americas Bowmen', 'DLVA_Americas_Bowmen', 'Bowmen',
     'Hunters skilled with the bow, deadly from cover.',
     'The bow is the hunter\'s weapon across most of the Americas, and every community has men who use it daily. They shoot well from woods and broken ground but are vulnerable if caught in the open.'),
    ('Aztec Spear Throwers', 'Aztec_Spear_Throwers', 'Americas Dart Throwers', 'DLVA_Americas_Dart_Throwers', 'Dart Throwers',
     'Skirmishers who hurl darts with a throwing stick.',
     'Using a spear-thrower to cast heavy darts with great force, these skirmishers can break up an enemy advance before closing in with clubs.'),
    ('Aztec Warriors', 'Aztec_Warriors', 'Americas Club Warriors', 'DLVA_Americas_Warriors', 'Club Warriors',
     'Seasoned warriors with heavy war clubs.',
     'Men who have proven themselves in raids and feuds, armed with heavy wooden war clubs and axes. They fight aggressively at close quarters and seek to take captives and honours.'),
    ('Jaguar Warriors', 'Jaguar_Warriors', 'Americas Veteran Warriors', 'DLVA_Americas_Veterans', 'Veteran Warriors',
     'The most renowned fighters of the community.',
     'Leaders in war, these veterans have earned their standing through many deeds. They are the best-equipped and steadiest men a chief can call on.'),
]
CORE_ADD = [('Americas Village Levy', '1 1 4 0'), ('Americas Spear Warriors', '1 0.5 4 0'), ('Americas Bowmen', '1 0.7 6 0')]
CORE_ANCHOR = 'recruit_pool "Peasants" 1 1 4 0 requires factions { leon, navarre, }'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--mod', required=True)
    ap.add_argument('--output-new', required=True)
    a = ap.parse_args(argv)
    sys.path.insert(0, STUDIO)
    from m2studio.formats.modeldb import ModelDb, TextureSet
    D = os.path.join(a.mod, 'data')
    P = {'edu': os.path.join(D, 'export_descr_unit.txt'), 'edb': os.path.join(D, 'export_descr_buildings.txt'),
         'mdb': os.path.join(D, 'unit_models', 'battle_models.modeldb'), 'txt': os.path.join(D, 'text', 'export_units.txt')}
    B = {k: open(p, 'rb').read() for k, p in P.items()}
    edu = B['edu'].decode('latin-1'); edb = B['edb'].decode('latin-1')
    if not B['txt'].startswith(b'\xff\xfe'):
        raise SystemExit('export_units.txt is not UTF-16LE')
    txt = B['txt'][2:].decode('utf-16-le')
    nl = '\r\n' if '\r\n' in edu else '\n'
    fac_list = ', '.join(AMERICAS)
    pool_list = 'mesoamerican'  # culture token; EDU ownership limits it to the 21 factions
    report = {'units': [], 'files': {}}

    # EDU clones appended at end
    if any(re.search(r'^type\s+%s\s*$' % re.escape(u[2]), edu, re.M) for u in UNITS):
        raise SystemExit('a new unit type already exists; refusing')
    heads = [(m.start(), m.group(1).strip()) for m in re.finditer(r'^type[ \t]+(.+?)[ \t]*\r?$', edu, re.M)]
    blocks = {}
    for i, (s, n) in enumerate(heads):
        blocks[n] = edu[s:heads[i + 1][0] if i + 1 < len(heads) else len(edu)]
    add = []
    models = set()
    for base, bdic, new, ndic, disp, short, long in UNITS:
        blk = blocks[base].rstrip() + nl
        blk = re.sub(r'^type[ \t]+.*$', 'type             ' + new, blk, count=1, flags=re.M)
        blk = re.sub(r'^dictionary[ \t]+.*$', 'dictionary       %s      ; %s' % (ndic, disp), blk, count=1, flags=re.M)
        blk = re.sub(r'^ownership[ \t]+.*$', 'ownership        ' + fac_list, blk, count=1, flags=re.M)
        blk = re.sub(r'^(era \d+)[ \t]+.*$', lambda m: m.group(1).ljust(17) + fac_list, blk, flags=re.M)
        blk = blk.replace('\r', '').replace('\n', nl)
        m = re.search(r'^soldier[ \t]+([^,\s]+)', blk, re.M); models.add(m.group(1))
        for mm in re.finditer(r'^officer[ \t]+(\S+)', blk, re.M):
            models.add(mm.group(1))
        add.append(blk)
        report['units'].append({'type': new, 'dictionary': ndic, 'display': disp, 'cloned_from': base})
    edu_new = edu.rstrip() + nl + nl + (nl + nl).join(add) + nl

    # EDB
    lines = edb.split('\n')
    out = []
    core_n = clone_n = 0
    mex = {u[0]: u[2] for u in UNITS}
    for l in lines:
        out.append(l)
        cr = '\r' if l.endswith('\r') else ''
        body = l.rstrip('\r')
        if body.strip() == CORE_ANCHOR:
            ind = body[:len(body) - len(body.lstrip())]
            for unit, nums in CORE_ADD:
                out.append('%srecruit_pool "%s" %s requires factions { %s, }%s' % (ind, unit, nums, pool_list, cr))
                core_n += 1
        m = re.match(r'^(\s*recruit_pool\s+)"([^"]+)"(.*?factions\s*\{)\s*mexica,\s*(\}.*)$', body)
        if m and m.group(2) in mex:
            out.append('%s"%s"%s %s, %s%s' % (m.group(1), mex[m.group(2)], m.group(3), pool_list, m.group(4), cr))
            clone_n += 1
    edb_new = '\n'.join(out)

    # text
    tnl = '\r\n' if '\r\n' in txt else '\n'
    keys = {mm.group(1).lower() for mm in re.finditer(r'^\{([^}]+)\}', txt, re.M)}
    rows = []
    for base, bdic, new, ndic, disp, short, long in UNITS:
        for k, v in ((ndic, disp), (ndic + '_descr', long), (ndic + '_descr_short', short)):
            if k.lower() in keys:
                raise SystemExit('text key exists: ' + k)
            rows.append('{%s}%s%s' % (k, v, tnl))
    txt_new = txt if txt.endswith('\n') else txt + tnl
    txt_new += ''.join(rows)
    txt_b = b'\xff\xfe' + txt_new.encode('utf-16-le')

    # modeldb
    db = ModelDb.parse(B['mdb'].decode('latin-1'))
    pairs = []; tex = 0
    for name in sorted(models):
        mdl = db.get(name)
        if mdl is None or mdl.padded:
            raise SystemExit('model missing or padded: ' + name)
        src = next(t for t in mdl.textures if t.faction.lower() == 'mexica')
        srca = next((t for t in mdl.attachments if t.faction.lower() == 'mexica'), None)
        new = copy.deepcopy(mdl)
        have = {t.faction.lower() for t in mdl.textures}
        havea = {t.faction.lower() for t in mdl.attachments}
        for f in AMERICAS:
            if f not in have:
                new.textures.append(TextureSet(f, src.texture, src.normal, src.sprite)); tex += 1
            if srca is not None and f not in havea:
                new.attachments.append(TextureSet(f, srca.texture, srca.normal, srca.sprite))
        pairs.append((mdl, new))
    db.replace_many(pairs)
    ModelDb.parse(db.text)
    mdb_new = db.text.encode('latin-1')

    # cards
    cards = []
    for base, bdic, new, ndic, disp, short, long in UNITS:
        for sub, sfmt, tfmt in (('ui/units', '#%s.tga', '#%s.tga'), ('ui/unit_info', '%s_info.tga', '%s_info.tga')):
            srcdir = os.path.join(D, sub, 'mexica')
            hit = next((f for f in os.listdir(srcdir) if f.lower() == (sfmt % bdic).lower()), None)
            if not hit:
                report.setdefault('card_gaps', []).append('%s/%s' % (sub, sfmt % bdic))
                continue
            h = sha(open(os.path.join(srcdir, hit), 'rb').read())
            for f in AMERICAS:
                tgt = '%s/%s/%s' % (sub, f, tfmt % ndic)
                if not os.path.exists(os.path.join(D, tgt)):
                    cards.append({'kind': sub, 'faction': f, 'unit': new, 'target': tgt,
                                  'donor': '%s/mexica/%s' % (sub, hit), 'sha256': h})

    os.makedirs(a.output_new)
    outs = {'export_descr_unit.txt': (B['edu'], edu_new.encode('latin-1')),
            'export_descr_buildings.txt': (B['edb'], edb_new.encode('latin-1')),
            'battle_models.modeldb': (B['mdb'], mdb_new),
            'export_units.txt': (B['txt'], txt_b)}
    for n, (_, nb) in outs.items():
        open(os.path.join(a.output_new, n), 'xb').write(nb)
    json.dump({'schema': 'dlva-unit-card-donor-plan/1', 'rows': cards, 'gaps': []},
              open(os.path.join(a.output_new, 'CARDS.json'), 'x', encoding='utf-8'), indent=1)
    report['files'] = {n: {'before_sha256': sha(b), 'after_sha256': sha(nb)} for n, (b, nb) in outs.items()}
    report['summary'] = {'new_unit_types': len(UNITS), 'core_pool_lines': core_n, 'cloned_pool_lines': clone_n,
                         'models': sorted(models), 'texture_sets_added': tex, 'card_fills': len(cards),
                         'text_rows': len(rows)}
    json.dump(report, open(os.path.join(a.output_new, 'REPORT.json'), 'x', encoding='utf-8'), indent=1)
    print(json.dumps(report['summary'], indent=1))
    if report.get('card_gaps'):
        print('card gaps:', report['card_gaps'])


if __name__ == '__main__':
    sys.exit(main())
