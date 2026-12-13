"""Logo fix stage: (1) rewrite the mod's strategy/shared .sd.xml in the base files' exact layout (CRLF, 2-space <page>,
4-space <sprite>) - the live files use LF and an 8-space <page> line, and in game (not in M2EX's own --ui-unpack) neither
mod sheet loads, so the base coordinates are applied to DLV's pages (Jerusalem cross on Byzantium, etc.);
(2) copy the current root stratpage_dlva_01 / sharedpage_dlva_01 into each culture's interface folder (those copies are
stale: no logos for the 12 breakaway factions, and the shared one is 512x256 while the XML says 512x512)."""
import os, shutil, hashlib, json, xml.etree.ElementTree as ET
U = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data\ui'
HERE = os.path.dirname(os.path.abspath(__file__)); ST = os.path.join(HERE, 'stage', 'data', 'ui')
CULT = ['northern_european', 'southern_european', 'eastern_european', 'greek', 'middle_eastern', 'mesoamerican', 'nativeindian', 'steppe', 'african']
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
if os.path.isdir(os.path.join(HERE, 'stage')): shutil.rmtree(os.path.join(HERE, 'stage'))
os.makedirs(ST); base = {}
for f in ('strategy.sd.xml', 'shared.sd.xml'):
    src = os.path.join(U, f); base['ui/' + f] = sha(src)
    root = ET.parse(src).getroot()
    out = ['<sprite_definitions version="%s">' % root.get('version')]
    for pg in root.iter('page'):
        out.append('  <page file="%s" w="%s" h="%s">' % (pg.get('file'), pg.get('w'), pg.get('h')))
        for s in pg.iter('sprite'):
            attrs = ' '.join('%s="%s"' % (k, v) for k, v in s.attrib.items())
            out.append('    <sprite %s/>' % attrs)
        out.append('  </page>')
    out.append('</sprite_definitions>')
    txt = '\r\n'.join(out) + '\r\n'
    open(os.path.join(ST, f), 'wb').write(txt.encode('ascii'))
    a = {s.get('name'): dict(s.attrib) for s in root.iter('sprite')}
    b = {s.get('name'): dict(s.attrib) for s in ET.parse(os.path.join(ST, f)).getroot().iter('sprite')}
    assert a == b, f
for c in CULT:
    for n in ('stratpage_dlva_01.tga', 'sharedpage_dlva_01.tga'):
        dst = os.path.join(ST, c, 'interface', n); os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(os.path.join(U, n), dst)
        live = os.path.join(U, c, 'interface', n)
        if os.path.exists(live): base['ui/%s/interface/%s' % (c, n)] = sha(live)
json.dump(base, open(os.path.join(HERE, 'BASE.json'), 'w'), indent=1)
print('staged', sum(len(fs) for _, _, fs in os.walk(ST)), 'files; replaced live files', len(base))
