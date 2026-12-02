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


def build_data(strat_text, traits_text, anc_text=''):
    v5 = load('dlva_build_v5', V5 / 'build_v5.py')
    pd = load('dlva_personality_data', HERE / 'personality_data.py')
    base_data, problems = v5.build_data(strat_text)
    factions = base_data['factions']
    for f, (_, _, key) in v5.strat_factions(strat_text).items():
        if f in factions and key:
            factions[f]['label'] = 'asc_' + key
    for f, info in factions.items():
        if 'label' not in info:
            problems.append('no native ai_label for ' + f)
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
    traits, trait_levels, ancs, tstats = parse_traits_and_ancillaries(pd, traits_text, anc_text, factions, vec)
    faiths = {'catholic', 'orthodox', 'islam', 'heretic', 'pagan', 'spirit', 'sun'}
    hates = {}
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
                era_turns=pd.ERA_TURNS, ambitions=ambitions, temperaments=temps, traits=traits, trait_levels=trait_levels,
                ancs=ancs, hates=hates,
                faiths={f: True for f in faiths}, moods=moods, type_keys=sorted(pd.BASE), type_switch=pd.TYPE_SWITCH, compose=pd.COMPOSE, caps=pd.CAPS)
    stats = dict(factions=len(factions), types=len(pd.BASE), eras=len(eras), ambitions=len(ambitions),
                 temperaments=len(temps), moods=len(moods), **tstats)
    return data, problems, stats


def _vecsum(pd, effects):
    v = {}
    def add(d, w):
        for k, x in d.items():
            v[k] = v.get(k, 0.0) + x * w
    for name, val in effects:
        if name == 'Chivalry':
            add(pd.CHIVALRY_POS if val > 0 else pd.CHIVALRY_NEG, abs(val))
        elif name in pd.EFFECT_KNOBS:
            add(pd.EFFECT_KNOBS[name], val)
    return v


def _relation(pd, name, effects_all, factions):
    kind = None
    rest = ''
    for pre, k in pd.REL_PREFIX:
        if name.startswith(pre):
            kind, rest = k, name[len(pre):]
            break
    targets, faiths, sign = set(), set(), 0
    for e, val in effects_all:
        if e.startswith('Combat_V_Faction_'):
            f = e[len('Combat_V_Faction_'):].lower()
            if f in factions:
                targets.add(f); sign += val
        elif e.startswith('Combat_V_Religion_'):
            faiths.add(e[len('Combat_V_Religion_'):].lower()); sign += val
    if kind and rest:
        targets |= {f for f in pd.ADJ.get(rest.lower(), [rest.lower()] if rest.lower() in factions else []) if f in factions}
    if not kind and (targets or faiths):
        kind = 'contempt' if sign >= 0 else 'fear'
    if kind == 'hate' and not targets and not faiths and rest.lower() in ('catholic', 'orthodox', 'islam', 'heretic', 'pagan'):
        faiths.add(rest.lower())
    if not kind or not (targets or faiths):
        return None
    return dict(kind=kind, targets=sorted(targets), faiths=sorted(faiths))


def _blocks(text, head):
    out = []
    for b in re.split(r'\n(?=' + head + r'\s)', text):
        m = re.match(head + r'\s+(\S+)', b)
        if m:
            out.append((m.group(1), b))
    return out


SKIP_TRAITS = re.compile(r'^(TurnsAlive|Factionleader|Factionheir|Exheir|PresentAtGameStart|Path_|LoyaltyStarter|ReligionStarter|'
                         r'TurnsCampaigning|CharacterCampaigns|TIFReset|Turnsaway|Turnshome|Away|SB|Healing|Not_Retired|Locked)')


def parse_traits_and_ancillaries(pd, traits_text, anc_text, factions, vec):
    traits, trait_levels = {}, {}
    n_family = n_rel = 0
    for name, b in _blocks(traits_text, 'Trait'):
        c = re.search(r'^\s*Characters\s+(.+)$', b, re.M)
        if not c or 'family' not in c.group(1) or SKIP_TRAITS.match(name):
            continue
        n_family += 1
        levels = []
        for lb in re.split(r'\n\s*(?=Level\s)', b)[1:]:
            ln = re.match(r'Level\s+(\S+)', lb).group(1)
            eff = [(m.group(1), float(m.group(2))) for m in re.finditer(r'^\s*Effect\s+(\w+)\s+(-?[\d.]+)', lb, re.M)]
            levels.append((ln, eff))
        if not levels:
            continue
        flavour = pd.TRAITS.get(name, {})
        vs, strengths, alleff = [], [], []
        for i, (ln, eff) in enumerate(levels):
            v = _vecsum(pd, eff)
            for k, x in flavour.items():
                v[k] = v.get(k, 0.0) + x * (i + 1)
            vs.append({k: round(x, 3) for k, x in v.items() if abs(x) >= 0.005})
            comb = [abs(x) for e, x in eff if e.startswith('Combat_V_')]
            strengths.append(max(comb) if comb else float(i + 1))
            alleff += eff
            trait_levels[ln] = [name, i]
        rel = _relation(pd, name, alleff, factions)
        if rel:
            rel['s'] = strengths; n_rel += 1
        traits[name] = dict(v=[vec(x, name) for x in vs], rel=rel)
    ancs, n_anc_rel = {}, 0
    for name, b in _blocks(anc_text, 'Ancillary'):
        eff = [(m.group(1), float(m.group(2))) for m in re.finditer(r'^\s*Effect\s+(\w+)\s+(-?[\d.]+)', b, re.M)]
        ty = re.search(r'^\s*Type\s+(\S+)', b, re.M)
        v = _vecsum(pd, eff)
        for k, x in pd.ANC_TYPES.get(ty.group(1) if ty else '', {}).items():
            v[k] = v.get(k, 0.0) + x
        v = {k: round(x, 3) for k, x in v.items() if abs(x) >= 0.005}
        rel = _relation(pd, name, eff, factions)
        if not v and not rel:
            continue
        if rel:
            rel['s'] = [max([abs(x) for e, x in eff if e.startswith('Combat_V_')] or [1.0])]; n_anc_rel += 1
        ancs[name] = dict(v=vec(v, name), rel=rel)
    unknown_flavour = sorted(set(pd.TRAITS) - set(traits))
    kinds = {}
    for t in traits.values():
        if t['rel']:
            kinds[t['rel']['kind']] = kinds.get(t['rel']['kind'], 0) + 1
    realms = sorted({f for t in list(traits.values()) + list(ancs.values()) if t['rel'] for f in t['rel']['targets']})
    stats = dict(leader_traits=len(traits), trait_levels=len(trait_levels), relationship_traits=n_rel, relationship_kinds=kinds,
                 realms_named=len(realms), ancillaries=len(ancs), ancillary_relationships=n_anc_rel, flavour_not_found=unknown_flavour)
    return traits, trait_levels, ancs, stats


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--runtime-strat', type=Path, required=True)
    ap.add_argument('--traits', type=Path, required=True)
    ap.add_argument('--ancillaries', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    a = ap.parse_args()
    if a.output.exists() and any(a.output.iterdir()):
        raise SystemExit('Output folder must be new or empty')
    data, problems, stats = build_data(a.runtime_strat.read_bytes().decode('latin-1'),
                                       a.traits.read_bytes().decode('latin-1'),
                                       a.ancillaries.read_bytes().decode('latin-1'))
    if problems:
        raise SystemExit('\n'.join(problems))
    nut = (HERE / 'reigns6_template.nut').read_text(encoding='utf-8').replace(
        '@@DATA@@', json.dumps(data, ensure_ascii=False, indent=1))
    out = a.output / 'runtime/script/modules/dlva_ai_reigns.nut'
    out.parent.mkdir(parents=True)
    out.write_bytes(nut.encode('utf-8'))
    receipt = {'inputs': {'runtime_strat': sha(a.runtime_strat), 'traits': sha(a.traits), 'ancillaries': sha(a.ancillaries),
                          'personality_data_py': sha(HERE / 'personality_data.py'), 'template': sha(HERE / 'reigns6_template.nut')},
               'outputs': {'runtime/script/modules/dlva_ai_reigns.nut': sha(out)}, 'stats': stats,
               'install_to': r'<Medieval II Total War>\script\modules\dlva_ai_reigns.nut (replaces v5)',
               'not_verified': 'Quirrel compile, engine load, event payload names, trait iteration, persona and attitude '
                               'writes, showHistoricEvent arguments, counter persistence, AI behaviour.'}
    (a.output / 'RECEIPT.json').write_text(json.dumps(receipt, indent=1) + '\n')
    print(json.dumps(receipt, indent=1))


if __name__ == '__main__':
    main()
