#!/usr/bin/env python3
"""Stage the v2 personality outputs. Never writes to source or install paths.

    python -I -B Ascendance_AI/design-1180-v2/build_v2.py --runtime-strat <installed descr_strat copy> --output <new folder>

Outputs:
  source/descr_campaign_ai_db_ex.xml   authoring epoch (independents) built by Ascendance_AI/build.py from personalities-v2.json
  source/descr_strat.txt               authoring descr_strat with v2 economic/military pairs
  runtime/data/descr_campaign_ai_db_ex.xml           installed epoch (slave), same rules
  runtime/data/world/maps/campaign/imperial_campaign/descr_strat.txt   given runtime descr_strat with v2 pairs only
"""
import argparse, hashlib, importlib.util, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / 'authoring/current-source36/data'
STRAT = 'world/maps/campaign/imperial_campaign/descr_strat.txt'


def sha(p):
    b = Path(p).read_bytes()
    return len(b), hashlib.sha256(b).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--runtime-strat', type=Path, required=True)
    ap.add_argument('--runtime-db', type=Path, help='Installed AI database, checked to be the slave-epoch twin of the source database')
    ap.add_argument('--output', type=Path, required=True)
    a = ap.parse_args()
    if a.output.exists() and any(a.output.iterdir()):
        raise SystemExit('Output folder must be new or empty')
    spec = importlib.util.spec_from_file_location('dlva_ai_build', ROOT / 'Ascendance_AI/build.py')
    build = importlib.util.module_from_spec(spec); spec.loader.exec_module(build)
    original = build.read_json_object
    v2 = HERE / 'personalities-v2.json'
    build.read_json_object = lambda path, desc: original(v2 if desc == 'Personalities' else path, desc)
    mapping = {}
    text = (SOURCE / STRAT).read_bytes().decode('latin-1')
    for m in build.FACTION.finditer(text):
        end = text.find('\nfaction', m.end())
        label = build.AI.search(text[m.start():end if end > 0 else len(text)])
        name = label.group().split()[1] if label else ''
        if name.startswith('asc_'):
            mapping[m.group(2)] = name[4:]
    work = a.output / '_build'
    work.mkdir(parents=True)
    (work / 'mapping.json').write_text(json.dumps(mapping, indent=1))
    report = build.build(SOURCE / STRAT, SOURCE / 'descr_campaign_ai_db_ex.xml', work,
                         mapping_path=work / 'mapping.json',
                         native_catalogue_path=ROOT / 'config/faction-native-standard-v2.json',
                         database_input_epoch='standard_1180_v2')
    if (work / 'descr_strat.txt').read_bytes() != (SOURCE / STRAT).read_bytes():
        raise SystemExit('Builder changed ai_label assignments; v2 must keep every label')
    src_out = a.output / 'source'; src_out.mkdir()
    db = (work / 'data/descr_campaign_ai_db_ex.xml').read_bytes()
    (src_out / 'descr_campaign_ai_db_ex.xml').write_bytes(db)
    tool = ROOT / 'tools/apply_native_ai_types.py'
    run = lambda s, o: json.loads(subprocess.run([sys.executable, '-I', '-B', str(tool), '--strat', str(s), '--output', str(o)], check=True, capture_output=True, text=True).stdout)
    src_types = run(SOURCE / STRAT, src_out / 'descr_strat.txt')
    # Installed epoch differs from source only by the rebel faction id.
    runtime_db = db.replace(b'target_faction="independents"', b'target_faction="slave"').replace(
        b'independents, balanced smith slave_faction', b'slave, balanced smith slave_faction')
    if a.runtime_db:
        before = (SOURCE / 'descr_campaign_ai_db_ex.xml').read_bytes()
        twin = before.replace(b'target_faction="independents"', b'target_faction="slave"').replace(
            b'independents, balanced smith slave_faction', b'slave, balanced smith slave_faction')
        if twin != a.runtime_db.read_bytes():
            raise SystemExit('Installed AI database is not the expected slave-epoch twin of source; stop')
    rt = a.output / 'runtime/data'
    (rt / STRAT).parent.mkdir(parents=True)
    (rt / 'descr_campaign_ai_db_ex.xml').write_bytes(runtime_db)
    rt_types = run(a.runtime_strat, rt / STRAT)
    receipt = {
        'inputs': {'source_db': sha(SOURCE / 'descr_campaign_ai_db_ex.xml'), 'source_strat': sha(SOURCE / STRAT),
                   'runtime_strat': sha(a.runtime_strat), 'runtime_db': sha(a.runtime_db) if a.runtime_db else None,
                   'personalities_v2': sha(v2), 'design': sha(HERE / 'design.json')},
        'outputs': {str(p.relative_to(a.output)).replace('\\', '/'): sha(p) for p in sorted(a.output.rglob('*')) if p.is_file() and '_build' not in p.parts},
        'header_changes_source': src_types, 'header_changes_runtime': rt_types,
        'labels': len(report['available_personality_labels']),
        'not_verified': 'Engine load, campaign start, AI turn behaviour, end turn and save/reload are not observed.'}
    (a.output / 'RECEIPT.json').write_text(json.dumps(receipt, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps({k: receipt[k] for k in ('outputs', 'labels')}, indent=1))


if __name__ == '__main__':
    main()
