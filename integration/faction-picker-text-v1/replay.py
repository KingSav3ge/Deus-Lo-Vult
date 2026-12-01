"""Add missing faction-picker text rows to a DLVA text directory.

Forward: reads text/expanded.txt and text/campaign_descriptions.txt under
--text-dir, appends only rows whose key is absent, and writes the two results
into --output-new (a directory that must not exist). Existing rows are never
changed. Inverse (--inverse): removes exactly the rows this packet would add,
and only when they form the file's tail in the same order.

Rows:
  expanded.txt               {ID_STRENGTH} {ID_WEAKNESS} {ID_UNIT}
  campaign_descriptions.txt  {IMPERIAL_CAMPAIGN_ID_TITLE} {IMPERIAL_CAMPAIGN_ID_DESCR}
ID is the uppercase native faction id of every playable faction in the scene.
"""
import argparse, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..'))
DESCRIPTIONS = os.path.join(REPO, 'campaigns/research/1180-playable-descriptions-20261113/v3/DESCRIPTIONS-V3.json')
STANDARD = os.path.join(REPO, 'config/faction-native-standard-v2.json')
DISPLAY = os.path.join(REPO, 'config/faction-display-names.json')
PICKER = os.path.join(HERE, 'picker-text.json')
BOM = b'\xff\xfe'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def load_json(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def decode(b, name):
    if not b.startswith(BOM):
        raise SystemExit('%s: expected UTF-16LE with BOM' % name)
    return b[2:].decode('utf-16-le')


def encode(t):
    return BOM + t.encode('utf-16-le')


def present_keys(text):
    return {m.group(1).lower() for m in re.finditer(r'^\{([^}]+)\}', text, re.M)}


def playable(scene_path):
    with open(scene_path, 'rb') as f:
        t = f.read().decode('latin-1')
    t = '\n'.join(l.split(';', 1)[0] for l in t.splitlines())
    m = re.search(r'^\s*playable\s*\n(.*?)^\s*end', t, re.M | re.S)
    if not m:
        raise SystemExit('no playable block in scene')
    return m.group(1).split()


def clean(s):
    s = s.replace('\r', '')
    if '{' in s or '}' in s:
        raise SystemExit('brace in text: %r' % s[:60])
    s.encode('ascii')
    return s


def wanted_rows(ids):
    picker = load_json(PICKER)['factions']
    mapping = load_json(STANDARD)['mapping']
    inverse = {v: k for k, v in mapping.items()}
    desc = {r['actor_id']: r for r in load_json(DESCRIPTIONS)['descriptions']}
    disp = {a['canonical_id']: a for a in load_json(DISPLAY)['actors']}
    exp, cd = [], []
    for fid in ids:
        U = fid.upper()
        p = picker.get(fid, {})
        for suf in ('strength', 'weakness', 'unit'):
            if p.get(suf):
                exp.append(('%s_%s' % (U, suf.upper()), clean(p[suf])))
        d = desc.get(fid) or desc.get(inverse.get(fid, ''))
        if d:
            title = disp[fid]['display_name'] if fid in disp else d['display_label_for_review']
            body = clean(d['body']).strip().replace('\n', '\\n')
            cd.append(('IMPERIAL_CAMPAIGN_%s_TITLE' % U, clean(ascii_title(title))))
            cd.append(('IMPERIAL_CAMPAIGN_%s_DESCR' % U, body))
    return exp, cd


def ascii_title(t):
    import unicodedata
    return unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode()


def plan(text, rows):
    keys = present_keys(text)
    add = [(k, v) for k, v in rows if k.lower() not in keys]
    return add


def newline_of(text):
    return '\r\n' if '\r\n' in text else '\n'


def forward(text, add):
    nl = newline_of(text)
    if not text.endswith('\n'):
        text += nl
    return text + ''.join('{%s}%s%s' % (k, v, nl) for k, v in add)


def inverse_text(text, rows):
    nl = newline_of(text)
    keys = [k.lower() for k, _ in rows]
    tail = ''.join('{%s}%s%s' % (k, v, nl) for k, v in rows)
    # remove the longest suffix of rows present as an exact tail, in order
    for i in range(len(rows)):
        cand = ''.join('{%s}%s%s' % (k, v, nl) for k, v in rows[i:])
        if text.endswith(cand):
            return text[:-len(cand)], rows[i:]
    return text, []


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--text-dir', required=True)
    ap.add_argument('--scene', required=True, help='descr_strat.txt giving the playable list')
    ap.add_argument('--output-new')
    ap.add_argument('--inverse', action='store_true')
    a = ap.parse_args(argv)
    ids = playable(a.scene)
    exp_rows, cd_rows = wanted_rows(ids)
    report = {'playable': len(ids), 'mode': 'inverse' if a.inverse else 'forward', 'files': {}}
    outputs = {}
    for name, rows in (('expanded.txt', exp_rows), ('campaign_descriptions.txt', cd_rows)):
        src = os.path.join(a.text_dir, name)
        b = open(src, 'rb').read()
        t = decode(b, name)
        if a.inverse:
            # rows this packet adds are the ones absent from the original; in inverse we
            # strip the exact tail made of wanted rows in packet order
            new, removed = inverse_text(t, rows)
            changed = [k for k, _ in removed]
        else:
            add = plan(t, rows)
            new = forward(t, add) if add else t
            changed = [k for k, _ in add]
        nb = encode(new)
        outputs[name] = nb
        report['files'][name] = {'before_bytes': len(b), 'before_sha256': sha(b), 'after_bytes': len(nb),
                                 'after_sha256': sha(nb), 'rows': len(changed), 'keys': changed}
    missing_after = []
    if not a.inverse:
        ek = present_keys(decode(outputs['expanded.txt'], 'x'))
        ck = present_keys(decode(outputs['campaign_descriptions.txt'], 'x'))
        for fid in ids:
            U = fid.lower()
            for suf in ('_strength', '_weakness', '_unit'):
                if U + suf not in ek:
                    missing_after.append(U + suf)
            for suf in ('_title', '_descr'):
                if 'imperial_campaign_' + U + suf not in ck:
                    missing_after.append('imperial_campaign_' + U + suf)
        report['still_missing_after'] = missing_after
    if a.output_new:
        if os.path.exists(a.output_new):
            raise SystemExit('output exists: %s' % a.output_new)
        os.makedirs(a.output_new)
        for name, nb in outputs.items():
            with open(os.path.join(a.output_new, name), 'xb') as f:
                f.write(nb)
        with open(os.path.join(a.output_new, 'REPORT.json'), 'x', encoding='utf-8') as f:
            json.dump(report, f, indent=1)
    print(json.dumps({k: (v if k != 'files' else {n: {x: y for x, y in d.items() if x != 'keys'} for n, d in v.items()}) for k, v in report.items()}, indent=1))
    return 0 if not missing_after else 2


if __name__ == '__main__':
    sys.exit(main())
