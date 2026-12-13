# Units owned through a parent culture also get its clones. usage: edu_culture_pairs.py EDU_IN EDU_OUT PARENT:NEW [...]
import re, sys
t = open(sys.argv[1], encoding='latin-1', newline='').read(); pairs = [a.split(':') for a in sys.argv[3:]]; n = 0
def fix(m):
    global n
    fs = [x.strip() for x in m.group(2).split(',') if x.strip()]
    add = [new for par, new in pairs if par in fs and new not in fs]
    if not add: return m.group(0)
    n += 1; return m.group(1) + m.group(2).rstrip() + ', ' + ', '.join(add) + m.group(3)
t = re.sub(r'(?m)^(ownership\s+)(.+?)(\r?)$', fix, t)
open(sys.argv[2], 'w', encoding='latin-1', newline='').write(t); print('ownership lines extended:', n)
