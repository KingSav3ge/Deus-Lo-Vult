#!/usr/bin/env python3
"""Point each wave-2 realm's descr_strat ai_label at its generic behaviour-type label (v7.3).

Only the 'ai_label' line inside the named factions changes; everything else is preserved byte for byte.
The asc_type_<type> labels are already in the installed AI database (added in v6.2/v7).

    python -I -B apply_wave2_labels.py --strat <live descr_strat.txt> --db <live descr_campaign_ai_db_ex.xml> --output <out.txt>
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
    a = ap.parse_args()
    design = {k: v for k, v in json.loads((HERE / 'design-wave2.json').read_text(encoding='utf-8')).items() if not k.startswith('_')}
    labels = set(re.findall(r'<faction_ai_label name="([^"]+)"', a.db.read_bytes().decode('latin-1')))
    text = a.strat.read_bytes().decode('latin-1')
    heads = list(HEAD.finditer(text))
    out, pos, changes = [], 0, {}
    for i, m in enumerate(heads):
        f = m.group(1)
        if f not in design:
            continue
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        lab = LABEL.search(text, m.end(), end)
        if lab is None:
            raise SystemExit('no ai_label line for ' + f)
        want = 'asc_type_' + design[f]['type']
        if want not in labels:
            raise SystemExit('the AI database has no label ' + want)
        out.append(text[pos:lab.start(2)] + want)
        pos = lab.end(2)
        changes[f] = (lab.group(2), want)
    out.append(text[pos:])
    missing = sorted(set(design) - set(changes))
    if missing:
        raise SystemExit('not in descr_strat: ' + ', '.join(missing))
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_bytes(''.join(out).encode('latin-1'))
    print(json.dumps({'changed': len(changes), 'changes': changes}, indent=1))


if __name__ == '__main__':
    main()
