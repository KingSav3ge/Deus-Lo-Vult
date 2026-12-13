from pathlib import Path
import sys,hashlib,json,difflib,re
m,w=map(Path,sys.argv[1:]); r=json.loads((w/'FULL-ROSTER-INSTALL-RECEIPT.json').read_text())
d=m/'data'; p=d/'export_descr_buildings.txt'
original=Path(r['rollback'])/p.name
a=original.read_bytes();b=p.read_bytes()
sha=lambda x:hashlib.sha256(x).hexdigest()
assert sha(a)==r['inputs']['export_descr_buildings.txt'] and sha(b)==r['installed_sha_final']
q=difflib.SequenceMatcher(None,a.splitlines(keepends=True),b.splitlines(keepends=True),autojunk=False)
adds=[line for tag,i,j,k,z in q.get_opcodes() if tag=='insert' for line in b.splitlines(keepends=True)[k:z]]
assert all(tag in ('equal','insert') for tag,*_ in q.get_opcodes())
owners=[re.search(rb'\{\s*([\w_]+),\s*\}',l)[1].decode() for l in adds]
assert len(owners)==len(set(owners))==36 and set(owners)==set(r['proposed']) and len(r['held'])==8
assert b.count(b'recruit_pool "DLVA navarre Javelinmen"')==a.count(b'recruit_pool "DLVA navarre Javelinmen"')
assert all(sha((d/f).read_bytes())==v for f,v in r['inputs'].items() if f!=p.name)
print('Final readback: 36 additions, zero replacements/deletions, Navarre unchanged, 8 held.')

