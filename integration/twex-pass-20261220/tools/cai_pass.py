"""DLVA campaign AI pass (2026-12-20), built on TWEX 0.8's reader and evaluator.

fix  : take out decision entries the engine can never reach (an earlier entry covers every situation
       they cover and stops the list). Where the hidden entry has the same conditions as the one hiding
       it and both say invade_none (a 'partner' rule hidden by the 'papacy' safety rule), the hidden
       entry's extra attitude (want_ally, pts_alliance) is merged into the earlier one first.
tune : see TUNE below.

Edits are made on the text, entry by entry (with the comment line above each entry), so the rest of
the file keeps its bytes. Usage: python3 -I cai_pass.py fix|tune IN OUT REPORT.json
"""
import json
import re
import sys

sys.path.insert(0, '/home/user/twex/src')
from twex.ai import cai, cai_eval  # noqa: E402

TAG = {'defend': 'defend_decisions', 'invasion': 'invasion_decisions'}


def entry_els(lb, which):
    return lb.el.find(TAG[which]).findall('decision_entry')


def span_with_comment(src, el):
    """From the start of the comment line(s) just above the entry to the end of the entry's line."""
    s = src.rfind('\n', 0, el.start) + 1
    # walk back over whitespace-only lines and a single preceding comment block
    before = src[:s]
    m = re.search(r'(\n[ \t]*<!--(?:(?!-->).)*-->[ \t]*\r?\n)$', before, re.S)
    if m and '<decision_entry>' not in m.group(1) and '</decision_entry>' not in m.group(1):
        s = m.start(1) + 1
    e = src.find('\n', el.end)
    e = len(src) if e < 0 else e + 1
    return s, e


def same_conditions(a, b):
    return (a.get('min') or {}) == (b.get('min') or {}) and (a.get('max') or {}) == (b.get('max') or {})


def fix(src):
    db = cai.read_text(src)
    cuts, merges, report = [], [], []
    for lb in db.labels:
        d = lb.as_dict()
        sh = cai_eval.shadowed(d)
        if not sh:
            continue
        rec = {'label': lb.name, 'removed': [], 'merged': []}
        for which, hidden, by in sh:
            hd, bd = d[which][hidden - 1], d[which][by - 1]
            els = entry_els(lb, which)
            if (same_conditions(hd, bd) and hd['attitude'].get('invade') == 'invade_none'
                    and bd['attitude'].get('invade') == 'invade_none'):
                extra = {k: v for k, v in hd['attitude'].items() if k not in bd['attitude']}
                if extra:
                    fa = els[by - 1].find('faction_attitude')
                    merges.append((fa, extra))
                    rec['merged'].append({'list': which, 'into': by, 'from': hidden, 'attitude': extra})
            cuts.append(span_with_comment(src, els[hidden - 1]))
            rec['removed'].append({'list': which, 'entry': hidden, 'hidden_by': by,
                                   'invade': hd['attitude'].get('invade'),
                                   'priority': hd['attitude'].get('invade_priority')})
        report.append(rec)
    edits = [(s, e, '') for s, e in cuts]
    for fa, extra in merges:
        # insert the extra attributes just after the tag name, keeping the rest of the element as written
        pos = fa.start + len('<faction_attitude')
        edits.append((pos, pos, ' ' + ' '.join(f'{k}="{v}"' for k, v in extra.items())))
    out = src
    for s, e, t in sorted(edits, key=lambda x: (x[0], x[1]), reverse=True):
        out = out[:s] + t + out[e:]
    return out, report


def check_same(src_a, src_b, allowed_labels=()):
    """Every label decides the same in every surveyed situation (merged labels may differ in want_ally)."""
    a, b = cai.read_text(src_a), cai.read_text(src_b)
    assert a.names() == b.names(), 'label list changed'
    diffs = {}
    for la in a.labels:
        lb = b.label(la.name)
        r = cai_eval.compare(la.as_dict(), lb.as_dict())
        n = r.get('different', r.get('differ', 0)) if isinstance(r, dict) else 0
        if n:
            diffs[la.name] = r
    return diffs


if __name__ == '__main__':
    mode, inp, outp, rep = sys.argv[1:5]
    src = open(inp, 'rb').read().decode('latin-1')
    if mode == 'fix':
        out, report = fix(src)
    else:
        raise SystemExit('unknown mode')
    open(outp, 'wb').write(out.encode('latin-1'))
    left = sum(len(cai_eval.shadowed(lb.as_dict())) for lb in cai.read_text(out).labels)
    json.dump({'mode': mode, 'labels_changed': len(report), 'entries_removed': sum(len(r['removed']) for r in report),
               'merged': sum(len(r['merged']) for r in report), 'unreachable_left': left, 'labels': report},
              open(rep, 'w'), indent=1)
    print(mode, len(report), 'labels;', sum(len(r['removed']) for r in report), 'removed;',
          sum(len(r['merged']) for r in report), 'merged; unreachable left:', left)
