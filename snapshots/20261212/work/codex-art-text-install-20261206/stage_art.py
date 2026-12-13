from pathlib import Path, PurePosixPath
import collections, hashlib, io, json, re, zipfile
from PIL import Image, ImageOps
M=Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180')
S=Path(__file__).parent
A=Path.home()/'Documents/DLVA/work/art-inbox/codex-install-20261206'
U=M/'data/ui'
def h(x): return hashlib.sha256(x).hexdigest()
edb=(M/'data/export_descr_buildings.txt').read_bytes().decode('latin1')
levels={l for line in re.findall(r'(?m)^\s*levels[ \t]+([^\r\n;]+)',edb) for l in line.split()}
installed=set()
for c in U.iterdir():
    b=c/'buildings'
    for f in [*b.glob('*.tga'),*(b/'construction').glob('*.tga')]:
        if f.stem.startswith('#'+c.name+'_'): installed.add((c.name,f.stem[len(c.name)+2:].removesuffix('_constructed'),f))
dest=collections.defaultdict(list)
for c,l,f in sorted(installed): dest[l].append((c,f))
for l,targets in dest.items():
    assert len({str(f).casefold() for c,f in targets})==len(targets),l
files=[];held=[];ids=set();counts=collections.Counter();archives=[]
compact={
'Full-Art-Pass-Native-Transport-A-20261206.zip':'df4900653ff365fcab1c642c186e9bc8bfc31005821a4c56b81e6cb80b05f008',
'Full-Art-Pass-Native-Transport-B-20261206.zip':'bba6bb51bacfde70a7d3183c2d24bd7c29ade63aee3a612365a437059989444c',
'Full-Art-Pass-Native-Transport-C-20261206.zip':'5f6984ffd9694cf335a197365dfbf3a7fe5e02906f64f5df5d0373a745cf4db9'}
ready=sorted(p for p in A.glob('Full-Art-Pass-Native-Transport-*.zip') if p.name in compact)
orig=sorted(p for p in A.glob('Full-Art-Pass-*.zip') if p.name not in compact)
for z in (ready or orig):
    small=z.name in compact
    if small: assert hashlib.file_digest(z.open('rb'),'sha256').hexdigest()==compact[z.name]
    if '-13-' in z.name: continue
    with zipfile.ZipFile(z) as Z:
        assert Z.testzip() is None,z.name
        matches=[n for n in Z.namelist() if n.endswith('art-return-manifest.json')]
        assert len(matches)==1,(z.name,matches)
        mn=PurePosixPath(matches[0])
        manifest=json.loads(Z.read(str(mn)).decode('utf-8-sig'))
        items=manifest['items']
        archives.append(dict(name=z.name,sha256=hashlib.file_digest(z.open('rb'),'sha256').hexdigest(),items=len(items)))
        for row in items:
            l,k=row['id'],row['kind']
            if k!='building_card' or row.get('preview_only',False):
                held.append([l,k,'no approved equipment or preview only']); continue
            if l not in levels or not dest[l]:
                held.append([l,k,'no exact installed building asset binding']); continue
            fstr=row['file']; member=PurePosixPath(fstr)
            assert not member.is_absolute() and '..' not in member.parts
            path=str(mn.parent/member)
            data=Z.read(path if path in Z.namelist() else fstr)
            assert h(data)==row['sha256'],(z.name,l,'payload hash')
            src=Image.open(io.BytesIO(data)); src.load()
            assert src.size==((524,414) if small else (1048,828)) and src.convert('RGBA').getchannel('A').getextrema()==(255,255),(l,src.size)
            assert l not in ids,l
            ids.add(l)
            for c,f in dest[l]:
                rel=f.relative_to(M).as_posix()
                b=f.read_bytes()
                src_ref=Image.open(io.BytesIO(b));ref=src_ref.convert('RGBA')
                if f.stem.endswith('_constructed'):
                    if ref.size!=(300,245):
                        held.append([l,rel,'nonstandard frame']);continue
                    new=ref.copy()
                    image=src.convert('RGB').resize((262,207),Image.Resampling.LANCZOS)
                    alpha=ref.getchannel('A').crop((19,19,281,226))
                    if alpha.getextrema()!=(255,255):
                        held.append([l,rel,'nonopaque frame interior']);continue
                    new.paste(image.convert('RGBA'),(19,19))
                else:
                    if ref.getchannel('A').getextrema()!=(255,255):
                        held.append([l,rel,'transparent native icon needs authored cutout']);continue
                    new=ImageOps.fit(src.convert('RGBA'), ref.size, method=Image.Resampling.LANCZOS)
                target=S/'stage'/rel;target.parent.mkdir(parents=True,exist_ok=True)
                opts=dict(orientation=src_ref.info.get('orientation',-1))
                if src_ref.info.get('compression')=='tga_rle':opts['compression']='tga_rle'
                if 'id_section' in src_ref.info:opts['id_section']=src_ref.info['id_section']
                mode={24:'RGB',32:'RGBA'}.get(b[16])
                if mode is None:
                    held.append([l,rel,'unsupported TGA depth']);continue
                new.convert(mode).save(target,format='TGA',**opts)
                art=target.read_bytes()
                if (b[2],b[12:18])!=(art[2],art[12:18]):
                    held.append([l,rel,'native TGA header mismatch']); continue
                validate=Image.open(io.BytesIO(art)).convert('RGBA')
                assert validate.size==ref.size and validate.getchannel('A').tobytes()==ref.getchannel('A').tobytes(),rel
                if h(b)==h(art): continue
                files.append(dict(path=rel,before=h(b),after=h(art),id=l,master_sha256=row.get('original_master_sha256',h(data)),transfer_sha256=h(data),archive=z.name))
                counts[l]+=1
plan=dict(target=str(M),counts=dict(building_levels=len(counts),native_tgas=len(files)),levels=counts,holds=held,archives=archives,files=files)
(S/'ART-PLAN.json').write_text(json.dumps(plan,indent=2),encoding='utf-8')
print(json.dumps({k:plan[k] for k in ['counts','levels','archives']},indent=2)); print('held',len(held),collections.Counter(r[2] for r in held))
