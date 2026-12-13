"""Parse EDB: per building tree, ordered levels and the settlement types (city/castle) each level allows."""
import re
def parse(path):
    t = open(path, encoding='latin-1').read()
    t = re.sub(r';[^\n]*', '', t)
    out = {}
    for m in re.finditer(r'(?m)^building\s+(\S+)\s*\{', t):
        name = m.group(1); i = m.end(); depth = 1; j = i
        while depth:
            c = t[j]; depth += (c == '{') - (c == '}'); j += 1
        body = t[i:j]
        lm = re.search(r'levels\s+([^\{\n]+)', body)
        if not lm: continue
        levels = lm.group(1).split()
        info = {}
        for lv in levels:
            mm = re.search(r'(?m)^\s*' + re.escape(lv) + r'\s+((?:city|castle)(?:\s+(?:city|castle))?)\b', body)
            info[lv] = set(mm.group(1).split()) if mm else set()
        out[name] = (levels, info)
    return out
if __name__ == '__main__':
    import sys
    d = parse(sys.argv[1])
    for k, (lv, inf) in d.items():
        print(k, ' '.join(f'{l}[{"".join(sorted(x[:2] for x in inf[l]))}]' for l in lv))
