from pathlib import Path
import datetime,hashlib,json,os,re,subprocess,tempfile
s=Path(__file__).parent
g=Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War').resolve(strict=True)
p=g/'script/ui/dlva_ui_compat.nut'
receipt=s/'INSTALL-RECEIPT.json'
assert p.resolve()==p and not receipt.exists()
def sha(x): return hashlib.sha256(x).hexdigest()
def game_closed():
    r=subprocess.run(['tasklist','/FO','CSV','/NH'],capture_output=True,text=True,check=True)
    return not re.search(r'(?im)^"(?:m2ex|medieval2|kingdoms)[^"]*\.exe"',r.stdout)
b=p.read_bytes()
old=b'stopMouse = c[3] * c[4] >= 4000'
new=b'stopMouse = false // Drawing only; the explicit hot-spot owns input.'
assert b.count(old)==2
for label in (b'r',b'i'):
    m=re.search(rb'if \(t == "'+label+rb'"\) \{.*?\n    \}',b,re.S)
    assert m and m[0].count(old)==1
assert b.count(b'behavior = Behaviors.Button')==1 and b.count(b'stopMouse = true')==1
n=b.replace(old,new)
assert n.replace(new,old)==b
assert n.count(b'\n')==b.count(b'\n') and n.count(b'\r\n')==b.count(b'\r\n')
assert n.count(b'behavior = Behaviors.Button')==1 and n.count(b'stopMouse = true')==1
assert n[n.index(b'// "h": hot spot'):]==b[b.index(b'// "h": hot spot'):]
(s/'dlva_ui_compat.nut').write_bytes(n)
assert game_closed(),'Game is running. Stage only.'
backup=s/('dlva_ui_compat.before-'+datetime.datetime.now(datetime.UTC).strftime('%Y%m%dT%H%M%SZ')+'.nut')
with backup.open('xb') as f: f.write(b)
assert backup.read_bytes()==b and p.read_bytes()==b and game_closed()
fd,tmp=tempfile.mkstemp(prefix='.dlva-overlay-',suffix='.tmp',dir=p.parent)
try:
    with os.fdopen(fd,'wb') as f: f.write(n)
    assert p.read_bytes()==b
    os.replace(tmp,p)
    assert p.read_bytes()==n
finally:
    Path(tmp).unlink(missing_ok=True)
e={'path':str(p),'baseline':sha(b),'installed':sha(n),'backup':str(backup),'utc':datetime.datetime.now(datetime.UTC).isoformat(),'checks':['exact two render-only properties changed','button and modal hotspots byte-identical','post-write SHA-256 matched']}
receipt.write_text(json.dumps(e,indent=2),encoding='utf-8')
print(json.dumps(e,indent=2))
