"""Key-based 3-way merge of M2TW front-end layout files (menu/mtw2.lnt).

ours   = the live DLV layout (DLV 6.0 + DLVA edits)
base   = the M2EX layout before its 2026-12 front-end changes (Sources/M2EX, 2026-10-25)
theirs = the M2EX layout now in the game's base data/menu (2026-12-03)

Blocks are keyed: top level <texture>/<UI object>/<font>/<fmv> by their header line,
<lpage> by name, <UI piece> by (lpage, name, occurrence).
Rules per key: new in theirs -> added; changed only in theirs -> theirs; changed in both or
only in ours -> ours (logged); removed by theirs -> kept (logged).
usage: python lntmerge.py ours base theirs out report [vanilla.lnt]
A key the base has and DLV lacks is added when vanilla.lnt does not name it (an M2EX addition DLV predates).
"""
import sys, re
from collections import OrderedDict

class Blk(str):
    def __new__(cls, core, blanks=0):
        o = str.__new__(cls, core); o.blanks = blanks; return o
    def emit(self): return str(self) + '\n' * getattr(self, 'blanks', 0)

TOP = ('<texture>', '<UI object>', '<font>', '<fmv>')

def read(p):
    return open(p, 'rb').read().decode('latin-1').replace('\r\n', '\n').split('\n')

def parse(lines):
    """-> header(list), top(OrderedDict key->text), layout_pre(list), pages(OrderedDict name->(head, pieces OrderedDict, tail)), trailer(list)"""
    i = 0; n = len(lines)
    header = []; top = OrderedDict(); pages = OrderedDict(); trailer = []; layout_head = None
    while i < n:
        l = lines[i]
        if l.startswith(TOP):
            tag = l[1:l.index('>')]
            end = '</%s>' % tag
            j = i
            while lines[j] != end: j += 1
            key = (tag, l)
            k = key; c = 1
            while k in top: c += 1; k = (tag, l, c)
            top[k] = '\n'.join(lines[i:j + 1]); i = j + 1; continue
        if l.startswith('<layout>'):
            layout_head = l; i += 1
            while not lines[i].startswith('</layout>'):
                m = lines[i]
                if m.strip().startswith('<lpage>'):
                    name = m.strip()[len('<lpage>'):]
                    j = i + 1; pieces = OrderedDict(); pre = []
                    while lines[j].strip() != '</lpage>':
                        if lines[j].strip().startswith('<UI piece>'):
                            pn = lines[j].strip()[len('<UI piece>'):]
                            k = j
                            while lines[k].strip() != '</UI piece>': k += 1
                            key = (pn, 1)
                            while key in pieces: key = (pn, key[1] + 1)
                            k2 = k
                            while lines[k2 + 1] == '': k2 += 1
                            pieces[key] = Blk('\n'.join(lines[j:k + 1]), k2 - k); j = k2 + 1
                        else:
                            pre.append(lines[j]); j += 1
                    if name in pages: raise SystemExit('duplicate lpage ' + name)
                    pages[name] = (m, pieces, pre, lines[j]); i = j + 1; continue
                if pages: trailer.append(('inlayout', m))
                else: header.append(('layoutpre', m))
                i += 1
            i += 1  # </layout>
            continue
        if not top and not pages: header.append(('pre', l))
        else: trailer.append(('after', l))
        i += 1
    return header, top, layout_head, pages, trailer

VANILLA = ''
def is_m2ex_addition(k):
    # a key the old M2EX layout had but DLV lacks: an M2EX addition unless vanilla M2TW had it too
    name = k[0] if isinstance(k[0], str) and not k[0] in ('texture', 'UI object', 'font', 'fmv') else k[1]
    return ('<UI piece>' + name) not in VANILLA and name not in VANILLA

def insert_after(out, order_t, idx, k, tv):
    prev = None
    for pk in reversed(order_t[:idx]):
        if pk in out: prev = pk; break
    items = list(out.items()); pos = len(items)
    if prev is not None: pos = [x[0] for x in items].index(prev) + 1
    items.insert(pos, (k, tv)); return OrderedDict(items)

def merge_od(o, b, t, log, where):
    out = OrderedDict(o)
    order_t = list(t.keys())
    for idx, k in enumerate(order_t):
        tv = t[k]
        if k not in b:
            if k in o:
                if o[k] != tv: log.append('both-added-differ keep ours: %s %s' % (where, k))
                continue
            # insert after the nearest preceding theirs key that exists in out
            prev = None
            for pk in reversed(order_t[:idx]):
                if pk in out: prev = pk; break
            items = list(out.items()); pos = len(items)
            if prev is not None: pos = [x[0] for x in items].index(prev) + 1
            items.insert(pos, (k, tv)); out = OrderedDict(items)
            log.append('added from M2EX: %s %s' % (where, k))
        else:
            bv = b[k]
            if tv == bv:
                if k not in o and is_m2ex_addition(k):
                    out = insert_after(out, order_t, idx, k, tv); log.append('added M2EX feature DLV predates: %s %s' % (where, k))
                continue
            if k not in o:
                if is_m2ex_addition(k):
                    out = insert_after(out, order_t, idx, k, tv); log.append('added M2EX feature DLV predates: %s %s' % (where, k))
                else: log.append('changed by M2EX but removed by DLV, left out: %s %s' % (where, k))
                continue
            if o[k] == bv: out[k] = tv; log.append('updated from M2EX: %s %s' % (where, k))
            else: log.append('changed by both, kept DLV: %s %s' % (where, k))
    for k in b:
        if k not in t and k in o: log.append('removed by M2EX, kept DLV: %s %s' % (where, k))
    return out

def main(op, bp, tp, outp, rep, vp=None, protect=()):
    global VANILLA
    if vp: VANILLA = open(vp, 'rb').read().decode('latin-1')
    O = parse(read(op)); B = parse(read(bp)); T = parse(read(tp))
    log = []
    top = merge_od(O[1], B[1], T[1], log, 'top')
    pages = OrderedDict(O[3])
    for name, (head, pcs, pre, tl) in T[3].items():
        if name in protect:
            log.append('protected lpage (hand-edited on live), left exactly as live: ' + name); continue
        if name not in B[3]:
            if name not in pages:
                pages[name] = (head, pcs, pre, tl); log.append('added lpage from M2EX: ' + name)
            continue
        if name not in pages:
            log.append('lpage changed/kept by M2EX but absent in DLV: ' + name); continue
        oh, opcs, opre, otl = pages[name]
        merged = merge_od(opcs, B[3][name][1], pcs, log, 'lpage ' + name)
        pages[name] = (oh, merged, opre, otl)
    lines = [l for k, l in O[0] if k == 'pre']
    for v in top.values(): lines.append(v)
    lines.append(O[2]); lines.extend(l for k, l in O[0] if k == 'layoutpre')
    for name, (head, pcs, pre, tl) in pages.items():
        lines.append(head); lines.extend(pre)
        for v in pcs.values(): lines.append(v.emit() if isinstance(v, Blk) else v)
        lines.append(tl)
    for kind, l in O[4]:
        if kind == 'inlayout': lines.append(l)
    lines.append('</layout>')
    for kind, l in O[4]:
        if kind == 'after': lines.append(l)
    txt = '\n'.join(lines)
    open(outp, 'wb').write(txt.replace('\n', '\r\n').encode('latin-1'))
    open(rep, 'w').write('\n'.join(log) + '\n')
    print(len(log), 'log lines;', sum(1 for x in log if x.startswith('added')), 'added;',
          sum(1 for x in log if x.startswith('updated')), 'updated;', sum(1 for x in log if 'kept DLV' in x), 'kept DLV')

if __name__ == '__main__':
    main(*sys.argv[1:7])
