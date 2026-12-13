"""Round-trip test for EB's XmlToModeldb on DLVA's live battle_models.modeldb (read-only on the mod).
  py -3.13 roundtrip.py export   -> copies live modeldb to ./live.modeldb, writes ./data/modeldbxml/*.xml
  (then run tools/XmlToModeldb/XmlToModeldb.exe on ./data/modeldbxml -> ./data/unit_models/battle_models.modeldb)
  py -3.13 roundtrip.py compare  -> byte and token-level comparison"""
import os, re, sys, shutil, hashlib
from xml.sax.saxutils import escape
HERE = os.path.dirname(os.path.abspath(__file__))
LIVE = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data\unit_models\battle_models.modeldb'
COPY = os.path.join(HERE, 'live.modeldb'); XDIR = os.path.join(HERE, 'data', 'modeldbxml'); OUT = os.path.join(HERE, 'data', 'unit_models', 'battle_models.modeldb')
rd = lambda p: open(p, 'rb').read().decode('latin-1')
class Tok:
    def __init__(s, t, p=0): s.t, s.p = t, p
    def ws(s):
        while s.p < len(s.t) and s.t[s.p] in ' \t\r\n': s.p += 1
    def num(s):
        s.ws(); m = re.compile(r'-?[\d.]+(?:e[-+]?\d+)?').match(s.t, s.p)
        if not m: raise ValueError('number expected at %d: %r' % (s.p, s.t[s.p:s.p + 30]))
        s.p = m.end(); return m.group(0)
    def st(s):
        n = int(s.num())
        if n == 0: return ''
        v = s.t[s.p + 1:s.p + 1 + n]; s.p += 1 + n; return v
    def tags(s, *exp):
        for e in exp:
            v = s.num()
            if v != e: raise ValueError('tag %s expected, got %s at %d' % (e, v, s.p))
def parse(t):
    k = Tok(t); k.num(); assert k.t[k.p:k.p + 23].strip().startswith('serialization::archive')
    k.p = t.index('serialization::archive') + len('serialization::archive')
    hdr = [k.num() for _ in range(8)]   # 3 0 0 0 0 count 0 0
    count = int(hdr[5]); models = []
    for i in range(count):
        first = i == 0; m = {'name': k.st(), 'scale': k.num()}
        if first: k.tags('0', '0')
        n = int(k.num())
        if first: k.tags('0', '0')
        m['lods'] = [(k.st(), k.num()) for _ in range(n)]
        if first: k.tags('0', '0')
        n = int(k.num())
        if first: k.tags('0', '0')
        m['tex'] = [[k.st() for _ in range(4)] for _ in range(n)]
        m['att'] = [[k.st() for _ in range(4)] for _ in range(int(k.num()))]
        if first: k.tags('0', '0')
        n = int(k.num())
        if first: k.tags('0', '0')
        m['mounts'] = []
        for _ in range(n):
            ty, s1, s2 = k.st(), k.st(), k.st()
            w1 = [k.st() for _ in range(int(k.num()))]; w2 = [k.st() for _ in range(int(k.num()))]
            m['mounts'].append((ty, s1, s2, w1, w2))
        if first: m['torch_raw'] = [k.num() for _ in range(11)]   # EB writes this first-model torch as OffsetX -1 (see EB mount_pony.xml)
        else: m['torch'] = [k.num() for _ in range(7)]
        models.append(m)
    k.ws(); return hdr, models, k.p == len(t)
def export():
    shutil.copy2(LIVE, COPY); hdr, models, clean = parse(rd(COPY))
    print('parsed', len(models), 'models; consumed whole file:', clean)
    shutil.rmtree(XDIR, ignore_errors=True); os.makedirs(XDIR)
    N = len(models)
    for i, m in enumerate(models):
        e = lambda s: escape(s)
        x = ["<?xml version='1.0' encoding=\"ISO-8859-1\"?>", '<Model>', '\t<Priority>%d</Priority>' % (N - i), '\t<SkipFilesCheck>true</SkipFilesCheck>',
             '\t<Type>%s</Type>' % e(m['name']), '\t<Scale>%s</Scale>' % m['scale'], '\t<Meshes>']
        x += ['\t\t<Mesh><File>%s</File><Distance>%s</Distance></Mesh>' % (e(f), d) for f, d in m['lods']]
        x += ['\t</Meshes>', '\t<Textures>']
        x += ['\t\t<Texture><Faction>%s</Faction><Diffuse>%s</Diffuse><Normal>%s</Normal><Sprite>%s</Sprite></Texture>' % tuple(map(e, t)) for t in m['tex']]
        noatt = i == 0 and not m['att']   # EB's first model has no <Attachments> element
        x += ['	</Textures>'] + ([] if noatt else ['	<Attachments>'])
        x += ['\t\t<Attachment><Faction>%s</Faction><Diffuse>%s</Diffuse><Normal>%s</Normal><Sprite>%s</Sprite></Attachment>' % tuple(map(e, t)) for t in m['att']]
        x += ([] if noatt else ['\t</Attachments>']) + ['\t<Skeletons>']
        for ty, s1, s2, w1, w2 in m['mounts']:
            x.append('\t\t<Skeleton><Mount>%s</Mount><Primary>%s</Primary>%s' % (e(ty), e(s1), '<Secondary>%s</Secondary>' % e(s2) if s2 else ''))
            for tag, w in (('PrimaryAttachment', w1), ('SecondaryAttachment', w2)):
                if w: x.append('\t\t\t<%s>%s</%s>' % (tag, ''.join('<%s>%s</%s>' % (n, e(v), n) for n, v in zip(('Primary', 'Secondary'), w)), tag))
            x.append('\t\t</Skeleton>')
        x.append('\t</Skeletons>')
        if 'torch' in m:
            b, ox, oy, oz, wx, wy, wz = m['torch']
            x.append('\t<Torch><Bone>%s</Bone><OffsetX>%s</OffsetX><OffsetY>%s</OffsetY><OffsetZ>%s</OffsetZ><WorldOffsetX>%s</WorldOffsetX><WorldOffsetY>%s</WorldOffsetY><WorldOffsetZ>%s</WorldOffsetZ></Torch>' % (b, ox, oy, oz, wx, wy, wz))
        else:
            assert m['torch_raw'] == ['0', '0', '-1'] + ['0'] * 8 or m['torch_raw'][:2] == ['0', '0'], m['torch_raw']
            x.append('\t<Torch><OffsetX>-1</OffsetX></Torch>')
        x.append('</Model>')
        if any(len(w) > 2 for mt in m['mounts'] for w in mt[3:]): print('WARN >2 attachments', m['name'])
        open(os.path.join(XDIR, '%04d_%s.xml' % (i, re.sub(r'[^\w.-]', '_', m['name']))), 'w', encoding='latin-1').write('\n'.join(x) + '\n')
    print('wrote', N, 'xml files to', XDIR)
def toks(t):
    k = Tok(t); out = []
    # tokenise by the same grammar: strings are length-prefixed, so walk with parse() instead
    return parse(t)
def compare():
    a, b = open(COPY, 'rb').read(), open(OUT, 'rb').read()
    sh = lambda x: hashlib.sha256(x).hexdigest()[:8]
    print('live', sh(a), len(a), '| rebuilt', sh(b), len(b), '| byte-identical:', a == b)
    ha, ma, ca = parse(a.decode('latin-1')); hb, mb, cb = parse(b.decode('latin-1'))
    print('headers', ha, hb, '| clean parse', ca, cb, '| models', len(ma), len(mb))
    norm = lambda m: {k: (v if k not in ('scale', 'lods', 'torch', 'torch_raw') else
                          (float(v) if k == 'scale' else [(f, float(d)) for f, d in v] if k == 'lods' else [float(z) for z in v])) for k, v in m.items()}
    diffs = [(x['name'], [k for k in x if norm(x)[k] != norm(y).get(k)]) for x, y in zip(ma, mb) if norm(x) != norm(y)]
    print('models that differ after normalising numbers:', len(diffs)); [print(' ', d) for d in diffs[:20]]
    return not diffs and ha == hb
if __name__ == '__main__':
    {'export': export, 'compare': compare}[sys.argv[1]]()
