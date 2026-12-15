"""Flag .member and ::global names in live .nut modules that M2EX's api.d.nut does not declare
and that the script does not define itself. usage: py api_check.py API.d.nut FILE.nut..."""
import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from strip import strip
import collections
api = open(sys.argv[1], encoding='utf-8', errors='replace').read()
api = re.sub(r'/\*.*?\*/', '', api, flags=re.S)
api = re.sub(r'//.*', '', api)
known = set(re.findall(r'\b([A-Za-z_]\w*)\b', api))
# own-table/data keys used as fields are not API calls: report only names that look like engine accessors
SKIP_DATA = '-data' in sys.argv
sys.argv = [a for a in sys.argv if a != '-data']
# Squirrel / Quirrel builtins
known |= set('''len slice tostring tointeger tofloat tochar push append pop top insert remove resize sort reverse
map filter reduce apply each findindex findvalue indexof contains extend clear keys values rawget rawset rawin rawdelete
weakref getdelegate setdelegate call acall pcall pacall bindenv getinfos getroottable tolower toupper strip lstrip rstrip
split format join subst replace hasindex startswith endswith totable toarray clone getfuncinfos getclass getattributes
newmember rawnewmember instance getbase status wakeup topairs __merge swap get_or_default'''.split())
STR = re.compile(r'"(?:\\.|[^"\\])*"|@"(?:""|[^"])*"|\'(?:\\.|[^\'\\])*\'')
for p in sys.argv[2:]:
    t = open(p, encoding='utf-8', errors='replace').read()
    lines = strip(t).split(chr(10))
    code = '\n'.join(lines)
    own = set(re.findall(r'\b([A-Za-z_]\w*)\s*(?:=(?!=)|<-|:(?!:))', code)) | set(re.findall(r'function\s+(?:[\w.:]+\.)?(\w+)', code))
    own |= set(re.findall(r'\blocal\s+(\w+)', code)) | set(re.findall(r'\bin\s+(\w+)', code))
    hits = collections.OrderedDict()
    for i, l in enumerate(lines):
        for m in re.finditer(r'(?:(?<![\w.])::|(?<=[\w\)\]])\??\.|\$)([A-Za-z_]\w*)', l):
            n = m.group(1)
            if n in known or n in own:
                continue
            hits.setdefault(n, []).append(i + 1)
    print('== %s: %d unknown' % (p.replace('\\', '/').split('/')[-1], len(hits)))
    for n, ls in hits.items():
        print('   %-28s %s' % (n, ls[:6]))
