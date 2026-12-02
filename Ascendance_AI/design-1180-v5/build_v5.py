#!/usr/bin/env python3
"""Stage v5 (reign temperaments) as an M2EX script module. Never writes to source or install paths.

    python -I -B Ascendance_AI/design-1180-v5/build_v5.py --runtime-strat <installed descr_strat.txt> --output <new folder>

Inputs: v4 type assignments and betrayal tags, v2 profiles (partners, rivals), the
installed descr_strat (each faction's economic/military header words, which the
script uses to calibrate the engine's troop persona indices on a fresh campaign).
Output: script/modules/dlva_ai_reigns.nut plus a receipt. v5 does not touch the AI
database, descr_strat or campaign_script.txt.
"""
import argparse, hashlib, importlib.util, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
V2 = ROOT / 'Ascendance_AI/design-1180-v2'
V4 = ROOT / 'Ascendance_AI/design-1180-v4'
SOURCE_STRAT = ROOT / 'authoring/current-source36/data/world/maps/campaign/imperial_campaign/descr_strat.txt'
VANILLA_TROOPS = ['smith', 'mao', 'genghis', 'stalin', 'napoleon', 'henry', 'caesar']
EXTRA_TROOPS = ['heinrich', 'subotai', 'richard', 'doge', 'robert', 'knud', 'roger', 'alfonso', 'wyvadslaw', 'vlad',
                'saladin', 'tzar', 'arslan', 'tahar']
ECON = ['balanced', 'religious', 'trader', 'comfortable', 'bureaucrat', 'craftsman', 'sailor', 'fortified']
HEADER = re.compile(r'^faction\s+([A-Za-z0-9_]+)\s*,\s*([a-z]+)\s+([a-z]+)', re.M)
LABEL = re.compile(r'^ai_label\s+asc_([A-Za-z0-9_]+)', re.M)


def sha(p):
    b = Path(p).read_bytes()
    return len(b), hashlib.sha256(b).hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def strat_factions(text):
    """faction -> (economic, military, profile key) from descr_strat headers and ai_label lines."""
    out = {}
    heads = list(HEADER.finditer(text))
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        lab = LABEL.search(text, m.end(), end)
        out[m.group(1)] = (m.group(2), m.group(3), lab.group(1) if lab else None)
    return out


def sq(v, ind=0):
    """Squirrel literal (JSON-shaped tables are valid Squirrel)."""
    return json.dumps(v, ensure_ascii=False, indent=1)


def build_data(runtime_strat_text):
    tm = load('dlva_temperaments', HERE / 'temperaments.py')
    profiles = json.loads((V2 / 'personalities-v2.json').read_text(encoding='utf-8'))
    tags = json.loads((V4 / 'betrayal-tags.json').read_text(encoding='utf-8'))
    raw = json.loads((V4 / 'type-assignments.json').read_text(encoding='utf-8'))['types']
    fam_type = {k: ty for ty, ks in raw.items() for k in ks}
    src = strat_factions(SOURCE_STRAT.read_bytes().decode('latin-1'))
    rt = strat_factions(runtime_strat_text)
    key_to_factions = {}
    for f, (_, _, key) in src.items():
        if key:
            key_to_factions.setdefault(key, []).append(f)
    factions, problems = {}, []
    for f, (econ, mil, key) in sorted(src.items()):
        if f in ('independents', 'slave') or not key:
            continue
        if f not in rt:
            problems.append('not in installed descr_strat: ' + f); continue
        e, m = rt[f][0], rt[f][1]
        if e not in ECON or m not in VANILLA_TROOPS + EXTRA_TROOPS:
            problems.append('odd header %s: %s %s' % (f, e, m))
        p = profiles[key]
        def names(keys):
            return sorted({x for k in keys for x in key_to_factions.get(k, [])} - {f})
        factions[f] = dict(type=fam_type[p['family']], tag=tags[f], econ=e, mil=m,
                           partners=names(p.get('partners', [])), rivals=names(p.get('rivals', [])))
    temps = [dict(v) for v in tm.T.values()]
    for v in temps:
        for w in v['econ']:
            assert w in ECON, w
        for w in v['mil']:
            assert w in VANILLA_TROOPS, w
        for w in v['extra_mil']:
            assert w in EXTRA_TROOPS, w
    data = dict(temperaments=temps, affinities=tm.affinities(), caps=tm.CAPS, factions=factions,
                troop_words=VANILLA_TROOPS + EXTRA_TROOPS)
    return data, problems


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--runtime-strat', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    a = ap.parse_args()
    if a.output.exists() and any(a.output.iterdir()):
        raise SystemExit('Output folder must be new or empty')
    data, problems = build_data(a.runtime_strat.read_bytes().decode('latin-1'))
    if problems:
        raise SystemExit('\n'.join(problems))
    nut = (HERE / 'reigns_template.nut').read_text(encoding='utf-8').replace('@@DATA@@', sq(data))
    out = a.output / 'runtime/script/modules/dlva_ai_reigns.nut'
    out.parent.mkdir(parents=True)
    out.write_bytes(nut.encode('utf-8'))
    receipt = {'inputs': {'runtime_strat': sha(a.runtime_strat), 'temperaments_py': sha(HERE / 'temperaments.py'),
                          'template': sha(HERE / 'reigns_template.nut'), 'betrayal_tags': sha(V4 / 'betrayal-tags.json'),
                          'type_assignments': sha(V4 / 'type-assignments.json')},
               'outputs': {'runtime/script/modules/dlva_ai_reigns.nut': sha(out)},
               'factions': len(data['factions']), 'temperaments': len(data['temperaments']),
               'install_to': r'<Medieval II Total War>\script\modules\dlva_ai_reigns.nut (new file)',
               'not_verified': 'Quirrel compile, engine load, the event payload field names, persona writes, '
                               'counter persistence across save/reload, AI behaviour.'}
    (a.output / 'RECEIPT.json').write_text(json.dumps(receipt, indent=1) + '\n')
    print(json.dumps(receipt, indent=1))


if __name__ == '__main__':
    main()
