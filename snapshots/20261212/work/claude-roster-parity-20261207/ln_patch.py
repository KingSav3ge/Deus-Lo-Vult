"""Adds local names to script/modules/dlva_local_names.nut (LN table) for the merged roster version.
patch(nut_text, lnadd) -> (new_text, added) where lnadd = {faction: {dictionary: "Local (Common)"}}.
Only inserts: an entry already present for a faction is left as it is; a faction missing from LN gets a new line.
check(old, new, lnadd) -> list of problems (removing the inserted text must give the old file back)."""
import re

def _q(s): return '"%s"' % s.replace('\\', '\\\\').replace('"', '\\"')

def patch(nut, lnadd):
    a = nut.find('local LN = {'); z = nut.find('\n}', a)
    if a < 0 or z < 0: raise ValueError('LN table not found')
    head, body, tail = nut[:a], nut[a:z], nut[z:]
    nl = '\r\n' if '\r\n' in body else '\n'
    added = []
    for f in sorted(lnadd):
        ents = lnadd[f]
        m = re.search(r'(?m)^(    "%s": \{)(.*?)(\}\s*,?)[ \t]*\r?$' % re.escape(f), body)
        if m:
            new = [(k, v) for k, v in sorted(ents.items()) if '"%s":' % k not in m.group(2)]
            if not new: continue
            ins = ''.join(' %s: %s,' % (_q(k), _q(v)) for k, v in new)
            inner = m.group(2).rstrip()
            sep = '' if inner.endswith(',') or inner.endswith('{') or not inner else ','
            body = body[:m.end(2)] + sep + ins + ' ' + body[m.end(2):]
            added += [(f, k) for k, v in new]
        else:
            line = '    %s: {%s }' % (_q(f), ''.join(' %s: %s,' % (_q(k), _q(v)) for k, v in sorted(ents.items())))
            b = body.rstrip()
            if not b.endswith(',') and not b.endswith('{'): b += ','
            body = b + nl + line + ','
            added += [(f, k) for k in ents]
    return head + body + tail, added

def check(old, new, lnadd):
    errs = []
    a = new.find('local LN = {'); z = new.find('\n}', a); body = new[a:z]
    for f, ents in lnadd.items():
        m = re.search(r'(?m)^    "%s": \{(.*)$' % re.escape(f), body)
        if not m: errs.append('LN: faction %s missing' % f); continue
        for k in ents:
            if '"%s":' % k not in m.group(1): errs.append('LN: %s %s missing' % (f, k))
    oa = old.find('local LN = {'); oz = old.find('\n}', oa)
    if old[:oa] != new[:a] or old[oz:] != new[z:]: errs.append('LN: text outside the LN table changed')
    ol = old[oa:oz].splitlines(); nlines = body.splitlines()
    for l in ol:   # every old line survives (entries are only appended inside it)
        fm = re.match(r'(    "[^"]+": \{)(.*?)\s*\},?\s*$', l)
        key = fm.group(1) + fm.group(2).rstrip().rstrip(',') if fm else l.rstrip().rstrip(',')
        if not any(n.startswith(key) or n.rstrip().rstrip(',') == key for n in nlines): errs.append('LN: old line changed: %s' % l[:80]); break
    if new.count('{') - new.count('}') != old.count('{') - old.count('}'): errs.append('LN: brace balance changed')
    return errs
