#!/usr/bin/env python3
"""Stage v7: v4 AI database rebuilt with personalities for the eight waking 1180 factions,
three behaviour-type moves, the 30 asc_type_ switching labels, and the M2EX betrayal block.
Never writes to source or install paths.

    python -I -B Ascendance_AI/design-1180-v7/build_v7.py \
        --runtime-db <installed descr_campaign_ai_db_ex.xml> \
        --runtime-script <installed campaign_script.txt> --output <new folder>

Steps
  1. personalities-v7.json = design-1180-v2/personalities-v2.json + design-wake.json
     (same field rules as design-1180-v2/update_profiles.py).
  2. type assignments = design-1180-v4/type-assignments.json + type-assignments-v7.json moves.
  3. The v4 builder runs from source with those two inputs (labels asc_<key>).
  4. The runtime database gets the rebel swap and the 30 generic asc_type_<type> labels
     (design-1180-v6/type_labels.py logic, first family of each type as the template).
  5. campaign_script.txt gets the regenerated '; DLVA AI v4' set_ai_personality block.
"""
import argparse, hashlib, importlib.util, json, re, sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
AI = ROOT / 'Ascendance_AI'
V2, V4, V6 = AI / 'design-1180-v2', AI / 'design-1180-v4', AI / 'design-1180-v6'
SOURCE = ROOT / 'authoring/current-source36/data'
STRAT = 'world/maps/campaign/imperial_campaign/descr_strat.txt'
FIELDS = ('style', 'strength_required', 'invasion_priority', 'max_existing_enemies', 'rivals', 'partners')
INSTALLED_OK = {
    '5b4996847fb8fa111966fcb7cd12053c3ba5061eb42e590e2ffd875c46dcf4a8': 'v4',
    'e104d814cf7a4933edd9ac27f4388c507eb6009684bd1a343169863d1ce7eba0': 'v4 + v6.2 type labels',
}


def sha(p):
    b = Path(p).read_bytes()
    return len(b), hashlib.sha256(b).hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def profiles_v7():
    profiles = json.loads((V2 / 'personalities-v2.json').read_text(encoding='utf-8'))
    design = json.loads((HERE / 'design-wake.json').read_text(encoding='utf-8'))
    changed = {}
    for key, spec in design.items():
        if key.startswith('_'):
            continue
        p = profiles[key]
        if p.get('era_from', 1180) != 1180 or p['family'] != key:
            raise SystemExit('Not a 1180 base profile: ' + key)
        for k in spec['rivals'] + spec['partners']:
            if k not in profiles:
                raise SystemExit('%s names unknown profile %s' % (key, k))
        changed[key] = {f: (p.get(f), spec[f]) for f in FIELDS if p.get(f) != spec[f]}
        for f in FIELDS:
            p[f] = spec[f]
        p['military_disposition'] = re.sub(r'frontline ratio [0-9.]+', 'frontline ratio ' + str(spec['strength_required']), p['military_disposition'])
        p['military_disposition'] = re.sub(r'at most \d+ existing', 'at most ' + str(spec['max_existing_enemies']) + ' existing', p['military_disposition'])
        p['native_ai_type'] = spec['native_ai']
        p['design_v7_rationale'] = spec['why']
    return profiles, changed


def assignments_v7():
    raw = json.loads((V4 / 'type-assignments.json').read_text(encoding='utf-8'))
    moves = json.loads((HERE / 'type-assignments-v7.json').read_text(encoding='utf-8'))['moves']
    types = {t: list(v) for t, v in raw['types'].items()}
    for fam, new in moves.items():
        if new not in types:
            raise SystemExit('Unknown type ' + new)
        for t in types:
            if fam in types[t]:
                types[t].remove(fam)
        types[new].append(fam)
    out = {}
    for t, keys in types.items():
        if not keys:
            raise SystemExit('Type left empty: ' + t)
        for k in keys:
            if k in out:
                raise SystemExit('Profile in two types: ' + k)
            out[k] = t
    return types, out, raw.get('betrayal_overrides', {})


def to_runtime(db):
    return db.replace(b'target_faction="independents"', b'target_faction="slave"').replace(
        b'independents, balanced smith slave_faction', b'slave, balanced smith slave_faction')


def add_type_labels(db_text, types):
    tl = load('dlva_type_labels', V6 / 'type_labels.py')
    if 'asc_type_' in db_text:
        raise SystemExit('Database already has type labels')
    out, report = [], {}
    for t, fams in types.items():
        block = src = None
        for fam in fams:
            m = re.search(r'<faction_ai_label name="asc_' + re.escape(fam) + r'">.*?</faction_ai_label>', db_text, re.S)
            if m:
                block, src = m.group(0), fam
                break
        if block is None:
            raise SystemExit('No label for type ' + t)
        lab, removed = tl.generic_label(block, t)
        out.append(lab); report[t] = dict(source='asc_' + src, removed_targeted_entries=removed)
    end = db_text.rindex('</faction_ai_label>') + len('</faction_ai_label>')
    nl = db_text.find('\n', end) + 1
    insert = '\t<!-- DLVA AI v7: generic behaviour-type labels for mid-game switching (generated by design-1180-v7/build_v7.py) -->\n' + ''.join(out)
    return db_text[:nl] + insert + db_text[nl:], report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--runtime-db', type=Path, required=True)
    ap.add_argument('--runtime-script', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    a = ap.parse_args()
    if a.output.exists() and any(a.output.iterdir()):
        raise SystemExit('Output folder must be new or empty')
    before = sha(a.runtime_db)[1]
    if before not in INSTALLED_OK:
        raise SystemExit('Installed AI database is not v4 or v6.2; stop and inspect')
    print('installed AI database is ' + INSTALLED_OK[before], file=sys.stderr)

    profiles, changed = profiles_v7()
    types, amap, betrayal_over = assignments_v7()
    gen = a.output / '_build/inputs'; gen.mkdir(parents=True)
    (gen / 'personalities-v7.json').write_text(json.dumps(profiles, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    (gen / 'type-assignments-v7-full.json').write_text(json.dumps({'types': types, 'betrayal_overrides': betrayal_over}, indent=1) + '\n')

    build = load('dlva_ai_build', AI / 'build.py')
    arch = load('dlva_behaviour_types', V4 / 'behaviour_types.py')
    for k, v in amap.items():
        if k not in profiles:
            raise SystemExit('Unknown profile ' + k)
        if v not in arch.TYPES:
            raise SystemExit('Unknown type ' + v)
        if (v == 'papal_arbiter') != (profiles[k]['style'] == 'papal'):
            raise SystemExit('papal_arbiter must match the papal style: ' + k)
    missing = {k for k, v in profiles.items() if v['family'] == k} - set(amap)
    if missing:
        raise SystemExit('Families without a type: ' + ', '.join(sorted(missing)))
    original_read = build.read_json_object
    build.read_json_object = lambda path, desc: original_read(gen / 'personalities-v7.json' if desc == 'Personalities' else path, desc)
    added = {}
    original_personality = build.personality

    def personality(root, key, p, *rest, **kw):
        original_personality(root, key, p, *rest, **kw)
        label = root[-1]
        assert label.get('name') == 'asc_' + key
        a_name = amap[p['family']]
        added[key] = (a_name, arch.apply(label, a_name, p))
    build.personality = personality

    text = (SOURCE / STRAT).read_bytes().decode('latin-1')
    mapping = {}
    for m in build.FACTION.finditer(text):
        end = text.find('\nfaction', m.end())
        label = build.AI.search(text[m.start():end if end > 0 else len(text)])
        name = label.group().split()[1] if label else ''
        if name.startswith('asc_'):
            mapping[m.group(2)] = name[4:]
    work = a.output / '_build'
    (work / 'mapping.json').write_text(json.dumps(mapping, indent=1))
    build.build(SOURCE / STRAT, SOURCE / 'descr_campaign_ai_db_ex.xml', work, mapping_path=work / 'mapping.json',
                native_catalogue_path=ROOT / 'config/faction-native-standard-v2.json', database_input_epoch='standard_1180_v2')
    if (work / 'descr_strat.txt').read_bytes() != (SOURCE / STRAT).read_bytes():
        raise SystemExit('Builder changed ai_label assignments')
    db = (work / 'data/descr_campaign_ai_db_ex.xml').read_bytes()
    rt_text, label_report = add_type_labels(to_runtime(db).decode('latin-1'), types)
    ET.fromstring(rt_text.encode('latin-1'))
    rt = a.output / 'runtime/data'; rt.mkdir(parents=True)
    (rt / 'descr_campaign_ai_db_ex.xml').write_bytes(rt_text.encode('latin-1'))

    v4b = load('dlva_build_v4', V4 / 'build_v4.py')
    tags = {}
    for faction, key in mapping.items():
        fam = profiles[key]['family']
        tags[faction] = betrayal_over.get(fam, arch.TYPES[amap[fam]][1])
    out_script = rt / 'world/maps/campaign/imperial_campaign/campaign_script.txt'
    out_script.parent.mkdir(parents=True, exist_ok=True)
    out_script.write_bytes(v4b.patch_script(a.runtime_script.read_bytes(), tags))
    (a.output / 'betrayal-tags.json').write_text(json.dumps(tags, indent=1) + '\n')
    (a.output / 'personalities-v7.json').write_bytes((gen / 'personalities-v7.json').read_bytes())
    (a.output / 'profile-changes.json').write_text(json.dumps(changed, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')

    receipt = {'inputs': {'source_db': sha(SOURCE / 'descr_campaign_ai_db_ex.xml'), 'runtime_db': sha(a.runtime_db),
                          'runtime_script': sha(a.runtime_script),
                          'design_wake': sha(HERE / 'design-wake.json'), 'type_moves': sha(HERE / 'type-assignments-v7.json'),
                          'personalities_v2': sha(V2 / 'personalities-v2.json'), 'v4_assignments': sha(V4 / 'type-assignments.json')},
               'outputs': {str(p.relative_to(a.output)).replace('\\', '/'): sha(p) for p in sorted(a.output.rglob('*'))
                           if p.is_file() and '_build' not in p.parts},
               'profiles_changed': sorted(changed), 'type_moves': {k: amap[k] for k in json.loads((HERE / 'type-assignments-v7.json').read_text())['moves']},
               'type_labels': label_report, 'betrayal_tags': len(tags),
               'not_verified': 'Engine load, campaign start, AI behaviour, end turn and save/reload.'}
    (a.output / 'RECEIPT.json').write_text(json.dumps(receipt, indent=1) + '\n')
    print(json.dumps({'outputs': receipt['outputs'], 'profiles_changed': receipt['profiles_changed']}, indent=1))


if __name__ == '__main__':
    main()
