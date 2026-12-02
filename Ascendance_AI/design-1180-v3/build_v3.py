#!/usr/bin/env python3
"""Stage v3 (v2 profiles + archetype decision trees). Never writes to source or install paths.

    python -I -B Ascendance_AI/design-1180-v3/build_v3.py --runtime-db <installed db> --output <new folder>

The runtime AI database is derived from the source build by the rebel id swap
(independents -> slave). v3 changes only the AI database; descr_strat header
pairs stay as installed by design-1180-v2 (tools/apply_native_ai_types.py).
"""
import argparse, hashlib, importlib.util, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / 'authoring/current-source36/data'
STRAT = 'world/maps/campaign/imperial_campaign/descr_strat.txt'
V2 = ROOT / 'Ascendance_AI/design-1180-v2'


def sha(p):
    b = Path(p).read_bytes()
    return len(b), hashlib.sha256(b).hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def assignments():
    raw = json.loads((HERE / 'archetype-assignments.json').read_text(encoding='utf-8'))
    out = {}
    for arch, keys in raw.items():
        if arch.startswith('_'):
            continue
        for k in keys:
            if k in out:
                raise SystemExit('Profile in two archetypes: ' + k)
            out[k] = arch
    return out


def to_runtime(db):
    return db.replace(b'target_faction="independents"', b'target_faction="slave"').replace(
        b'independents, balanced smith slave_faction', b'slave, balanced smith slave_faction')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--runtime-db', type=Path)
    ap.add_argument('--output', type=Path, required=True)
    a = ap.parse_args()
    if a.output.exists() and any(a.output.iterdir()):
        raise SystemExit('Output folder must be new or empty')
    build = load('dlva_ai_build', ROOT / 'Ascendance_AI/build.py')
    arch = load('dlva_archetypes', HERE / 'archetypes.py')
    profiles = json.loads((V2 / 'personalities-v2.json').read_text(encoding='utf-8'))
    amap = assignments()
    for k, v in amap.items():
        if k not in profiles:
            raise SystemExit('Unknown profile ' + k)
        if v == 'papal' and profiles[k]['style'] != 'papal':
            raise SystemExit('papal archetype needs papal style: ' + k)
    original_read = build.read_json_object
    build.read_json_object = lambda path, desc: original_read(V2 / 'personalities-v2.json' if desc == 'Personalities' else path, desc)
    added = {}
    original_personality = build.personality

    def personality(root, key, p, *rest, **kw):
        original_personality(root, key, p, *rest, **kw)
        label = root[-1]
        assert label.get('name') == 'asc_' + key
        a_name = amap.get(p['family'], 'kingdom') if p.get('era_from', 1180) == 1180 else 'kingdom'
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
    work = a.output / '_build'; work.mkdir(parents=True)
    (work / 'mapping.json').write_text(json.dumps(mapping, indent=1))
    build.build(SOURCE / STRAT, SOURCE / 'descr_campaign_ai_db_ex.xml', work, mapping_path=work / 'mapping.json',
                native_catalogue_path=ROOT / 'config/faction-native-standard-v2.json', database_input_epoch='standard_1180_v2')
    if (work / 'descr_strat.txt').read_bytes() != (SOURCE / STRAT).read_bytes():
        raise SystemExit('Builder changed ai_label assignments')
    db = (work / 'data/descr_campaign_ai_db_ex.xml').read_bytes()
    src = a.output / 'source'; src.mkdir()
    (src / 'descr_campaign_ai_db_ex.xml').write_bytes(db)
    if a.runtime_db:
        before = sha(a.runtime_db)[1]
        allowed = {hashlib.sha256(to_runtime((SOURCE / 'descr_campaign_ai_db_ex.xml').read_bytes())).hexdigest(): 'original',
                   'c29856a0cbe64fb4fd739702038629bb0070c3eafe6cc9bda43acce03511268f': 'v2'}
        if before not in allowed:
            raise SystemExit('Installed AI database is neither the original nor v2; stop and inspect')
        print('installed AI database is ' + allowed[before], file=sys.stderr)
    rt = a.output / 'runtime/data'; rt.mkdir(parents=True)
    (rt / 'descr_campaign_ai_db_ex.xml').write_bytes(to_runtime(db))
    receipt = {'inputs': {'source_db': sha(SOURCE / 'descr_campaign_ai_db_ex.xml'), 
                          'runtime_db': sha(a.runtime_db) if a.runtime_db else None,
                          'archetypes_py': sha(HERE / 'archetypes.py'), 'assignments': sha(HERE / 'archetype-assignments.json'),
                          'personalities_v2': sha(V2 / 'personalities-v2.json')},
               'outputs': {str(p.relative_to(a.output)).replace('\\', '/'): sha(p) for p in sorted(a.output.rglob('*'))
                           if p.is_file() and '_build' not in p.parts},
               'archetype_rules_added': {k: v for k, v in sorted(added.items()) if v[1]},
               'not_verified': 'Engine load, campaign start, AI behaviour, end turn and save/reload.'}
    (a.output / 'RECEIPT.json').write_text(json.dumps(receipt, indent=1) + '\n')
    print(json.dumps({'outputs': receipt['outputs'], 'labels_with_archetype_rules': len(receipt['archetype_rules_added'])}, indent=1))


if __name__ == '__main__':
    main()
