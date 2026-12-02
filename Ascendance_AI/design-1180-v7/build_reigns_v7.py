#!/usr/bin/env python3
"""Stage the v7 reigns script (dlva_ai_reigns.nut) from the v7 personalities. Never writes to source or install paths.

    python -I -B Ascendance_AI/design-1180-v7/build_reigns_v7.py --v7 <build_v7 output folder> \
        --runtime-strat <staged v7 descr_strat.txt> --traits <installed export_descr_character_traits.txt> \
        --ancillaries <installed export_descr_ancillaries.txt> --sm-factions <installed descr_sm_factions.txt> \
        --output <new folder>

The v6 data builder (design-1180-v6/build_v6.py) runs unchanged, except that it reads the v7 profiles,
type assignments and betrayal tags from the build_v7 output instead of the v2/v4 files, and every faction
of a mesoamerican or nativeindian culture is marked nohorse (no cavalry personas, cav knob capped at 0).
The template is reigns7_template.nut (v6.2 plus the no-horse and landlocked rules).
"""
import argparse, hashlib, importlib.util, json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
V6 = HERE.parent / 'design-1180-v6'
NO_HORSE_CULTURES = {'mesoamerican', 'nativeindian'}


def sha(p):
    b = Path(p).read_bytes()
    return len(b), hashlib.sha256(b).hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def cultures(text):
    out = {}
    for block in re.split(r'(?m)^faction\s+', text)[1:]:
        name = block.split()[0].rstrip(',')
        m = re.search(r'(?m)^culture\s+(\S+)', block)
        if m:
            out[name] = m.group(1)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ('v7', 'runtime-strat', 'traits', 'ancillaries', 'sm-factions', 'output'):
        ap.add_argument('--' + k, type=Path, required=True)
    a = ap.parse_args()
    if a.output.exists() and any(a.output.iterdir()):
        raise SystemExit('Output folder must be new or empty')
    shim = a.output / '_build/shim'; shim.mkdir(parents=True)
    (shim / 'personalities-v2.json').write_bytes((a.v7 / 'personalities-v7.json').read_bytes())
    (shim / 'betrayal-tags.json').write_bytes((a.v7 / 'betrayal-tags.json').read_bytes())
    (shim / 'type-assignments.json').write_bytes((a.v7 / '_build/inputs/type-assignments-v7-full.json').read_bytes())

    b6 = load('dlva_build_v6', V6 / 'build_v6.py')
    real_load = b6.load

    def load_shimmed(name, path):
        mod = real_load(name, path)
        if name == 'dlva_build_v5':
            mod.V2 = shim
            mod.V4 = shim
        return mod
    b6.load = load_shimmed
    data, problems, stats = b6.build_data(a.runtime_strat.read_bytes().decode('latin-1'),
                                          a.traits.read_bytes().decode('latin-1'),
                                          a.ancillaries.read_bytes().decode('latin-1'))
    cult = cultures(a.sm_factions.read_bytes().decode('latin-1'))
    nohorse = []
    for f, info in data['factions'].items():
        if f not in cult:
            problems.append('no culture for ' + f)
        elif cult[f] in NO_HORSE_CULTURES:
            info['nohorse'] = True
            nohorse.append(f)
            if info['mil'] in ('genghis', 'henry'):
                problems.append('%s has no horses but a cavalry header (%s)' % (f, info['mil']))
    if problems:
        raise SystemExit('\n'.join(problems))
    # 'base' is a Squirrel keyword: DATA.base and c.base do not compile (playtest 2026-12-02)
    data['base_vec'] = data.pop('base')
    data['compose'] = dict(data['compose']); data['compose']['base_w'] = data['compose'].pop('base')
    nut = (HERE / 'reigns7_template.nut').read_text(encoding='utf-8').replace(
        '@@DATA@@', json.dumps(data, ensure_ascii=False, indent=1))
    out = a.output / 'runtime/script/modules/dlva_ai_reigns.nut'
    out.parent.mkdir(parents=True)
    out.write_bytes(nut.encode('utf-8'))
    stats['nohorse_factions'] = sorted(nohorse)
    receipt = {'inputs': {'runtime_strat': sha(a.runtime_strat), 'traits': sha(a.traits), 'ancillaries': sha(a.ancillaries),
                          'sm_factions': sha(a.sm_factions), 'v7_personalities': sha(a.v7 / 'personalities-v7.json'),
                          'personality_data_py': sha(V6 / 'personality_data.py'), 'template': sha(HERE / 'reigns7_template.nut')},
               'outputs': {'runtime/script/modules/dlva_ai_reigns.nut': sha(out)}, 'stats': stats,
               'install_to': r'<Medieval II Total War>\script\modules\dlva_ai_reigns.nut (replaces v6.2)',
               'not_verified': 'Quirrel compile, engine load, hasSeaAccess, and everything listed for v6.2.'}
    (a.output / 'RECEIPT.json').write_text(json.dumps(receipt, indent=1) + '\n')
    print(json.dumps({'outputs': receipt['outputs'], 'nohorse': len(nohorse), 'factions': stats['factions']}, indent=1))


if __name__ == '__main__':
    main()
