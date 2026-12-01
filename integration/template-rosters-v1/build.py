"""Build template rosters for mercenary-only playable factions.

Reads an installed DLVA mod (read-only) and templates.json, and writes into
--output-new (must not exist):
  export_descr_buildings.txt   faction added beside its template in each
                               recruit_pool line for a selected unit
  export_descr_unit.txt        faction appended to each selected unit's ownership
  battle_models.modeldb        template's texture set copied for the faction on
                               every model that has the template and lacks it
  CARDS.json                   unit card / info card fills from the template's
                               folders (consumed by ../unit-card-donors-v1/apply_cards.py)
  REPORT.json                  per-faction unit lists and file hashes
Uses M2EX Studio's modeldb reader (m2studio/formats/modeldb.py) unmodified.
"""
import argparse, collections, copy, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'Medieval 2 Total War Modding', 'tools', 'M2EX-Studio'))


def sha(b):
    return hashlib.sha256(b).hexdigest()


def load_units(edu):
    units = {}
    for m in re.finditer(r'^type\s+(.+?)\s*$', edu, re.M):
        units[m.group(1).strip().lower()] = m.start()
    return units


def unit_blocks(edu):
    """name -> (start, end, attrs dict) using raw text offsets."""
    heads = [(m.start(), m.group(1).strip()) for m in re.finditer(r'^type[ \t]+(.+?)[ \t]*\r?$', edu, re.M)]
    out = {}
    for i, (s, name) in enumerate(heads):
        e = heads[i + 1][0] if i + 1 < len(heads) else len(edu)
        body = edu[s:e]
        attrs = {}
        for l in body.splitlines():
            l2 = l.split(';', 1)[0].strip()
            p = l2.split(None, 1)
            if len(p) == 2 and p[0] in ('dictionary', 'ownership', 'attributes', 'soldier', 'officer'):
                attrs.setdefault(p[0], []).append(p[1])
        out[name.lower()] = (s, e, attrs, name)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--mod', required=True)
    ap.add_argument('--output-new', required=True)
    ap.add_argument('--templates', default=os.path.join(HERE, 'templates.json'))
    a = ap.parse_args(argv)
    sys.path.insert(0, STUDIO)
    from m2studio.formats.modeldb import ModelDb, TextureSet
    D = os.path.join(a.mod, 'data')
    cfg = json.load(open(a.templates, encoding='utf-8'))['factions']
    edb_b = open(os.path.join(D, 'export_descr_buildings.txt'), 'rb').read()
    edu_b = open(os.path.join(D, 'export_descr_unit.txt'), 'rb').read()
    mdb_p = os.path.join(D, 'unit_models', 'battle_models.modeldb')
    mdb_b = open(mdb_p, 'rb').read()
    edb = edb_b.decode('latin-1'); edu = edu_b.decode('latin-1')
    blocks = unit_blocks(edu)

    # template recruit sets
    pool_rx = re.compile(r'(recruit_pool\s+"([^"]+)"[^\n]*?factions\s*\{)([^}]*)(\})')
    tpl_units = collections.defaultdict(set)
    for m in pool_rx.finditer(edb):
        toks = [t.strip() for t in m.group(3).replace(',', ' ').split()]
        for t in toks:
            tpl_units[t].add(m.group(2).lower())
    selected = {}
    report = {'factions': {}}
    for fac, c in cfg.items():
        excl = {x.lower() for x in c['exclude']}
        sel = set()
        for u in tpl_units[c['template']]:
            if u in excl or u not in blocks:
                continue
            attrs = ' '.join(blocks[u][2].get('attributes', [])).lower()
            if 'general_unit' in attrs:
                continue
            sel.add(u)
        missing_excl = sorted(excl - tpl_units[c['template']])
        selected[fac] = sel
        report['factions'][fac] = {'template': c['template'], 'units': sorted(blocks[u][3] for u in sel),
                                   'exclusions_not_in_template': missing_excl}

    # EDB
    def edb_sub(m):
        unit = m.group(2).lower()
        toks = [t.strip() for t in m.group(3).replace(',', ' ').split()]
        add = [f for f, c in cfg.items() if c['template'] in toks and unit in selected[f] and f not in toks]
        if not add:
            return m.group(0)
        return m.group(1) + ' ' + ''.join(f + ', ' for f in add) + m.group(3).lstrip() + m.group(4)
    edb_new = pool_rx.sub(edb_sub, edb)
    pool_adds = sum(1 for _ in pool_rx.finditer(edb_new)) - sum(1 for _ in pool_rx.finditer(edb))
    assert pool_adds == 0

    # EDU ownership
    own_rx = re.compile(r'^(ownership[ \t]+)([^\r\n;]*?)([ \t]*)(\r?)$', re.M)
    pieces, last = [], 0
    own_changes = 0
    for name, (s, e, attrs, disp) in sorted(blocks.items(), key=lambda kv: kv[1][0]):
        adders = [f for f in cfg if name in selected[f]]
        if not adders:
            continue
        m = own_rx.search(edu, s, e)
        if not m:
            raise SystemExit('no ownership line for %s' % disp)
        cur = [x.strip() for x in m.group(2).split(',') if x.strip()]
        new = cur + [f for f in adders if f not in cur]
        if new == cur:
            continue
        pieces.append(edu[last:m.start()])
        pieces.append(m.group(1) + ', '.join(new) + m.group(3) + m.group(4))
        last = m.end()
        own_changes += 1
    pieces.append(edu[last:])
    edu_new = ''.join(pieces)

    # modeldb
    db = ModelDb.parse(mdb_b.decode('latin-1'))
    pairs = []
    tex_adds = collections.Counter()
    for mdl in db.models:
        if mdl.padded:
            continue
        have = {t.faction.lower() for t in mdl.textures}
        new = None
        for fac, c in cfg.items():
            tpl = c['template']
            sets = [t for t in mdl.textures if t.faction.lower() == tpl]
            if not sets or fac in have:
                continue
            if new is None:
                new = copy.deepcopy(mdl)
            t = sets[0]
            new.textures.append(TextureSet(fac, t.texture, t.normal, t.sprite))
            att = next((x for x in mdl.attachments if x.faction.lower() == tpl), None)
            if att is not None and not any(x.faction.lower() == fac for x in mdl.attachments):
                new.attachments.append(TextureSet(fac, att.texture, att.normal, att.sprite))
            have.add(fac)
            tex_adds[fac] += 1
        if new is not None:
            pairs.append((mdl, new))
    db.replace_many(pairs)
    mdb_new = db.text.encode('latin-1')
    ModelDb.parse(db.text)  # reparse check

    # cards
    cards = []
    for fac, sel in selected.items():
        tpl = cfg[fac]['template']
        for u in sel:
            dic = blocks[u][2].get('dictionary', [''])[0].split()[0] if blocks[u][2].get('dictionary') else None
            if not dic:
                continue
            for sub, fmt in (('ui/units', '#%s.tga'), ('ui/unit_info', '%s_info.tga')):
                tgt = os.path.join(D, sub, fac, fmt % dic)
                src = os.path.join(D, sub, tpl, fmt % dic)
                if os.path.exists(tgt) or not os.path.exists(src):
                    continue
                cards.append({'kind': sub, 'faction': fac, 'unit': blocks[u][3],
                              'target': '%s/%s/%s' % (sub, fac, fmt % dic),
                              'donor': '%s/%s/%s' % (sub, tpl, fmt % dic),
                              'sha256': sha(open(src, 'rb').read())})
    os.makedirs(a.output_new)
    outs = {'export_descr_buildings.txt': (edb_b, edb_new.encode('latin-1')),
            'export_descr_unit.txt': (edu_b, edu_new.encode('latin-1')),
            'battle_models.modeldb': (mdb_b, mdb_new)}
    for n, (_, nb) in outs.items():
        open(os.path.join(a.output_new, n), 'xb').write(nb)
    json.dump({'schema': 'dlva-unit-card-donor-plan/1', 'rows': cards, 'gaps': []},
              open(os.path.join(a.output_new, 'CARDS.json'), 'x', encoding='utf-8'), indent=1)
    report['files'] = {n: {'before_sha256': sha(b), 'after_sha256': sha(nb), 'before_bytes': len(b), 'after_bytes': len(nb)}
                       for n, (b, nb) in outs.items()}
    report['summary'] = {'ownership_lines_changed': own_changes,
                         'recruit_pool_lines_changed': sum(1 for x, y in zip(edb.splitlines(), edb_new.splitlines()) if x != y),
                         'modeldb_texture_sets_added': dict(tex_adds), 'card_fills': len(cards),
                         'units_per_faction': {f: len(s) for f, s in selected.items()}}
    json.dump(report, open(os.path.join(a.output_new, 'REPORT.json'), 'x', encoding='utf-8'), indent=1)
    print(json.dumps(report['summary'], indent=1))
    for f, r in report['factions'].items():
        if r['exclusions_not_in_template']:
            print('note', f, 'exclusions not in template:', r['exclusions_not_in_template'])


if __name__ == '__main__':
    sys.exit(main())
