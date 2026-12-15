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
    # v7.4: a realm folded into another (FOLDED_INTO, e.g. Leon into Castile in factions batch 4) may be gone from
    # descr_strat altogether; that is a note, not a problem. Its rivals and partners are rebuilt from the live labels below.
    FOLDED_INTO = {'leon': 'castile'}
    early_notes = []
    for pr in list(problems):
        m = re.match(r'not in installed descr_strat: (\w+)$', pr)
        if m and m.group(1) in FOLDED_INTO:
            problems.remove(pr)
            early_notes.append('%s is not in descr_strat (folded into %s); no entry' % (m.group(1), FOLDED_INTO[m.group(1)]))
    # v7.2: factions added to descr_strat after the source build (wave-2 realms) borrow an existing
    # asc_ label. They inherit that profile's behaviour type, betrayal tag, rivals and partners, and keep
    # their own header pair, so the living-personality layers run for them too.
    v5 = load_shimmed('dlva_build_v5', HERE.parent / 'design-1180-v5/build_v5.py')
    rt = v5.strat_factions(a.runtime_strat.read_bytes().decode('latin-1'))
    profiles = json.loads((shim / 'personalities-v2.json').read_text(encoding='utf-8'))
    types = json.loads((shim / 'type-assignments.json').read_text(encoding='utf-8'))['types']
    fam_type = {k: t for t, ks in types.items() for k in ks}
    key_to_factions = {}
    for f, (_, _, key) in rt.items():
        if key:
            key_to_factions.setdefault(key, []).append(f)
    inherited = {}
    # batch 6: designed factions that keep their own database label (keep_label) need no asc_ profile to inherit
    keep = {}
    if (HERE / 'design-batch6.json').exists():
        keep = {k: v for k, v in json.loads((HERE / 'design-batch6.json').read_text(encoding='utf-8')).items()
                if not k.startswith('_') and v.get('keep_label')}
    for f, (econ, mil, key) in sorted(rt.items()):
        if f in data['factions'] or f in ('slave', 'independents'):
            continue
        if f in keep and key:
            data['factions'][f] = dict(type=keep[f]['type'], tag='neutral', econ=econ, mil=mil, label='asc_' + key,
                                       partners=[], rivals=[])
            continue
        if key and key.startswith('type_'):
            data['factions'][f] = dict(type=key[5:], tag='neutral', econ=econ, mil=mil, label='asc_' + key, partners=[], rivals=[])
            continue
        if not key or key not in profiles:
            problems.append('new faction %s has no usable asc_ label (%s)' % (f, key))
            continue
        p = profiles[key]
        donor = next((x for x in key_to_factions[key] if x in data['factions']), None)
        tag = data['factions'][donor]['tag'] if donor else 'neutral'

        def names(keys, me=f):
            return sorted({x for k in keys for x in key_to_factions.get(k, [])} - {me})
        data['factions'][f] = dict(type=fam_type[p['family']], tag=tag, econ=econ, mil=mil, label='asc_' + key,
                                   partners=names(p.get('partners', [])), rivals=names(p.get('rivals', [])),
                                   inherited_from=key)
        inherited[f] = key
    # rivals and partners name every live faction that carries the rival or partner profile's label
    for f, info in data['factions'].items():
        key = info.get('inherited_from') or rt.get(f, (None, None, None))[2]
        if key in profiles:
            p = profiles[key]
            info['partners'] = sorted({x for k in p.get('partners', []) for x in key_to_factions.get(k, [])} - {f})
            info['rivals'] = sorted({x for k in p.get('rivals', []) for x in key_to_factions.get(k, [])} - {f})
    # v7.3: the wave-2 realms get their own type, rivals and partners (design-wave2.json) and the
    # generic asc_type_<type> label (descr_strat ai_label set by apply_wave2_labels.py).
    # v7.4: the batch-3 realms the same way (design-batch3.json), and the batch-4 realms (design-batch4.json),
    # which are optional: a batch-4 faction not yet in descr_strat is skipped, and so is a batch-4 rival or
    # partner that is not there yet, each with a note.
    w2, wave, notes = {}, {}, list(early_notes)
    OPTIONAL = {'batch4', 'batch5', 'batch6'}
    for fn, tag in (('design-wave2.json', 'wave2'), ('design-batch3.json', 'batch3'), ('design-batch4.json', 'batch4'),
                    ('design-batch5.json', 'batch5'), ('design-batch6.json', 'batch6')):
        if not (HERE / fn).exists():
            continue
        for k, v in json.loads((HERE / fn).read_text(encoding='utf-8')).items():
            if k.startswith('_'):
                continue
            if k in w2:
                problems.append('%s is designed in both %s and %s' % (k, wave[k], tag))
            if tag in OPTIONAL and k not in data['factions']:
                notes.append('%s: %s is not in descr_strat yet; skipped' % (tag, k))
                continue
            v = dict(v)
            if tag in OPTIONAL:
                for kind in ('rivals', 'partners'):
                    gone = [x for x in v[kind] if x not in data['factions']]
                    if gone:
                        notes.append('%s: %s %s %s not in descr_strat yet; dropped' % (tag, k, kind, ', '.join(gone)))
                    v[kind] = [x for x in v[kind] if x in data['factions']]
            w2[k] = v
            wave[k] = tag
    bt = load('dlva_behaviour_types', HERE.parent / 'design-1180-v4/behaviour_types.py')
    for f, spec in w2.items():
        if f not in data['factions']:
            problems.append('design-%s names %s, which is not in descr_strat' % (wave[f], f))
            continue
        live_label = rt[f][2]
        want = live_label if spec.get('keep_label') and live_label else 'type_' + spec['type']
        if spec['type'] not in bt.TYPES:
            problems.append('%s: unknown behaviour type %s' % (f, spec['type']))
            continue
        if live_label != want:
            problems.append('%s: descr_strat ai_label is asc_%s, expected asc_%s (run apply_wave2_labels.py)' % (f, live_label, want))
        for x in spec['rivals'] + spec['partners']:
            if x not in data['factions']:
                problems.append('%s names unknown faction %s' % (f, x))
        info = data['factions'][f]
        info.update(type=spec['type'], tag=bt.TYPES[spec['type']][1], label='asc_' + want,
                    rivals=sorted(spec['rivals']), partners=sorted(spec['partners']), inherited_from=None, design=wave[f])
    # rivalry and partnership run both ways: an older faction named by a wave-2 realm names it back
    for f, spec in w2.items():
        for kind in ('rivals', 'partners'):
            for x in spec[kind]:
                if x in data['factions'] and f not in data['factions'][x][kind]:
                    data['factions'][x][kind] = sorted(data['factions'][x][kind] + [f])
    # v7.4: a faction folded into another (SUCCESSOR, e.g. Leon into Castile) that has no settlement and no
    # character in descr_strat is redirected to its successor in other realms' rivals and partners (dropped where the
    # successor is the realm itself). Other landless factions are dormant realms that wake or spawn later (Mexica,
    # Bulgaria, Moscow ...); they keep their place, and the script skips them while they are dead.
    SUCCESSOR = FOLDED_INTO
    landless = set()
    for block in re.split(r'(?m)^faction[ \t]+', a.runtime_strat.read_bytes().decode('latin-1'))[1:]:
        nm = re.match(r'[A-Za-z0-9_]+', block).group(0)
        body = block.split('\n', 1)[1] if '\n' in block else ''
        if nm not in ('slave', 'independents') and not re.search(r'(?m)^[ \t]*(settlement|character)\b', body):
            landless.add(nm)
    folded = {x: y for x, y in SUCCESSOR.items() if x in landless and y in data['factions'] and y not in landless}
    for f, info in data['factions'].items():
        for kind in ('rivals', 'partners'):
            out = []
            for x in info[kind]:
                if x in folded:
                    y = folded[x]
                    notes.append('%s: %s %s has folded into %s; %s' % (f, kind, x, y, 'dropped (self)' if y == f else 'redirected'))
                    x = None if y == f else y
                if x and x not in out:
                    out.append(x)
            info[kind] = sorted(out)
    stats['folded'] = folded
    stats['landless'] = sorted(landless)
    stats['notes'] = notes
    stats['designs'] = {t: sorted(k for k in w2 if wave[k] == t) for t in sorted(set(wave.values()))}
    cult = cultures(a.sm_factions.read_bytes().decode('latin-1'))
    nohorse = []
    for f, info in data['factions'].items():
        if f not in cult:
            problems.append('no culture for ' + f)
        elif cult[f] in NO_HORSE_CULTURES and not (f in w2 and w2[f].get('horses') is True):   # v7.4: "horses": true overrides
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
        '@@DATA@@', json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True))  # v7.4: byte-deterministic
    out = a.output / 'runtime/script/modules/dlva_ai_reigns.nut'
    out.parent.mkdir(parents=True)
    out.write_bytes(nut.encode('utf-8'))
    stats["nohorse_factions"] = sorted(nohorse)
    stats["inherited_factions"] = inherited
    receipt = {'inputs': {'runtime_strat': sha(a.runtime_strat), 'traits': sha(a.traits), 'ancillaries': sha(a.ancillaries),
                          'sm_factions': sha(a.sm_factions), 'v7_personalities': sha(a.v7 / 'personalities-v7.json'),
                          'personality_data_py': sha(V6 / 'personality_data.py'), 'template': sha(HERE / 'reigns7_template.nut'),
                          'design_wave2': sha(HERE / 'design-wave2.json'), 'design_batch3': sha(HERE / 'design-batch3.json'),
                          'design_batch4': sha(HERE / 'design-batch4.json'),
                          'design_batch5': sha(HERE / 'design-batch5.json'),
                          'design_batch6': sha(HERE / 'design-batch6.json') if (HERE / 'design-batch6.json').exists() else None},
               'outputs': {'runtime/script/modules/dlva_ai_reigns.nut': sha(out)}, 'stats': stats,
               'install_to': r'<Medieval II Total War>\script\modules\dlva_ai_reigns.nut (replaces v7.3)',
               'not_verified': 'Quirrel compile, engine load, hasSeaAccess, and everything listed for v6.2.'}
    (a.output / 'RECEIPT.json').write_text(json.dumps(receipt, indent=1) + '\n')
    print(json.dumps({'outputs': receipt['outputs'], 'nohorse': len(nohorse), 'factions': stats['factions'],
                      'data_factions': len(data['factions']), 'designs': {k: len(v) for k, v in stats['designs'].items()},
                      'folded': folded, 'notes': notes}, indent=1))


if __name__ == '__main__':
    main()
