#!/usr/bin/env python3
"""Stage v6 (living personalities) as an M2EX script module. Never writes to source or install paths.

    python -I -B Ascendance_AI/design-1180-v6/build_v6.py --runtime-strat <installed descr_strat.txt> \
        --traits <installed export_descr_character_traits.txt> --output <new folder>

Output: runtime/script/modules/dlva_ai_reigns.nut (same name as v5, which it replaces) and RECEIPT.json.
v6 does not touch the AI database, descr_strat or campaign_script.txt.
"""
import argparse, hashlib, importlib.util, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
V5 = ROOT / 'Ascendance_AI/design-1180-v5'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def sha(p):
    b = Path(p).read_bytes()
    return len(b), hashlib.sha256(b).hexdigest()


def build_data(strat_text, traits_text):
    v5 = load('dlva_build_v5', V5 / 'build_v5.py')
    pd = load('dlva_personality_data', HERE / 'personality_data.py')
    base_data, problems = v5.build_data(strat_text)
    factions = base_data['factions']
    K = set(pd.KNOBS)

    def vec(d, where):
        for k in d:
            if k not in K:
                problems.append('unknown knob %s in %s' % (k, where))
        return {k: float(v) for k, v in d.items()}
    for t in {f['type'] for f in factions.values()}:
        if t not in pd.BASE:
            problems.append('no base vector for type ' + t)
    for g, ts in pd.TYPE_GROUPS.items():
        for t in ts:
            if t not in pd.BASE:
                problems.append('unknown type %s in group %s' % (t, g))
    known_traits = set(re.findall(r'^Trait\s+(\S+)', traits_text, re.M))
    traits = {k: vec(v, k) for k, v in pd.TRAITS.items() if k in known_traits}
    missing_traits = sorted(set(pd.TRAITS) - known_traits)
    hate_names = sorted({m[5:] for m in known_traits if m.startswith(('Hates', 'Fears')) and len(m) > 5})
    faiths = {'catholic', 'orthodox', 'islam', 'heretic', 'pagan', 'spirit', 'sun'}
    hates = {}
    for x in hate_names:
        xl = x.lower()
        if xl in faiths:
            continue
        target = pd.HATE_ALIASES.get(xl, xl)
        if target in factions:
            hates[xl] = [target]
    eras = []
    for key, name, line, flt, v in pd.ERAS:
        if flt.startswith('type:') and flt[5:] not in pd.TYPE_GROUPS:
            problems.append('era filter group ' + flt)
        eras.append(dict(key=key, name=name, line=line, filter=flt, vec=vec(v, key)))
    ambitions = {}
    for k, (name, target, aff, v) in pd.AMBITIONS.items():
        for g in aff:
            if g not in pd.TYPE_GROUPS:
                problems.append('ambition %s group %s' % (k, g))
        ambitions[k] = dict(name=name, target=target, aff=aff, vec=vec(v, k))
    temps = {}
    for k, (name, w, v) in pd.TEMPERAMENTS.items():
        for a in w:
            if a not in pd.LEADER:
                problems.append('temperament %s weight %s' % (k, a))
        temps[k] = dict(name=name, w=w, vec=vec(v, k))
    moods = {k: dict(name=n, vec=vec(v, k)) for k, (n, v) in pd.MOODS.items()}
    data = dict(knobs=pd.KNOBS, econ_words=v5.ECON, troop_words=base_data['troop_words'], factions=factions,
                base={k: vec(v, k) for k, v in pd.BASE.items()}, type_groups=pd.TYPE_GROUPS, eras=eras,
                era_turns=pd.ERA_TURNS, ambitions=ambitions, temperaments=temps, traits=traits, hates=hates,
                faiths={f: True for f in faiths}, moods=moods, compose=pd.COMPOSE, caps=pd.CAPS)
    stats = dict(factions=len(factions), types=len(pd.BASE), eras=len(eras), ambitions=len(ambitions),
                 temperaments=len(temps), traits_mapped=len(traits), traits_missing=missing_traits,
                 hated_realms=len(hates), moods=len(moods))
    return data, problems, stats


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--runtime-strat', type=Path, required=True)
    ap.add_argument('--traits', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    a = ap.parse_args()
    if a.output.exists() and any(a.output.iterdir()):
        raise SystemExit('Output folder must be new or empty')
    data, problems, stats = build_data(a.runtime_strat.read_bytes().decode('latin-1'),
                                       a.traits.read_bytes().decode('latin-1'))
    if problems:
        raise SystemExit('\n'.join(problems))
    nut = (HERE / 'reigns6_template.nut').read_text(encoding='utf-8').replace(
        '@@DATA@@', json.dumps(data, ensure_ascii=False, indent=1))
    out = a.output / 'runtime/script/modules/dlva_ai_reigns.nut'
    out.parent.mkdir(parents=True)
    out.write_bytes(nut.encode('utf-8'))
    receipt = {'inputs': {'runtime_strat': sha(a.runtime_strat), 'traits': sha(a.traits),
                          'personality_data_py': sha(HERE / 'personality_data.py'), 'template': sha(HERE / 'reigns6_template.nut')},
               'outputs': {'runtime/script/modules/dlva_ai_reigns.nut': sha(out)}, 'stats': stats,
               'install_to': r'<Medieval II Total War>\script\modules\dlva_ai_reigns.nut (replaces v5)',
               'not_verified': 'Quirrel compile, engine load, event payload names, trait iteration, persona and attitude '
                               'writes, showHistoricEvent arguments, counter persistence, AI behaviour.'}
    (a.output / 'RECEIPT.json').write_text(json.dumps(receipt, indent=1) + '\n')
    print(json.dumps(receipt, indent=1))


if __name__ == '__main__':
    main()
