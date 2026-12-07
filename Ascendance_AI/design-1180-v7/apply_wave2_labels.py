#!/usr/bin/env python3
"""Point each designed realm's descr_strat ai_label at its generic behaviour-type label (v7.3; --design in v7.4).

Only the 'ai_label' line inside the named factions changes; everything else is preserved byte for byte.
The asc_type_<type> labels are already in the installed AI database (added in v6.2/v7).

    python -I -B apply_wave2_labels.py --strat <live descr_strat.txt> --db <live descr_campaign_ai_db_ex.xml> --output <out.txt>
        [--design design-wave2.json] [--design design-batch3.json] [--optional design-batch4.json]

With no --design it applies design-wave2.json. Each --design is a file name in this folder or a path.
An --optional design is applied only to its factions that are in descr_strat; absent ones are listed as skipped.
A design entry with "keep_label": true (batch 6) keeps its own label, which must be in the AI database.
"""
import argparse, json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
HEAD = re.compile(r'(?m)^faction[ \t]+([A-Za-z0-9_]+)')
LABEL = re.compile(r'(?m)^(ai_label[ \t]+)(\S+)')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--strat', type=Path, required=True)
    ap.add_argument('--db', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--design', action='append', default=None)
    ap.add_argument('--optional', action='append', default=[])
    a = ap.parse_args()
    design, optional = {}, set()
    for d, opt in [(x, False) for x in (a.design or (['design-wave2.json'] if not a.optional else []))] + [(x, True) for x in a.optional]:
        dp = Path(d) if Path(d).is_absolute() or Path(d).exists() else HERE / d
        for k, v in json.loads(dp.read_text(encoding='utf-8')).items():
            if k.startswith('_'):
                continue
            if k in design:
                raise SystemExit('%s is designed twice' % k)
            design[k] = v
            if opt:
                optional.add(k)
    labels = set(re.findall(r'<faction_ai_label name="([^"]+)"', a.db.read_bytes().decode('latin-1')))
    text = a.strat.read_bytes().decode('latin-1')
    heads = list(HEAD.finditer(text))
    out, pos, changes, kept = [], 0, {}, {}
    for i, m in enumerate(heads):
        f = m.group(1)
        if f not in design:
            continue
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        lab = LABEL.search(text, m.end(), end)
        if lab is None:
            raise SystemExit('no ai_label line for ' + f)
        if design[f].get('keep_label'):   # batch 6: keep the faction's own database label (Codex's asc_dlva_<faction>)
            if lab.group(2) not in labels:
                raise SystemExit('%s keeps ai_label %s, which the AI database does not have' % (f, lab.group(2)))
            kept[f] = lab.group(2)
            continue
        want = 'asc_type_' + design[f]['type']
        if want not in labels:
            raise SystemExit('the AI database has no label ' + want)
        out.append(text[pos:lab.start(2)] + want)
        pos = lab.end(2)
        changes[f] = (lab.group(2), want)
    out.append(text[pos:])
    skipped = sorted((set(design) - set(changes) - set(kept)) & optional)
    missing = sorted(set(design) - set(changes) - set(kept) - optional)
    if missing:
        raise SystemExit('not in descr_strat: ' + ', '.join(missing))
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_bytes(''.join(out).encode('latin-1'))
    print(json.dumps({'changed': len(changes), 'changes': changes, 'kept': kept, 'skipped_absent': skipped}, indent=1))


if __name__ == '__main__':
    main()
