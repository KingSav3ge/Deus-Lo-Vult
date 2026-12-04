#!/usr/bin/env python3
"""Set each faction's descr_strat economic/military AI pair from the personality design.

Only the 'faction <id>, <economic> <military>' header line changes; everything
else in the file is preserved byte for byte. Writes to a separate output path.

    python tools/apply_native_ai_types.py --strat <descr_strat.txt> --output <out.txt>
"""
import argparse, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ECON = {'balanced', 'religious', 'trader', 'comfortable', 'bureaucrat', 'craftsman', 'sailor', 'fortified'}
MIL = {'smith', 'mao', 'genghis', 'stalin', 'napoleon', 'henry', 'caesar'}
HEADER = re.compile(r'(?m)^(faction[ \t]+)([A-Za-z0-9_]+)(,[ \t]*)([a-z]+)([ \t]+)([a-z]+)')
LABEL = re.compile(r'(?m)^ai_label[ \t]+(\S+)')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--strat', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--design', type=Path, default=ROOT / 'Ascendance_AI/design-1180-v2/design.json')
    a = ap.parse_args()
    design = {k: v['native_ai'] for k, v in json.loads(a.design.read_text(encoding='utf-8')).items() if not k.startswith('_')}
    raw = a.strat.read_bytes()
    text = raw.decode('latin-1')
    heads = list(HEADER.finditer(text))
    out, pos, report = [], 0, {}
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        label = LABEL.search(text, m.end(), end)
        key = label.group(1)[4:] if label and label.group(1).startswith('asc_') else None
        if key in design:
            econ, mil = design[key].split()
            assert econ in ECON and mil in MIL, design[key]
            out.append(text[pos:m.start(4)] + econ + m.group(5) + mil)
            pos = m.end()
            report[m.group(2)] = (m.group(4) + ' ' + m.group(6), design[key])
    out.append(text[pos:])
    result = ''.join(out).encode('latin-1')
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_bytes(result)
    changed = {f: v for f, v in report.items() if v[0] != v[1]}
    print(json.dumps({'matched': len(report), 'changed': len(changed), 'changes': changed}, indent=1))


if __name__ == '__main__':
    main()
