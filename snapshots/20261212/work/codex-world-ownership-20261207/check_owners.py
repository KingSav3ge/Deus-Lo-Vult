from pathlib import Path
import re,sys
s=Path(sys.argv[1]).read_text('latin-1').partition('; >>>> start of regions section')[0]
f=list(re.finditer(r'(?m)^faction (\w+),.*$',s))
for i,a in enumerate(f):
 if a[1] not in ['ayyubids','slave','kerman_seljuks','hormuz','holy_roman_empire']:continue
 b=s[a.start():f[i+1].start() if i+1<len(f) else len(s)]
 print(a[1],len(b),b[:250],b[-1500:])
 print([(m[1],b.count(m[0])) for m in list(re.finditer(r'(?m)^(relative|character_record|character|diplomacy)\b',b))[-12:]])
