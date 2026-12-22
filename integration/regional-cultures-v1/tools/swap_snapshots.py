"""Used once, on 22 December 2026, to replace the people data in the old snapshots. Works on the git index, so nothing is checked out.
usage: py -3.13 swap_snapshots.py [--write]   (run at the top of the repository)"""
import re, subprocess, sys, csv, io
sys.argv, W = [sys.argv[0]], '--write' in sys.argv
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import swap_people_data as S
def git(*a, inp=None): return subprocess.run(['git', *a], input=inp, capture_output=True, check=True).stdout
CR = 'snapshots/20261212/work/claude-cultures-religions-20261203/'
files = git('ls-files', 'snapshots').decode().splitlines(); done = []; left = []
def uneven(t):   # the first build of 7 December gave some peoples fewer than four effects: write all four in place of what is there
    pat = re.compile(r'^([ \t]*)(\S[^{}]*?)( requires hidden_resource )(rcg_\d+)( and hidden_resource )(rcs_\d+)([ \t]*\r?)$'); out, seen, k = [], set(), 0
    for l in t.split('\n'):
        m = pat.match(l)
        if m and m[2] in S.ENGINE.values():
            w = S.BY[(m[4], m[6])]
            if w not in seen:
                seen.add(w); out += [m[1] + S.ENGINE[e] + ''.join(m.group(3, 4, 5, 6, 7)) for e in S.EFF[w]]; k += 4
            continue
        if l.strip() == '}': seen = set()
        out.append(l)
    return '\n'.join(out), k
def put(p, b):
    if W:
        h = git('hash-object', '-w', '--stdin', inp=b).decode().strip(); mode = git('ls-files', '-s', p).split()[0].decode()
        git('update-index', '--cacheinfo', '%s,%s,%s' % (mode, h, p))
for p in files:
    n = p.rsplit('/', 1)[-1]
    if not (p.endswith('.txt') and ('export_descr_buildings' in n or n == 'descr_regions.txt' or '/claude-edb-or-audit-20261213/test/' in p or n in ('base_edb.txt',) or 'rollback-alania' in n or 'roster-candidate' in n) or p == CR + 'tag-survey.csv'): continue
    b = git('show', ':' + p)
    if b'rcg_' not in b: continue
    t = b.decode('latin-1')
    try:
        if n == 'descr_regions.txt': o, k = S.regions(t)
        elif n == 'tag-survey.csv':
            o, k = [], 0
            for l in t.split('\n'):
                m = l.split(',')[0]
                if 'rcg_' in l: g, s = S.TAG[S.REGION[m]['people']]; l = re.sub(r'\brcs_\d+', s, re.sub(r'\brcg_\d+', g, l)); k += 1
                o.append(l)
            o = '\n'.join(o)
        else:
            try: o, k = S.edb(t)
            except SystemExit as e:
                if not str(e).startswith('uneven'): raise
                o, k = uneven(t); assert S.edb(o)[0] == o
    except SystemExit as e: left.append((p, str(e))); continue
    if k == 0: left.append((p, 'only names the tags, no people data')); continue
    print(k, p); put(p, o.encode('latin-1')); done.append(p)
print(len(done), 'files swapped'); [print('LEFT', *x) for x in left]
