"""DLVA campaign AI: the tuned base (DLVA's own) and the play-modifier presets, built from the fixed file.

Every preset keeps every label name and every faction's personality (the generator's ladder and the
"v4 type" rules); a preset only moves numbers in them, adds rows, or (for the player rows) adds
entries about the human player. Labels that aren't DLVA personalities (default, catholic, papal_faction,
slave_faction) are left as they are.

python3 -I presets_build.py FIXED.xml MODDIR OUTDIR
"""
import copy
import json
import re
import sys

sys.path.insert(0, '/home/user/twex/src')
from twex.ai import cai, cai_eval  # noqa: E402

D_ALL = ["very_easy", "easy", "medium", "hard", "very_hard", "fair", "extreme", "hell"]
VANILLA = {"default", "catholic", "papal_faction", "slave_faction"}
TAG = '(DLVA TWEX pass 2026-12-20)'


# ---------------------------------------------------------------- reading, with the comments as notes
def notes_of(src, name):
    s = src.index(f'<faction_ai_label name="{name}">')
    e = src.index('</faction_ai_label>', s)
    blk = src[s:e]
    out = {}
    for which, tag in (('defend', 'defend_decisions'), ('invasion', 'invasion_decisions')):
        i = blk.find('<' + tag + '>')
        j = blk.find('</' + tag + '>')
        part = blk[i:j]
        n, last = 0, None
        res = []
        for m in re.finditer(r'<!--(.*?)-->|<decision_entry>|</decision_entry>', part, re.S):
            g = m.group(0)
            if g == '<decision_entry>':
                res.append(last)
                last = None
                n += 1
            elif g == '</decision_entry>':
                pass
            else:
                txt = ' '.join(m.group(1).split())
                if 'SPECIAL CASE EXISTS HERE IN CODE' in txt:
                    continue
                last = txt if last is None else last + ' ' + txt
        out[which] = res
    return out


def label_with_notes(src, lb):
    d = lb.as_dict()
    ns = notes_of(src, lb.name)
    for which in ('defend', 'invasion'):
        for k, e in enumerate(d[which]):
            n = ns[which][k] if k < len(ns[which]) else None
            if n and not e.get('note'):
                e['note'] = n
    return d


# ---------------------------------------------------------------- recognising the generator's rows
def catch(e):
    return not e.get('min') and not e.get('max')


def is_dir(e):
    m = e.get('min', {})
    return (e['attitude'].get('invade') == 'invade_buildup' and 'production_balance' in m
            and 'free_strength_balance' in m and 'target_faction' not in m)


def is_truce(e):
    return e.get('min', {}).get('num_turns_ceasfire') == '0' and e['min'].get('stance') == 'Neutral'


def is_opening(e):
    return not e.get('min') and list(e.get('max', {})) == ['turn_number'] and e['attitude'].get('invade') == 'invade_none'


def is_front(e):
    return list(e.get('min', {})) == ['num_enemies'] and not e.get('max') and e['attitude'].get('invade') == 'invade_none'


def is_peace(e):
    return (e.get('min', {}).get('stance') == 'AtWar' and 'military_balance' in e.get('max', {})
            and e['attitude'].get('want_peace') == 'true')


def is_rebel(e):
    return e.get('min', {}).get('target_faction') == 'slave' and e['attitude'].get('invade') == 'invade_buildup'


def first(lst, pred):
    for i, e in enumerate(lst):
        if pred(e):
            return i
    return None


def safety_end(inv):
    """Index of the first row after the safety stops (alliance, protectorates, papal mission, truce, papacy)."""
    i = first(inv, lambda e: e.get('min', {}).get('stance') == 'AtWar')
    return i if i is not None else 0


def f2(x):
    return f'{x:.2f}'.rstrip('0').rstrip('.') if '.' in f'{x:.2f}' else str(x)


def num(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


# ---------------------------------------------------------------- the changes
def human_rows(lab, table, note):
    """Rows about a human neighbour, one per difficulty, before the label's directed-expansion row."""
    inv = lab['invasion']
    i = first(inv, is_dir)
    if i is None:
        return 0
    base = inv[i]
    pri = int(num(base['attitude'].get('invade_priority'), 400))
    max_en = base.get('max', {}).get('num_enemies', '1')
    rows = []
    for d, edge, kind, add in table:
        rows.append({'min': {'target_human': 'true', 'stance': 'Neutral', 'is_neighbour': 'true',
                             'frontline_balance': f2(edge), 'military_balance': '0.8', 'difficulty': d},
                     'max': {'difficulty': d, 'num_enemies': max_en},
                     'attitude': {'invade': kind, 'invade_priority': str(pri + add)},
                     'note': f'{note} {TAG}'})
    inv[i:i] = rows
    return len(rows)


BASE_HUMAN = [('hard', 1.6, 'invade_start', 0), ('very_hard', 1.35, 'invade_buildup', 100),
              ('fair', 1.25, 'invade_buildup', 150), ('extreme', 1.15, 'invade_buildup', 200),
              ('hell', 1.05, 'invade_buildup', 250)]
HARD_HUMAN = [('medium', 1.6, 'invade_start', 50), ('hard', 1.35, 'invade_buildup', 150),
              ('very_hard', 1.15, 'invade_buildup', 250), ('fair', 1.1, 'invade_buildup', 300),
              ('extreme', 1.0, 'invade_immediate', 350), ('hell', 0.9, 'invade_immediate', 400)]


def priority_shift_vs_human(lab, by, note):
    inv = lab['invasion']
    i = safety_end(inv)
    inv.insert(i, {'min': {'target_human': 'true'}, 'max': {'target_human': 'true'},
                   'attitude': {'invade_priority': str(by), 'continue': 'true'}, 'note': f'{note} {TAG}'})


def no_new_war_on_human(lab):
    inv = lab['invasion']
    i = safety_end(inv)
    inv.insert(i, {'min': {'target_human': 'true', 'stance': 'Neutral'}, 'max': {'target_human': 'true', 'stance': 'Neutral'},
                   'attitude': {'invade': 'invade_none', 'invade_priority': '0', 'can_force_invade': 'false'},
                   'note': f'Safe realm preset: no new war on the human player; wars already begun go on {TAG}'})


def scale_edges(lab, mult, max_enemies_add, prio_mult, peace_mult, truce_add, opening_add):
    inv = lab['invasion']
    for e in inv:
        if is_dir(e) or is_rebel(e):
            fb = num(e['min'].get('frontline_balance'), 1.0)
            e['min']['frontline_balance'] = f2(max(1.05, fb * mult))
            if 'num_enemies' in e.get('max', {}):
                e['max']['num_enemies'] = str(max(0, int(num(e['max']['num_enemies'])) + max_enemies_add))
        if is_front(e):
            e['min']['num_enemies'] = str(max(1, int(num(e['min']['num_enemies'])) + max_enemies_add))
        if is_truce(e):
            e['max']['num_turns_ceasfire'] = str(max(2, int(num(e['max']['num_turns_ceasfire'])) + truce_add))
        if is_opening(e):
            e['max']['turn_number'] = str(max(2, int(num(e['max']['turn_number'])) + opening_add))
        p = e['attitude'].get('invade_priority')
        if p is not None and e['attitude'].get('continue') != 'true' and int(num(p)) > 0:
            e['attitude']['invade_priority'] = str(int(round(num(p) * prio_mult)))
    for lst in ('defend', 'invasion'):
        for e in lab[lst]:
            if is_peace(e):
                e['max']['military_balance'] = f2(min(1.2, num(e['max']['military_balance']) * peace_mult))


HOLY = {'edge': 0.9, 'build_pri': 50, 'cross_pri': 150, 'same_pri': -300, 'buildup': True}  # retuned 2026-12-20 on TWEX 0.8.2


def holy_war(lab, own_rel, rels, note_rel):
    """Other faiths, as ranges of descr_religions.txt (the engine compares target_religion by position there):
    a little more priority on any war against them, and a holy war planned on a smaller edge than the
    label's own expansion, just before that row; fellow believers are attacked less."""
    if not own_rel or own_rel not in rels:
        return 0
    i = rels.index(own_rel)
    ranges = [(rels[0], rels[i - 1])] if i > 0 else []
    if i < len(rels) - 1:
        ranges.append((rels[i + 1], rels[-1]))
    inv = lab['invasion']
    n = 0
    k = first(inv, is_dir)
    if k is not None and HOLY['buildup']:
        d = inv[k]
        edge = num(d['min'].get('frontline_balance'), 1.5)
        pri = int(num(d['attitude'].get('invade_priority'), 400))
        rows = []
        for lo, hi in ranges:
            rows.append({'min': {'target_religion': lo, 'is_neighbour': 'true', 'frontline_balance': f2(max(1.05, edge * HOLY['edge'])),
                                 'military_balance': '1.0', 'production_balance': '1.0'},
                         'max': {'target_religion': hi, 'num_enemies': d.get('max', {}).get('num_enemies', '1')},
                         'attitude': {'invade': 'invade_buildup', 'invade_priority': str(pri + HOLY['build_pri'])},
                         'note': f'Holy wars preset: a neighbour of another faith ({lo} to {hi} in descr_religions.txt), '
                                 f'planned on a smaller edge {TAG}'})
        inv[k:k] = rows
        n += len(rows)
    j = safety_end(inv)
    add = []
    for lo, hi in ranges:
        add.append({'min': {'target_religion': lo}, 'max': {'target_religion': hi},
                    'attitude': {'invade_priority': str(HOLY['cross_pri']), 'pts_desire': '10', 'continue': 'true'},
                    'note': f'Holy wars preset: {note_rel} against other faiths ({lo} to {hi}) {TAG}'})
    add.append({'min': {'target_religion': own_rel}, 'max': {'target_religion': own_rel},
                'attitude': {'invade_priority': str(HOLY['same_pri']), 'continue': 'true'},
                'note': f'Holy wars preset: fellow {own_rel} realms are attacked less {TAG}'})
    inv[j:j] = add
    return n + len(add)


# ---------------------------------------------------------------- the presets
PRESETS = {
    "own": {"name": "DLVA personalities",
            "desc": "The mod's own: every realm keeps its temperament. Rivals press the player harder from Hard up."},
    "relaxed": {"name": "Gentle rivals",
                "desc": "Easier: realms are slower to start wars on you, keep truces longer and make peace sooner."},
    "hardened": {"name": "Iron rivals",
                 "desc": "Harder: neighbours plan wars on you from Medium up, on a smaller edge, and press them."},
    "warring": {"name": "Age of war",
                "desc": "Every realm expands on a smaller edge, keeps one more war going and makes peace later."},
    "peaceful": {"name": "Age of peace",
                 "desc": "Realms need a larger edge to expand, keep fewer wars, hold truces long and settle early."},
    "holy_war": {"name": "Holy wars",
                 "desc": "Faith first: realms are keener to attack other faiths and slower to fight their own."},
    "safe_realm": {"name": "Safe realm",
                   "desc": "A sandbox for building: no realm starts a new war on you. The rest of the world plays on."},
}


def build(fixed_path, strat_label_religion, rels):
    src = open(fixed_path, 'rb').read().decode('latin-1')
    db = cai.read_text(src)
    outs = {}
    for pid in PRESETS:
        text = src
        changed = 0
        stats = {}
        for lb in db.labels:
            if lb.name in VANILLA:
                continue
            lab = label_with_notes(src, lb)
            before = copy.deepcopy(lab)
            if pid in ("own", "warring", "peaceful", "holy_war"):
                stats['human_rows'] = stats.get('human_rows', 0) + human_rows(
                    lab, BASE_HUMAN, 'A human neighbour on this difficulty: plan a war on a smaller edge.')
            if pid == "hardened":
                stats['human_rows'] = stats.get('human_rows', 0) + human_rows(
                    lab, HARD_HUMAN, 'Iron rivals preset: a human neighbour, planned on a smaller edge as difficulty rises.')
                priority_shift_vs_human(lab, 150, 'Iron rivals preset: a human target is worth more.')
                scale_edges(lab, 1.0, 0, 1.0, 1.0, -2, 0)
            if pid == "relaxed":
                priority_shift_vs_human(lab, -250, 'Gentle rivals preset: a human target is worth less.')
                scale_edges(lab, 1.0, 0, 1.0, 1.2, 4, 6)
            if pid == "warring":
                scale_edges(lab, 0.8, 1, 1.15, 0.85, -3, -2)
            if pid == "peaceful":
                scale_edges(lab, 1.3, -1, 0.85, 1.25, 6, 10)
            if pid == "holy_war":
                base = re.sub(r'_(\d{4})$', '', lb.name)
                rel = strat_label_religion.get(lb.name) or strat_label_religion.get(base)
                stats['holy_rows'] = stats.get('holy_rows', 0) + holy_war(lab, rel, rels, 'zeal')
            if pid == "safe_realm":
                no_new_war_on_human(lab)
            if lab != before:
                db2 = cai.read_text(text)
                text = cai.put_label(db2, lab, replace=True)
                changed += 1
        outs[pid] = (text, changed, stats)
    return outs


def label_religions(moddir):
    """label -> religion of the factions that use it (from descr_strat.txt and descr_sm_factions.txt)."""
    sys.path.insert(0, '/home/user/twex/src')
    from twex.mod import Mod
    from twex.sim import data as D
    mod = Mod(moddir)
    strat = mod.strat(mod.default_campaign())
    info = D.parse_sm_factions(mod.find('descr_sm_factions.txt').read_bytes().decode('latin-1'))
    out = {}
    for f in strat.factions:
        fi = info.get(f.name.lower())
        if f.ai_label and fi and fi.religion:
            out.setdefault(f.ai_label, fi.religion)
    rels = D.parse_religions(mod.find('descr_religions.txt').read_bytes().decode('latin-1'))
    used = sorted({fi.religion for fi in info.values() if fi.religion})
    return out, [r for r in rels if r in used]


if __name__ == '__main__':
    fixed, moddir, outdir = sys.argv[1:4]
    import os
    os.makedirs(outdir, exist_ok=True)
    lr, rels = label_religions(moddir)
    res = build(fixed, lr, rels)
    summary = {}
    for pid, (text, changed, stats) in res.items():
        p = os.path.join(outdir, f'{pid}.xml')
        open(p, 'wb').write(text.encode('latin-1'))
        db = cai.read_text(text)
        left = sum(len(cai_eval.shadowed(lb.as_dict())) for lb in db.labels)
        summary[pid] = dict(PRESETS[pid], labels_changed=changed, unreachable=left, **stats)
        print(pid, changed, stats, 'unreachable', left)
    json.dump({'religions': rels, 'label_religion': lr, 'presets': summary}, open(os.path.join(outdir, 'build.json'), 'w'), indent=1)


# ---------------------------------------------------------------- the base, written in place (small diff)
def own_in_place(fixed_path, out_path):
    """DLVA's own file with the human-difficulty rows inserted as text, everything else byte for byte."""
    sys.path.insert(0, '/home/user/tools')
    from cai_pass import span_with_comment, entry_els
    src = open(fixed_path, 'rb').read().decode('latin-1')
    db = cai.read_text(src)
    nl = '\r\n' if '\r\n' in src else '\n'
    ins = []
    n = 0
    for lb in db.labels:
        if lb.name in VANILLA:
            continue
        d = lb.as_dict()
        lab = copy.deepcopy(d)
        added = human_rows(lab, BASE_HUMAN, 'A human neighbour on this difficulty: plan a war on a smaller edge.')
        if not added:
            continue
        i = first(d['invasion'], is_dir)
        el = entry_els(lb, 'invasion')[i]
        s, _e = span_with_comment(src, el)
        ind = re.match(r'[ \t]*', src[src.rfind('\n', 0, el.start) + 1:]).group(0)
        rows = lab['invasion'][i:i + added]
        txt = ''
        for r in rows:
            a = lambda dd: ' '.join(f'{k}="{v}"' for k, v in dd.items())
            txt += (f'{ind}<!-- {r["note"]} -->{nl}{ind}<decision_entry>{nl}'
                    f'{ind}\t<min_entry {a(r["min"])} />{nl}{ind}\t<max_entry {a(r["max"])} />{nl}'
                    f'{ind}\t<faction_attitude {a(r["attitude"])} />{nl}{ind}</decision_entry>{nl}')
        ins.append((s, txt))
        n += added
    out = src
    for s, txt in sorted(ins, reverse=True):
        out = out[:s] + txt + out[s:]
    open(out_path, 'wb').write(out.encode('latin-1'))
    return n, len(ins)
