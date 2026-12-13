"""M2TW string table helpers: {KEY}value entries, value may run onto following lines.
Lines keep their own line endings (DLV files mix CRLF and LF), so load+save is byte-identical."""
import re, codecs

def load(p):
    raw = open(p, 'rb').read()
    if raw.startswith(codecs.BOM_UTF16_LE): t = raw[2:].decode('utf-16-le'); enc = 'utf-16'
    elif raw.startswith(codecs.BOM_UTF8): t = raw[3:].decode('utf-8'); enc = 'utf-8-sig'
    else:
        try: t = raw.decode('utf-8'); enc = 'utf-8'
        except UnicodeDecodeError: t = raw.decode('latin-1'); enc = 'latin-1'
    nl = '\r\n' if t.count('\r\n') * 2 >= t.count('\n') else '\n'
    lines = t.splitlines(keepends=True)
    head, ent, order, cur = [], {}, [], None
    for l in lines:
        m = re.match(r'\{([^}]+)\}', l)
        if m:
            cur = m.group(1)
            if cur in ent: cur = cur + '\x00dup%d' % len(order)
            ent[cur] = [l]; order.append(cur)
        elif cur is None: head.append(l)
        else: ent[cur].append(l)
    return {'enc': enc, 'nl': nl, 'head': head, 'ent': ent, 'order': order}

def val(e): return ''.join(e).rstrip()

def entry(tab, lines):
    """lines from another table (with or without endings) -> this table's line ending"""
    return [l.rstrip('\r\n') + tab['nl'] for l in lines if l.rstrip('\r\n') != '' or True]

def save(tab, p):
    out = list(tab['head'])
    for k in tab['order']:
        e = tab['ent'][k]
        if out and not out[-1].endswith('\n'): out[-1] += tab['nl']
        out.extend(e)
    t = ''.join(out); enc = tab['enc']
    data = (codecs.BOM_UTF16_LE + t.encode('utf-16-le')) if enc == 'utf-16' else t.encode(enc)
    open(p, 'wb').write(data)
