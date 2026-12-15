
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
import xml.etree.ElementTree as ET

from modeldb import add_faction, find_model, tex_sections

CAMPAIGN = 'world/maps/campaign/imperial_campaign/'
BASE = 'world/maps/base/'
PILOTS = {
    'upemba_communities': {
        'donor': 'daju', 'name': 'Upemba Communities', 'short': 'Upemba', 'seat': 'Sanga',
        'region': 'DLVA8_EA_Angola_Zambia_01_Region', 'xy': (2871, 70), 'rgb': (235, 186, 103),
        'colour': (151, 86, 53), 'unit': ('ME Bodyguard', 'ME Spear Militia', 'ME Archer Militia'),
        'ai': 'comfortable mao', 'label': 'asc_type_highland_defender', 'token': 'Sanga',
        'description': 'Start at Sanga in the Upemba Depression. The communities around Lake Kisale built a livelihood around the wetlands and maintained links with settlements along the Lualaba. Protect the opening settlement and build ties with its neighbours.',
        'strength': 'A compact settlement and local infantry can defend the approaches to Sanga.',
        'weakness': 'A single starting settlement leaves a small treasury and recruitment base.', 'unit_label': 'Spear Militia',
    },
    'mowachaht_yuquot': {
        'donor': 'mikmaq_communities', 'name': 'Mowachaht of Yuquot', 'short': 'Mowachaht', 'seat': 'Yuquot',
        'region': 'DLVA8_Fraser_Interior_South_District_Region', 'xy': (626, 1093), 'rgb': (44, 244, 49),
        'colour': (39, 109, 127), 'unit': ('Aztec Bodyguard', 'Americas Spear Warriors', 'Americas Bowmen'),
        'ai': 'sailor mao', 'label': 'asc_dlva_mikmaq', 'token': 'Yuquot',
        'description': 'Start in the Mowachaht homeland at Yuquot on Nootka Island. The protected harbour connects the village to fishing grounds and to communities along the coast. Keep the port and village secure while finding partners among the neighbouring communities.',
        'strength': 'The protected harbour can support fishing and coastal trade.',
        'weakness': 'The community begins with one settlement and a small field force.', 'unit_label': 'Spear Warriors',
    },
}
PK = re.compile(r'(?m)^faction[ \t]+(\w+),')
REGION = re.compile(r'(?m)^[ \t]+region[ \t]+(\S+)')
MOD = 'Deus_Lo_Vult_Ascendance_Beta_1180'

def one(pattern, text):
    matches = list(re.finditer(pattern, text))
    if len(matches) != 1:
        raise ValueError((pattern, len(matches)))
    return matches[0]

def change(text, match, replacement):
    return text[:match.start()] + replacement + text[match.end():]

def eol(text):
    return '\r\n' if '\r\n' in text else '\n'

def digest(data):
    return hashlib.sha256(data).hexdigest()

class Stage:
    def __init__(self, data):
        self.data = data
        self.base = {}
        self.output = {}
        self.dependencies = {}

    def existing(self, rel):
        if rel not in self.base:
            self.base[rel] = (self.data / rel).read_bytes()
        return self.base[rel]

    def read(self, rel, encoding='latin-1'):
        return self.existing(rel).decode(encoding)

    def update(self, rel, text, encoding='latin-1'):
        value = text.encode(encoding)
        if self.existing(rel) != value:
            self.output[rel] = value

    def new(self, rel, value):
        assert not (self.data / rel).exists() and rel not in self.output, rel
        self.output[rel] = value

    def sourced(self, rel):
        value = self.existing(rel)
        self.dependencies[rel] = digest(value)
        return value

    def effective(self, rel):
        return self.output[rel] if rel in self.output else self.existing(rel)

def faction_blocks(text):
    parts = re.split(r'(?m)(?=^faction[ \t]+\w+\b)', text)
    return parts, {re.match(r'^faction[ \t]+(\w+)', block)[1]: block for block in parts[1:]}

def add_faction_registry(stage, pilots):
    rel = 'descr_sm_factions.txt'
    previous = stage.read(rel)
    _, registered = faction_blocks(previous)
    new = previous
    for name, spec in pilots.items():
        assert name not in registered
        donor = registered[spec['donor']]
        # Banner meshes and campaign character models use the existing regional templates.
        f = re.split(r'(?m)^;', donor, maxsplit=1)[0]
        f = change(f, one(r'(?m)^faction[ \t]+\w+', f), 'faction\t' + name)
        for key, value in (
            ('primary_colour', 'red %d, green %d, blue %d' % tuple(spec['colour'])),
            ('secondary_colour', 'red %d, green %d, blue %d' % tuple(round(x * .65) for x in spec['colour'])),
            ('logo_index', 'FACTION_LOGO_BB_' + name.upper()),
            ('small_logo_index', 'SMALL_FACTION_LOGO_BB_' + name.upper()),
            ('loading_logo', 'loading_screen/symbols/symbol128_' + name + '.tga'),
            ('prefers_naval_invasions', 'no'),
        ):
            f = change(f, one(rf'(?m)^{key}[ \t]+[^\r\n]+', f), f'{key}\t{value}')
        new += '\r\n; DLVA community campaign start\r\n' + f.rstrip('\r\n') + '\r\n'
    stage.update(rel, new)
    settings = stage.read('descr_ex.txt')
    cap = one(r'(?m)^max_factions[ \t]+(\d+)[ \t]*(?=\r?$)', settings)
    assert int(cap[1]) == len(registered)
    stage.update('descr_ex.txt', change(settings, cap, f'max_factions {len(registered) + len(pilots)}'))
    return len(registered)

def clone_campaign_bindings(stage, pilots):
    bindings = {}
    for rel, pattern, kind in (
        ('descr_model_strat.txt', r'(?m)^(texture[ \t]+)(\w+)([ \t]*,[^\r\n]+)(\r?\n)', 'strat_textures'),
        ('descr_banners_new.xml', r'(?m)^([ \t]*<[a-zA-Z]+[ \t]+Faction=")(\w+)("[^\r\n]*)(\r?\n)', 'battle_banners'),
    ):
        text = stage.read(rel)
        counts = Counter()
        def clone(m):
            dupe = ''
            for pid, spec in pilots.items():
                if m[2] == spec['donor']:
                    counts[pid] += 1
                    dupe += m[1] + pid + m[3] + m[4]
            return m[0] + dupe
        result = re.sub(pattern, clone, text)
        assert set(counts) == set(pilots), (rel, counts)
        if rel.endswith('.xml'):
            ET.fromstring(result)
        stage.update(rel, result)
        bindings[kind] = dict(counts)
    rel = 'descr_character.txt'
    text = stage.read(rel)
    counts = Counter()
    def character_clone(m):
        body = ''
        for pid, spec in pilots.items():
            if m[1] == spec['donor']:
                counts[pid] += 1
                body += '\r\nfaction\t\t\t' + pid + m[2]
        return m[0] + body
    result = re.sub(r'(?m)^faction[ \t]+(\w+)([ \t]*\r?\n(?:(?![ \t]*\r?\n|faction\b|type\b|;)[^\r\n]*\r?\n)*)', character_clone, text)
    assert set(counts) == set(pilots)
    stage.update(rel, result)
    bindings['character_bindings'] = dict(counts)
    accents = stage.read('descr_sounds_accents.txt')
    for pid, spec in pilots.items():
        m = one(rf'(?m)^[ \t]*factions[ \t]+[^\r\n]*\b{spec["donor"]}\b[^\r\n]*', accents)
        accents = change(accents, m, m[0] + ', ' + pid)
    stage.update('descr_sounds_accents.txt', accents)
    return bindings

class Tga:
    def __init__(self, raw):
        self.width, self.height, bpp, self.flags = struct.unpack_from('<HHBB', raw, 12)
        self.stride = bpp // 8
        i = 18 + raw[0]
        need = self.width * self.height * self.stride
        assert raw[1] == 0 and self.stride in (3, 4)
        if raw[2] == 2:
            self.pixels = raw[i:i+need]
        elif raw[2] == 10:
            self.pixels = bytearray()
            while len(self.pixels) < need:
                opcode = raw[i]
                i += 1
                count = (opcode & 127) + 1
                size = self.stride if opcode & 128 else count * self.stride
                self.pixels.extend(raw[i:i+size] * (count if opcode & 128 else 1))
                i += size
        else:
            raise ValueError(raw[2])
        assert len(self.pixels) == need

    def rgba(self, x, y):
        if not (0 <= x < self.width and 0 <= y < self.height):
            return 0, 0, 0, 0
        x = self.width - 1 - x if self.flags & 16 else x
        y = y if self.flags & 32 else self.height - 1 - y
        i = (y * self.width + x) * self.stride
        b, g, r = self.pixels[i:i+3]
        a = self.pixels[i+3] if self.stride == 4 else 255
        return r, g, b, a

    def game_rgb(self, x, y):
        return self.rgba(x, self.height - 1 - y)[:3]

def write_tga(width, height, pixels):
    header = struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, width, height, 32, 40)
    return header + bytes(v for r, g, b, a in pixels for v in (b, g, r, a))

def safe_heirs(stage, scene, pilots):
    region, feature, ground = (
        Tga(stage.sourced(BASE + 'map_' + name + '.tga')) for name in ('regions', 'features', 'ground_types')
    )
    hgt = stage.sourced(BASE + 'map_heights.hgt')
    width, rows = struct.unpack_from('<II', hgt)
    assert (width, rows) == (2*region.width+1, 2*region.height+1) and len(hgt)==8+4*width*rows
    def height_at(x, y):
        return struct.unpack_from('<f', hgt, 8+4*(y*width+x))[0]
    occupied = {tuple(map(int, xy)) for xy in re.findall(r'\bx[ \t]+(\d+),[ \t]*y[ \t]+(\d+)', scene)}
    occupied.update(tuple(map(int, xy)) for xy in re.findall(r'(?m)^(?:watchtower|fort)[ \t]+(\d+)[ \t]+(\d+)', scene))
    heirs = {}
    positions = [(0,-1), (0,1), (1,0), (-1,0), (1,-1), (-1,-1), (1,1), (-1,1),
                 (0,-2), (0,2), (2,0), (-2,0)]
    positions += sorted(((dx, dy) for dx in range(-5, 6) for dy in range(-5, 6)
                         if (dx, dy) != (0, 0) and (dx, dy) not in positions),
                        key=lambda pos: pos[0] ** 2 + pos[1] ** 2)
    for pid, pilot in pilots.items():
        x, y = pilot['xy']
        assert region.game_rgb(x, y) == (0, 0, 0)
        if pilot.get('port_xy'):
            assert region.game_rgb(*pilot['port_xy']) == (255, 255, 255)
        for dx, dy in positions:
            xx, yy = x+dx, y+dy
            if (0 <= xx < region.width and 0 <= yy < region.height
                and (xx, yy) not in occupied and region.game_rgb(xx, yy) == tuple(pilot['rgb'])
                and feature.game_rgb(xx, yy) == (0, 0, 0)
                and height_at(2*xx, 2*yy) > 0
                and ground.game_rgb(2*xx, 2*yy) in ((0, 128, 0), (96, 160, 64), (128, 128, 64), (101, 124, 0), (0, 64, 0), (0, 128, 128), (0, 100, 0), (160, 120, 80), (0, 192, 0))):
                heirs[pid] = (xx, yy)
                occupied.add((xx, yy))
                break
        if pid not in heirs:
            raise ValueError((pilot['seat'], [(x+dx,y+dy,region.game_rgb(x+dx,y+dy),feature.game_rgb(x+dx,y+dy),height_at(2*(x+dx),2*(y+dy)),ground.game_rgb(2*(x+dx),2*(y+dy))) for dx,dy in positions]))
    return heirs

def scene_owners(text):
    start = text.index('start of regions section')
    parts = tuple(PK.finditer(text[:start]))
    result = {}
    for index, match in enumerate(parts):
        end = parts[index+1].start() if index + 1 < len(parts) else start
        for key in REGION.findall(text[match.end():end]):
            assert key not in result
            result[key] = match[1]
    return result

def edit_scene(stage, pilots, initial, expected_scene):
    rel = CAMPAIGN + 'descr_strat.txt'
    scene = stage.read(rel)
    assert digest(stage.existing(rel)) == expected_scene
    before = scene_owners(scene)
    heirs = safe_heirs(stage, scene, pilots)
    slave = one(r'(?ms)^faction[ \t]+slave,.*?(?=^faction[ \t]+\w+,)', scene)
    new_slave = slave[0]
    specs = {}
    for pid, spec in pilots.items():
        assert before[spec['region']] == 'slave'
        province = one(rf'(?m)^[ \t]+region[ \t]+{spec["region"]}[ \t]*$', new_slave)
        first = new_slave.rfind('\nsettlement\n', 0, province.start()) + 1
        last = new_slave.index('\n}\n', province.end()) + 3
        block = new_slave[first:last]
        assert block.startswith('settlement\n{\n') and len(REGION.findall(block)) == 1
        new_slave = new_slave[:first] + new_slave[last:]
        x, y = spec['xy']
        hx, hy = heirs[pid]
        rebel_id = re.escape(spec.get('current_sub_faction', 'apachean'))
        rebel = one(rf'(?m)^character[ \t]+sub_faction {rebel_id},[^\n]*\bx {x}, y {y}\n(?:(?:traits|army|unit)\b[^\n]*\n)+', new_slave)
        old_units = re.findall(r'(?m)^unit[ \t]+(.+?)[ \t]+exp\b', rebel[0])
        if 'current_actor' in spec:
            assert f', {spec["current_actor"]},' in rebel[0] and old_units == spec['current_units']
        else:
            assert 1 <= len(old_units) <= 20
        new_slave = change(new_slave, rebel, '')
        creator = one(r'(?m)^([ \t]*faction_creator[ \t]+)\w+', block)
        block = change(block, creator, creator[1] + pid)
        primary, successor = spec['token'] + '_Elder', spec['token'] + '_Deputy'
        lines = [f'faction {pid}, {spec["ai"]}', f'ai_label\t\t{spec["label"]}', 'denari 3000', '', block.rstrip('\n'), '']
        for name, title, age, place, units in ((primary,'leader',44,(x,y),spec['unit']),
                                              (successor,'heir',26,(hx,hy),spec['unit'][:1])):
            lines.extend([f'character\t{name}, named character, male, {title}, age {age}, x {place[0]}, y {place[1]}',
                          f'traits Faction{title} 1 , LoyaltyStarter 1 , ReligionStarter 1', 'army'])
            lines.extend(f'unit\t\t{unit}\t\texp {int(i == 0)} armour 0 weapon_lvl 0' for i, unit in enumerate(units))
            lines.append('')
        specs[pid] = '\n'.join(lines) + '\n'
    result = change(scene, slave, new_slave)
    first_region = one(r'(?m)^;[^\n]*start of regions section[^\n]*$', result)
    result = result[:first_region.start()] + ''.join(specs.values()) + result[first_region.start():]
    playable = one(r'(?ms)^playable\n.*?(?=^end\n)', result)
    unlockable = one(r'(?ms)^unlockable\n.*?(?=^end\n)', result)
    nonplayable = one(r'(?ms)^nonplayable\n.*?(?=^end\n)', result)
    roster = [entry for group in (playable, unlockable, nonplayable) for entry in group[0].split()[1:]]
    assert len(roster) == len(set(roster)) == initial
    result = change(result, playable, playable[0] + ''.join(f'\t{pid}\n' for pid in pilots))
    after = scene_owners(result)
    assert len(before) == len(after) == 950
    assert {k: after[k] for k in before if before[k] != after[k]} == {p['region']: k for k,p in pilots.items()}
    assert [x for x in PK.findall(result) if x not in pilots] == PK.findall(scene)
    assert result.split('start of regions section', 1)[1] == scene.split('start of regions section', 1)[1]
    stage.update(rel, result)
    return heirs

def add_campaign_text(stage, pilots):
    desc_names = 'descr_names.txt'
    text = stage.read(desc_names)
    for pid, spec in pilots.items():
        key = spec['token']
        text += (f'\r\nfaction: {pid}\r\n\tcharacters\r\n\t\t{key}_Elder\r\n\t\t{key}_Deputy'
                 f'\r\n\t\t{key}_Delegate\r\n\tsurnames\r\n\t\tof_{key}\r\n\twomen\r\n\t\t{key}_Representative\r\n')
    stage.update(desc_names, text)
    dirs = [root for root in ('text/english/', 'text/') if (stage.data / root / 'expanded.txt').exists()]
    assert 'text/english/' in dirs
    existing_titles = stage.read('text/english/campaign_descriptions.txt', 'utf-16')
    for root in dirs:
        for filename in ('names.txt', 'expanded.txt', 'campaign_descriptions.txt'):
            rel = root + filename
            if not (stage.data / rel).is_file():
                assert root != 'text/english/', rel
                continue
            src = stage.read(rel, 'utf-16')
            nl = eol(src)
            added = {}
            for pid, spec in pilots.items():
                token, suffix = spec['token'], pid.upper()
                short, full = spec['short'], spec['name']
                if filename == 'names.txt':
                    seat = spec['seat']
                    added.update({f'{token}_{a}': f'{a} of {seat}' for a in ('Elder','Deputy','Delegate','Representative')})
                    added[f'of_{token}'] = f'of {seat}'
                elif filename == 'campaign_descriptions.txt':
                    added[f'IMPERIAL_CAMPAIGN_{suffix}_TITLE'] = full
                    added[f'IMPERIAL_CAMPAIGN_{suffix}_DESCR'] = spec['description']
                else:
                    donor = spec['donor'].upper()
                    entries = dict(re.findall(r'(?m)^\{(\w+)\}([^\r\n]*)',src))
                    donor_short = entries[donor]
                    donor_full = one(rf'(?m)^\{{IMPERIAL_CAMPAIGN_{donor}_TITLE\}}([^\r\n]+)', existing_titles)[1]
                    for k,v in entries.items():
                        if k not in (donor, 'ST_'+donor) and not k.startswith('EMT_'+donor+'_') and not k.endswith('_'+donor):
                            continue
                        adjusted = k.replace(donor, suffix)
                        added[adjusted] = v.replace(donor_full, full).replace(donor_short, short)
                    added.update({f'{suffix}_{k.upper()}': spec[k] for k in ('strength','weakness')})
                    added[f'{suffix}_UNIT'] = spec['unit_label']
                    added[f'EMT_{suffix}_FACTION_LEADER_TITLE'] = 'Community Leader'
                    added[f'EMT_{suffix}_FACTION_HEIR_TITLE'] = 'Deputy'
                    added[f'EMT_{suffix}_FACTION_LEADER'] = 'The Community Leader'
                    added[f'EMT_{suffix}_FACTION_HEIR'] = 'The Deputy'
                    added[f'EMT_{suffix}_FACTION_LEADER_NAME'] = '%S'
                    added[f'EMT_{suffix}_FACTION_HEIR_NAME'] = '%S'
                    added[f'EMT_{suffix}_FORMER_FACTION_LEADER_TITLE'] = 'Community Leader'
            assert added and not (set(re.findall(r'(?m)^\{(\w+)\}',src)) & added.keys()), (filename, set(re.findall(r'(?m)^\{(\w+)\}',src)) & added.keys())
            out = src + ('' if src.endswith('\n') else nl) + nl + ''.join('{'+k+'}'+v+nl for k,v in added.items())
            assert stage.existing(rel).startswith(b'\xff\xfe')
            stage.update(rel, out, 'utf-16')
    rel = CAMPAIGN + 'descr_win_conditions.txt'
    src = stage.read(rel)
    nl = eol(src)
    for pid,p in pilots.items():
        src += nl + nl.join([pid, f'hold_regions {p["region"]}', 'take_regions 12',
                              f'short_campaign hold_regions {p["region"]}', 'take_regions 5', ''])
    stage.update(rel, src)

def roster_and_models(stage, pilots):
    rel = 'export_descr_unit.txt'
    tabs = re.split(r'(?m)(?=^type[ \t]+)', stage.read(rel))
    bindings = {}
    models_needed = {pid:set() for pid in pilots}
    for i, block in enumerate(tabs):
        unit = re.match(r'^type[ \t]+([^\r\n]+)', block)
        if not unit:
            continue
        unit = unit[1].strip()
        for pid, spec in pilots.items():
            if unit not in spec['unit']:
                continue
            ownership = one(r'(?m)^(ownership[ \t]+)([^;\r\n]+)', block)
            assert spec['donor'] in [x.strip() for x in ownership[2].split(',')]
            block = change(block, ownership, ownership[0].rstrip() + ', ' + pid)
            dictionary = one(r'(?m)^dictionary[ \t]+(\w+)', block)[1]
            bindings[f'{pid}/{unit}'] = dict(owner=pid, dictionary=dictionary, donor=spec['donor'])
            for source in re.findall(r'(?m)^(?:soldier|officer|armour_ug_models)[ \t]+([^;\r\n]+)', block):
                models_needed[pid].update(t.strip() for t in source.split(',') if re.fullmatch(r'\s*[A-Za-z_][A-Za-z0-9_]*\s*',t))
            for part in ('units', 'unit_info'):
                pattern = (rf'^#{dictionary}(?:_ug\d+)?(?: \[[a-z]\])?\.tga$' if part=='units'
                           else rf'^{dictionary}(?:_ug\d+)?_info\.tga$')
                sources = sorted(f for f in (stage.data / 'ui' / part / spec['donor']).iterdir() if re.match(pattern,f.name,re.I))
                assert sources, (pid, unit, part)
                for src in sources:
                    stage.new(f'ui/{part}/{pid}/{src.name}', stage.sourced(src.relative_to(stage.data).as_posix()))
            tabs[i] = block
    assert len(bindings) == sum(len(p['unit']) for p in pilots.values())
    stage.update(rel, ''.join(tabs))
    rel = 'unit_models/battle_models.modeldb'
    archive = stage.read(rel)
    model_records = {}
    for pid, names in models_needed.items():
        donor = pilots[pid]['donor']
        for model in sorted(names):
            off = find_model(archive, model)
            if off is None:
                raise ValueError((pid, model, 'missing'))
            for _,_,count,rows,_ in tex_sections(archive, off):
                assert not count or donor in {e[0] for e in rows}, (model, donor)
            archive, result = add_faction(archive, model, pid, [donor])
            assert 'missing' not in result and 'added-from-' + donor in result, (model, result)
            assert all(not n or pid in {e[0] for e in rows} for _,_,n,rows,_ in tex_sections(archive,find_model(archive, model)))
            model_records[f'{pid}/{model}'] = result
    stage.update(rel, archive)
    rel = 'export_descr_buildings.txt'
    edb = stage.read(rel)
    recruit = Counter()
    def permit(m):
        existing = {token.strip() for token in m[2].split(',')}
        additions = [pid for pid, spec in pilots.items() if m[1] in spec['unit'][1:] and spec['donor'] in existing]
        if not additions:
            return m[0]
        trimmed = m[2].rstrip()
        assert trimmed.endswith(',')
        recruit.update(f'{pid}/{m[1]}' for pid in additions)
        prefix = m[0][:m.start(2)-m.start(0)]
        return prefix + trimmed + ' ' + ', '.join(additions) + ',' + (m[2][len(trimmed):] or ' ') + '}'
    result = re.sub(r'(?m)^[ \t]*recruit_pool[ \t]+"([^"]+)"[^\r\n]*?\brequires[ \t]+factions[ \t]*\{([^}\r\n]+)\}', permit, edb)
    assert set(recruit) == {f'{pid}/{unit}' for pid, spec in pilots.items() for unit in spec['unit'][1:]}
    stage.update(rel, result)
    return dict(units=bindings, models=model_records, recruit_pool_lines=dict(recruit))

def ui_assets(stage, pilots, atlas_suffix):
    def recolour(rgba, colour):
        r,g,b,a = rgba
        if a == 0:
            return 0,0,0,0
        return tuple(round(0.72*x + 0.28*y) for x,y in zip((r,g,b),colour)) + (a,)

    for which, prefix, filename in (
        ('strategy','FACTION_LOGO_BB_',f'stratpage_dlva_community_{atlas_suffix}.tga'),
        ('shared','SMALL_FACTION_LOGO_BB_',f'sharedpage_dlva_community_{atlas_suffix}.tga'),
    ):
        rel = f'ui/{which}.sd.xml'
        text = stage.read(rel)
        root = ET.fromstring(text)
        entries = {sprite.attrib['name']:(page.attrib['file'], sprite.attrib) for page in root.iter('page') for sprite in page}
        width, height = max(256, 1 << (len(pilots) * 72 + 3).bit_length()), 128
        pixels = [(0,0,0,0)] * (width*height)
        sprites = []
        at = 4
        for pid, pilot in pilots.items():
            page, s = entries[prefix + pilot['donor'].upper()]
            source = Tga(stage.sourced('ui/' + page))
            ox,oy,w,h = (int(s[k]) for k in ('x','y','w','h'))
            assert at+w < width and h+4 < height
            logo = [recolour(source.rgba(ox+x,oy+y),pilot['colour']) for y in range(h) for x in range(w)]
            assert sum(x[3] > 32 for x in logo) > w*h//10
            for y in range(h):
                p=(y+4)*width+at
                pixels[p:p+w]=logo[y*w:(y+1)*w]
            sprites.append(f'    <sprite name="{prefix+pid.upper()}" x="{at}" y="4" w="{w}" h="{h}" alpha="1"/>')
            at += w+4
            if which == 'strategy':
                scale = min(106/w, 118/h)
                nw,nh = round(w*scale),round(h*scale)
                x0,y0 = (128-nw)//2,(128-nh)//2
                loading = [(0,0,0,0)]*16384
                for y in range(nh):
                    p=(y+y0)*128+x0
                    loading[p:p+nw] = [logo[min(h-1,int(y/scale))*w+min(w-1,int(x/scale))] for x in range(nw)]
                stage.new(f'loading_screen/symbols/symbol128_{pid}.tga', write_tga(128,128,loading))
        assert len(sprites)==len(pilots)
        nl = eol(text)
        end = one(r'(?m)^</sprite_definitions>',text)
        tag = nl.join([f'  <page file="{filename}" w="{width}" h="{height}">', *sprites, '  </page>', ''])
        result = text[:end.start()] + tag + text[end.start():]
        ET.fromstring(result)
        stage.update(rel,result)
        stage.new('ui/'+filename,write_tga(width,height,pixels))

    for pid, pilot in pilots.items():
        for size, dimensions in [('24',(32,41)),('48',(59,59))]:
            for variant in ('','_grey','_roll','_select'):
                group = f'menu/symbols/fe_buttons_{size}/symbol{size}_'
                original = Tga(stage.sourced(f'{group}{pilot["donor"]}{variant}.tga'))
                assert (original.width,original.height) == dimensions
                pixels = [original.rgba(x,y) for y in range(original.height) for x in range(original.width)]
                if variant != '_grey':
                    pixels = [recolour(rgba,pilot['colour']) for rgba in pixels]
                assert any(x[3]>100 for x in pixels)
                stage.new(f'{group}{pid}{variant}.tga',write_tga(*dimensions,pixels))

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('mod',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('expected_scene')
    parser.add_argument('pilots',nargs='+')
    parser.add_argument('--profiles',type=Path)
    parser.add_argument('--atlas-suffix',default='pilots')
    args=parser.parse_args()
    assert args.mod.name==MOD and not args.out.exists()
    stage=Stage(args.mod/'data')
    profiles = PILOTS if args.profiles is None else json.loads(args.profiles.read_text(encoding='utf-8'))
    assert re.fullmatch(r'[a-z0-9_]+', args.atlas_suffix)
    assert len(set(args.pilots)) == len(args.pilots) and set(args.pilots) <= profiles.keys()
    pilots={pid:profiles[pid] for pid in args.pilots}
    initial=add_faction_registry(stage,pilots)
    binds=clone_campaign_bindings(stage,pilots)
    heirs=edit_scene(stage,pilots,initial,args.expected_scene)
    add_campaign_text(stage,pilots)
    proof=roster_and_models(stage,pilots)
    ui_assets(stage,pilots,args.atlas_suffix)
    output=args.out
    output.mkdir()
    manifest={}
    for rel,data in stage.output.items():
        src=stage.base.get(rel)
        dest=output/'data'/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
        manifest[rel]={'before':digest(src) if src is not None else None,'after':digest(data),'bytes':len(data)}
    receipt={'status':'staged','data_root':str(stage.data),'factions':list(pilots),'starting_faction_count':initial,
             'faction_count':initial+len(pilots),'heirs':heirs,'seat_owners':{p['seat']:pid for pid,p in pilots.items()},
             'compatibility_templates':{pid:p['donor'] for pid,p in pilots.items()}, 'native_bindings':binds,
             'roster_bindings':proof, 'files':manifest,
             'protected':stage.dependencies}
    (output/'MANIFEST.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in receipt.items() if k not in ('files','protected','roster_bindings')},indent=2))
    print(f'{len(manifest)} files staged with full before and after digests.')

if __name__=='__main__':
    main()

