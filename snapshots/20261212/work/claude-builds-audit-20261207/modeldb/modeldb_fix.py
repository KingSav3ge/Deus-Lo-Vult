"""modeldb texture-gap fix (12-07). For every EDU model x owning faction with no texture entry, copy the texture
entry (and the attachment entry) of the best donor already in that model:
  donor = a faction listed in the model that is most similar to the target (number of other models where both use the
  same texture), preferring factions of the same culture, then factions that own the unit; rebels (slave) prefer an owner.
Edits are text splices on the live file: new 4-string entries after the last entry and the section count incremented.
Usage: py -3.13 modeldb_fix.py <live modeldb> <out modeldb> <report.json>   (imported by build_stage.py)"""
import os, re, sys, json, glob, collections

class P:
    def __init__(s, t, pos): s.t, s.p = t, pos
    def ws(s):
        while s.p < len(s.t) and s.t[s.p] in ' \t\r\n': s.p += 1
    def num(s):
        s.ws(); m = re.compile(r'-?[\d.]+(?:e-?\d+)?').match(s.t, s.p)
        if not m: raise ValueError('number expected at %d: %r' % (s.p, s.t[s.p:s.p + 30]))
        s.p = m.end(); return m.group(0), m.start(), m.end()
    def st(s):
        n, a, b = s.num(); n = int(n)
        if n == 0: return '', b
        if s.t[s.p] != ' ': raise ValueError('space expected after length at %d' % s.p)
        v = s.t[s.p + 1:s.p + 1 + n]; s.p += 1 + n; return v, s.p

def parse_model(t, name):
    """Return dict with texture/attachment sections for model `name` (case-insensitive), or None."""
    m = re.search(r'(?mi)(?:^|\s)%d %s\s+1\s+\d+\s' % (len(name), re.escape(name)), t)
    if not m: return None
    p = P(t, m.start()); p.ws()
    nm, _ = p.st(); one = p.num()[0]; nl = int(p.num()[0])
    assert nm.lower() == name.lower() and one == '1', (nm, one)
    for _ in range(nl):
        path, _ = p.st(); assert path.lower().endswith('.mesh'), path; p.num()
    out = {'name': nm}
    for sec, nstr in (('tex', 4), ('att', 4)):
        cnt, ca, cb = p.num(); ents = []
        for _ in range(int(cnt)):
            p.ws(); a = p.p; vals = [p.st()[0] for _ in range(nstr)]; ents.append((vals, a, p.p))
        out[sec] = {'count': int(cnt), 'cpos': (ca, cb), 'ents': ents}
    return out

def ser(vals, eol):
    return eol.join('%d %s' % (len(v), v) if v else '0' for v in vals)

def build(live, outp, edu_models, fac, edu_own, exists):
    t = open(live, 'rb').read().decode('latin-1')
    # all models' faction->texture for similarity
    allm = {}
    for mm in re.finditer(r'(?:^|(?<=\s))(\d+) (\S+)\s+1\s+(\d+)\s', t):
        if len(mm.group(2)) != int(mm.group(1)): continue
        try: d = parse_model(t, mm.group(2))
        except Exception: continue
        if d: allm[d['name'].lower()] = {v[0].lower(): v[1].lower() for v, a, b in d['tex']['ents']}
    def sim(x, y): return sum(1 for d in allm.values() if x in d and y in d and d[x] == d[y])
    plan, edits, problems = [], [], []
    for model, owners in edu_models.items():
        d = parse_model(t, model)
        if d is None: problems.append('model not found: %s' % model); continue
        have = {v[0].lower() for v, a, b in d['tex']['ents']}
        hav_att = {v[0].lower() for v, a, b in d['att']['ents']}
        miss = [f for f in owners if f in fac and f not in have]
        if not miss or 'merc' in have: continue
        units_own = set().union(*[edu_own[u] for u in edu_models_units[model]])
        newtex, newatt = [], []
        for f in miss:
            cands = [v[0].lower() for v, a, b in d['tex']['ents']]
            def key(c):
                return (fac.get(c) == fac.get(f) and f != 'slave', c in units_own and c != 'slave', sim(f, c), -cands.index(c))
            donor = max(cands, key=key)
            tv = next(v for v, a, b in d['tex']['ents'] if v[0].lower() == donor)
            av = next((v for v, a, b in d['att']['ents'] if v[0].lower() == donor), None)
            for path in tv[1:3] + (av[1:3] if av else []):
                if path and not exists(path): problems.append('%s/%s: donor %s texture missing on disk: %s' % (model, f, donor, path))
            newtex.append([f] + tv[1:])
            if av and f not in hav_att: newatt.append([f] + av[1:])
            plan.append({'model': d['name'], 'faction': f, 'culture': fac.get(f), 'donor': donor, 'donor_culture': fac.get(donor),
                         'similarity': sim(f, donor), 'attachment': bool(av)})
        for sec, new in (('tex', newtex), ('att', newatt)):
            if not new: continue
            s = d[sec]; last_end = s['ents'][-1][2]
            eol = '\r\n' if '\r\n' in t[s['ents'][-1][1]:last_end + 2] or t[last_end:last_end + 2] == '\r\n' else '\n'
            ins = ''.join(eol + ser(v, eol) for v in new)
            edits.append((last_end, last_end, ins))
            edits.append((s['cpos'][0], s['cpos'][1], str(s['count'] + len(new))))
    for a, b, rep in sorted(edits, key=lambda e: e[0], reverse=True):
        t = t[:a] + rep + t[b:]
    open(outp, 'wb').write(t.encode('latin-1'))
    return plan, problems

edu_models_units = {}
