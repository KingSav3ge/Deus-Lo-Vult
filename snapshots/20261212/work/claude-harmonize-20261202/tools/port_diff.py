"""Port a small edit (BASE -> NEW) onto a heavily changed TARGET by matching each changed hunk's old lines
(with growing context) uniquely in TARGET. usage: port_diff.py BASE NEW TARGET OUT"""
import sys, difflib
B, N, T, O = sys.argv[1:5]
rd = lambda p: open(p, encoding='latin-1', newline='').read()
b, n, t = rd(B), rd(N), rd(T)
nl = '\r\n' if '\r\n' in b else '\n'
bl, nlines, tl = b.split(nl), n.split(nl), t.split(nl)
sm = difflib.SequenceMatcher(None, bl, nlines, autojunk=False)
ops = [o for o in sm.get_opcodes() if o[0] != 'equal']
ok = fail = 0; failed = []
for tag, i1, i2, j1, j2 in reversed(ops):
    new = nlines[j1:j2]
    done = False
    for ctx in range(0, 6):
        pre = bl[max(i1 - ctx, 0):i1]; old = bl[i1:i2]; post = bl[i2:i2 + ctx]
        pat = pre + old + post
        if not pat: continue
        hits = [k for k in range(len(tl) - len(pat) + 1) if tl[k:k + len(pat)] == pat]
        if len(hits) == 1:
            k = hits[0] + len(pre)
            tl[k:k + len(old)] = new; done = True; break
        if len(hits) == 0 and ctx > 0: break
    if done: ok += 1
    else: fail += 1; failed.append((tag, i1 + 1, bl[i1:i2][:3], new[:3]))
open(O, 'w', encoding='latin-1', newline='').write(nl.join(tl))
print('hunks', len(ops), 'ported', ok, 'failed', fail)
for f in failed: print(' FAIL', f)
