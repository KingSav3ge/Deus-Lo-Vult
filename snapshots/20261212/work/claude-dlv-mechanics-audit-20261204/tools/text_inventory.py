"""Inventory of in-game text keys added by the Claude aging/careers/mechanics thread, with live text.
Compares each install's before/after files, keeps the keys still present on live, writes TSVs.
  python text_inventory.py <out dir>"""
import sys, os, re, csv
LIVE = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data"
W = r"C:\Users\ian_c\Documents\DLVA\work"; A = r"D:\DLVA-archive\work-2026-12-superseded"
VNV_PAIRS = [  # (system, before VnVs, after VnVs)
    ('aging', A + r"\claude-aging-retirement-20261203\backup-20261202-210137\text\export_VnVs.txt", A + r"\claude-aging-retirement-20261203\stage\text\export_VnVs.txt"),
    ('aging follow-ups', W + r"\claude-aging-followups-20261203\backup-20261204-135038\text\export_VnVs.txt", W + r"\claude-aging-followups-20261203\stage-both\text\export_VnVs.txt"),
    ('careers v2', W + r"\claude-careers-v2-20261204\backup-20261204-174807\text\export_VnVs.txt", W + r"\claude-careers-v2-20261204\stage\text\export_VnVs.txt"),
]
ANC_PAIRS = [
    ('regalia (traits stage)', A + r"\claude-dlv-mechanics-audit-20261204\backup-traits-20261204-184137\text\export_ancillaries.txt", A + r"\claude-dlv-mechanics-audit-20261204\stage-traits\text\export_ancillaries.txt"),
    ('hansa kontors', A + r"\claude-dlv-mechanics-audit-20261204\backup-hansa-20261204-192402\text\export_ancillaries.txt", A + r"\claude-dlv-mechanics-audit-20261204\stage-hansa\text\export_ancillaries.txt"),
    ('royal banners', W + r"\claude-dlv-mechanics-audit-20261204\backup-banners-20261204-221443\text\export_ancillaries.txt", A + r"\claude-dlv-mechanics-audit-20261204\stage-banners\text\export_ancillaries.txt"),
    ('hansa charter', W + r"\claude-dlv-mechanics-audit-20261204\backup-hansafix-20261204-232014\text\export_ancillaries.txt", A + r"\claude-dlv-mechanics-audit-20261204\stage-hansafix\text\export_ancillaries.txt"),
]
EVENTS = ['royal_hunt', 'royal_tournament', 'trade_fair', 'royal_banquet', 'royal_justice', 'holy_council', 'gambler', 'dungeon', 'mercenary_trader']

def keys(p):
    s = open(p, 'rb').read()[2:].decode('utf-16-le')
    return {m.group(1): m.group(2).strip() for m in re.finditer(r'(?m)^\{([^}]+)\}([^\r\n]*)', s)}

def main(out):
    os.makedirs(out, exist_ok=True)
    rows = []
    for fname, pairs in (('export_VnVs.txt', VNV_PAIRS), ('export_ancillaries.txt', ANC_PAIRS)):
        live = keys(os.path.join(LIVE, 'text', 'english', fname)); seen = set()
        for sysn, b, a in pairs:
            kb, ka = keys(b), keys(a)
            for k in ka:
                if k in seen or k not in live: continue
                if k not in kb or kb[k] != ka[k]:
                    seen.add(k); rows.append((sysn, fname, k, 'new' if k not in kb else 'rewritten', live[k]))
    he = keys(os.path.join(LIVE, 'text', 'english', 'historic_events.txt'))
    for k, v in he.items():
        if any(k.lower().startswith(e) for e in EVENTS):
            rows.append(('court events (DLV text reused)', 'historic_events.txt', k, 'existing DLV', v))
    with open(os.path.join(out, 'TEXT-KEYS.tsv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t'); w.writerow(['system', 'file', 'key', 'state', 'live_text', 'new_text'])
        for r in rows: w.writerow(list(r) + [''])
    from collections import Counter
    print(len(rows), Counter((r[0], r[1]) for r in rows))

if __name__ == '__main__':
    main(sys.argv[1])

def effects():
    """Map level/ancillary name -> actual effects on live, so effects text can be checked against them."""
    m = {}
    c = open(os.path.join(LIVE, 'export_descr_character_traits.txt'), 'rb').read().decode('latin-1')
    for b in re.finditer(r'(?ms)^\s*Level\s+(\S+)(.*?)(?=^\s*Level\s|^\s*Trait\s|^\s*Trigger\s|\Z)', c):
        m[b.group(1)] = '; '.join('%s %s' % e for e in re.findall(r'(?m)^\s*Effect\s+(\S+)\s+(-?\d+)', b.group(2)))
    a = open(os.path.join(LIVE, 'export_descr_ancillaries.txt'), 'rb').read().decode('latin-1')
    for b in re.finditer(r'(?ms)^Ancillary\s+(\S+)(.*?)(?=^Ancillary\s|^Trigger\s|\Z)', a):
        ed = re.search(r'EffectsDescription\s+(\S+)', b.group(2))
        eff = '; '.join('%s %s' % e for e in re.findall(r'(?m)^\s*Effect\s+(\S+)\s+(-?\d+)', b.group(2)))
        m[b.group(1)] = eff
        if ed: m[ed.group(1)] = eff
    return m

if __name__ == '__main__' and len(sys.argv) > 2:
    E = effects(); p = os.path.join(sys.argv[1], 'TEXT-KEYS.tsv')
    R = list(csv.reader(open(p, encoding='utf-8'), delimiter='\t'))
    R[0].insert(4, 'actual_effects')
    for r in R[1:]:
        k = r[2]; base = re.sub(r'_(effects_desc|desc|gain_desc|lose_desc)$', '', k)
        r.insert(4, E.get(k, E.get(base, '')) if k.endswith('effects_desc') else '')
    csv.writer(open(p, 'w', encoding='utf-8', newline=''), delimiter='\t').writerows(R)
    print('effects column filled:', sum(1 for r in R[1:] if r[4]))
