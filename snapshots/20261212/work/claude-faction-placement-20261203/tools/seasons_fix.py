"""descr_strat: start_date says summer but 'seasons' begins with spring, and the engine lets seasons win
(calender.cpp 508), so 1180 opened in spring. Rotate the list to start with the start_date season.
usage: seasons_fix.py STRAT (in place)"""
import re, sys
p = sys.argv[1]; t = open(p, encoding='latin-1', newline='').read()
sd = re.search(r'(?m)^start_date\s+\d+\s+(\w+)', t).group(1)
m = re.search(r'(?m)^seasons[ \t]+([^\r\n]+)', t); ss = m.group(1).split()
assert sd in ss, (sd, ss)
k = ss.index(sd); new = ss[k:] + ss[:k]
t = t[:m.start(1)] + ' '.join(new) + t[m.end(1):]
open(p, 'w', encoding='latin-1', newline='').write(t); print('seasons', ' '.join(ss), '->', ' '.join(new))
