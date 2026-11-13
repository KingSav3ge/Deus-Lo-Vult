"""Finite source inventory for Factions. Does not rename or copy game assets."""
import collections
import hashlib
import json
import os
import re
import stat
import sys
import xml.etree.ElementTree as ET
from pathlib import Path, PurePosixPath

HERE = Path(__file__).absolute().parent
REPO = Path(r'C:\Users\ian_c\Documents\DLVA\Deus-Lo-Vult')
FP = Path(r'C:\Users\ian_c\Documents\Codex\2026-11-02\task\fp-standard-faction-ids-20261112')
LIB = Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\Medieval 2 Total War Modding')
BASE = Path(r'C:\Users\ian_c\Documents\DLVA\work\beta-integration-20261109\builds\1180-beta-20261109-02\payload')
PROJ = HERE.parent / 'basic-levy-complete-asset-support-20261110/ASSET-PROJECTION-222.json'
READS, ANCESTORS = {}, set()


def meta(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def nofollow(p):
    p = Path(p).absolute()
    assert '..' not in p.parts
    for q in [*reversed(p.parents), p]:
        key = str(q).casefold()
        if key not in ANCESTORS:
            s = q.lstat()
            assert not stat.S_ISLNK(s.st_mode)
            assert not getattr(s, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            ANCESTORS.add(key)
    return p


def take(p, expected=None):
    p = nofollow(p)
    raw = p.read_bytes()
    m = meta(raw)
    if expected:
        assert m == {k: expected[k] for k in ['bytes', 'sha256']}, str(p)
    if str(p) in READS:
        assert READS[str(p)] == m, 'Input drift: ' + str(p)
    READS[str(p)] = m
    return raw


def load(p):
    return json.loads(take(p))


def target(raw):
    s = raw.replace('\\', '/').strip()
    assert s and not s.startswith('/') and ':' not in s and '..' not in PurePosixPath(s).parts
    return s if s.casefold().startswith('data/') else 'data/' + s


def path_key_tokens(path, keys):
    """Lexical hint only. Never a rename instruction or ownership inference."""
    return [k for k in keys if re.search(r'(?<![a-z0-9])' + re.escape(k) + r'(?![a-z0-9])', path.casefold())]


def blocks(raw, keyword):
    # Keep original byte spans and line numbers; no serialization or substitutions.
    text = raw.decode('latin1')
    starts = list(re.finditer(r'(?m)^' + keyword + r'[ \t]+([^\r\n;]+)', text))
    out = []
    for i, match in enumerate(starts):
        end = starts[i + 1].start() if i + 1 < len(starts) else len(text)
        body = text[match.start():end]
        active = '\n'.join(line.split(';', 1)[0] for line in body.splitlines())
        out.append({'name': match.group(1).strip(), 'line': text.count('\n', 0, match.start()) + 1,
                    'offset': match.start(), 'bytes': end - match.start(), 'sha256': hashlib.sha256(body.encode('latin1')).hexdigest(),
                    'active': active})
    return out


def fields(active, name):
    return re.findall(r'(?m)^' + re.escape(name) + r'[ \t]+([^\n]+)', active)


def token_list(value):
    return [x.strip() for x in value.split(',') if x.strip()]


def main():
    output_names = ['PER-KEY-MANIFEST.json', 'ASSET-PROVIDERS.json', 'MODEL-RECORDS.json', 'SUMMARY.json', 'SOURCE-READSET.json']
    assert all(not (HERE / name).exists() for name in output_names), 'Existing output; inspect rather than rerun.'
    catalogue_path = FP / 'proposal/config/faction-id-aliases-v1.json'
    catalogue = load(catalogue_path)
    delivery = load(FP / 'DELIVERY-MANIFEST.json')
    cat_pin = next(x for x in delivery['files'] if x['path'] == 'proposal/config/faction-id-aliases-v1.json')
    take(catalogue_path, cat_pin)
    source_receipt = load(FP / 'SOURCE-RECEIPT.json')
    for item in source_receipt['files']:
        if item['capture'].endswith('faction-display-names.json'):
            take(FP / item['capture'], item)
    rows = catalogue['factions']
    keys = [r['native_slot_key'] for r in rows]
    proposed = [r['project_id'] for r in rows]
    assert len(keys) == len(set(keys)) == len(set(proposed)) == 93
    assert sum(a != b for a, b in zip(keys, proposed)) == 44
    bykey = {k: {'native_key': k, 'candidate_from_Factions_catalogue': r['project_id'],
                 'target_native_key_pinned': False, 'display_name': r['source_record']['display_name'],
                 'registry_references': r['source_record'].get('registry_reference_ids', []),
                 'faction_descriptor': None, 'owned_units': [], 'era_memberships': [], 'model_palette_references': [],
                 'character_model_groups': [], 'strategy_texture_references': [], 'banner_texture_references': [],
                 'EDB_faction_predicates': [], 'implicit_UI_paths': [], 'lexical_path_hints': [], 'assets': set()}
             for k, r in zip(keys, rows)}
    plan_path = REPO / 'profiles/1180-observed/BUILD-INPUTS.json'
    plan = load(plan_path)
    projection = load(PROJ)
    pins = load(REPO / 'profiles/1180-basic650-towns2-source/ASSET-TARGET-PINS.json')
    assert projection['file_count'] == len(projection['files']) == len(pins) == 222
    expected_assets = {x['path'].casefold(): x for x in pins}
    stage = {}
    for x in projection['files']:
        t = target(x['target'])
        assert t.casefold() not in stage
        assert {k: x[k] for k in ['bytes', 'sha256']} == {k: expected_assets[t.casefold()][k] for k in ['bytes', 'sha256']}
        take(Path(x['physical_path']), x)
        stage[t.casefold()] = x
    assets, models = {}, {}
    plan_fold = collections.defaultdict(list)
    for t, entry in plan['files'].items():
        plan_fold[t.casefold()].append((t, entry))

    def asset(raw, *, rehash_base=False):
        if not raw or raw == '0':
            return None
        t = target(raw)
        if t not in assets:
            providers = []
            if t.casefold() in stage:
                x = stage[t.casefold()]
                providers.append({'kind': 'admitted_222_projection', 'target_spelling': x['target'], 'physical_path': x['physical_path'],
                                  'bytes': x['bytes'], 'sha256': x['sha256'], 'physical_hash_verified': True})
            for pt, entry in plan_fold.get(t.casefold(), []):
                p = {'kind': 'observed_build_plan', 'target_spelling': pt, 'bytes': entry['bytes'], 'sha256': entry['sha256'],
                     'source': entry.get('source'), 'physical_hash_verified': False,
                     'qualification': 'Historical plan provider, not current installed state or guaranteed precedence over admitted additions.'}
                if entry.get('source', {}).get('provider') == 'repository':
                    p['declared_source_path'] = str(REPO / entry['source']['path'])
                elif entry.get('source', {}).get('provider') == 'original_donor_backup':
                    p['provider_root'] = 'UNRESOLVED_EXPLICIT_ORIGINAL_DONOR_BACKUP_ARGUMENT'
                bp = BASE / pt
                if bp.is_file():
                    nofollow(bp)
                    p['isolated_build_path'] = str(bp)
                    p['isolated_build_size'] = bp.stat().st_size
                    p['isolated_build_hash_verified'] = False
                providers.append(p)
            alternatives = []
            if not providers:
                # Record candidates without asserting an engine fallback rule.
                for spelling in [t + '.texture', t.rsplit('.', 1)[0] + '.texture']:
                    for pt, e in plan_fold.get(spelling.casefold(), []):
                        alternatives.append({'target': pt, 'bytes': e['bytes'], 'sha256': e['sha256'], 'native_resolution_unverified': True})
            assets[t] = {'reference': raw, 'target': t, 'providers': providers,
                         'compiled_texture_candidates_not_resolved': alternatives,
                         'status': 'PROVIDER_LISTED' if providers else 'NO_EXACT_PROVIDER_IN_CAPTURED_INPUTS',
                         'reference_case_differs_from_listed_target': any(p['target_spelling'] != t for p in providers)}
        if rehash_base:
            for p in assets[t]['providers']:
                if p.get('isolated_build_path') and not p.get('isolated_build_hash_verified'):
                    bp = Path(p['isolated_build_path'])
                    p['isolated_build_actual'] = meta(take(bp))
                    p['isolated_build_hash_verified'] = p['isolated_build_actual'] == {k: p[k] for k in ['bytes', 'sha256']}
        return t

    def add(k, path, rehash=False):
        t = asset(path, rehash_base=rehash)
        if t:
            bykey[k]['assets'].add(t)
        return t

    profile = REPO / 'profiles/1180-basic650-towns2-source/payload/data'
    edu_raw = take(profile / 'export_descr_unit.txt', {'bytes': 641989, 'sha256': 'e9cf091460e0a4b332d17e664b3ac7fea5a0932c2b0c03ed7f918ece6e743f3a'})
    db_raw = take(profile / 'unit_models/battle_models.modeldb', {'bytes': 2309442, 'sha256': '7cb4ccffbddbbb496f75631cd41e960a35b1785186ed6aa8ae49ff9dfd9a46dc'})
    sys.path.insert(0, str(LIB / 'main'))
    from unittransfer import modeldb
    db = modeldb.parse_text(db_raw.decode('latin1'))
    assert db.to_text().encode('latin1') == db_raw and len(db.entries) == 995
    for mod in list(sys.modules.values()):
        path = getattr(mod, '__file__', None)
        if path and str(LIB / 'main/unittransfer').casefold() in str(path).casefold():
            take(Path(path))
    model_index = {e.name.casefold(): e for e in db.entries}
    for e in db.entries:
        models[e.name] = {'raw_record_sha256': hashlib.sha256(e.raw.encode('latin1')).hexdigest(),
                          'meshes': e.mesh_files(), 'skeletons': e.skeletons(), 'weapon_skeletons': e.weapon_skeletons()}
        for kind, textures in [('main', e.main_textures), ('attachment', e.attach_textures)]:
            for ix, tex in enumerate(textures):
                if tex.faction.casefold() in bykey:
                    k = tex.faction.casefold()
                    bykey[k]['model_palette_references'].append({'model': e.name, 'kind': kind, 'index': ix,
                        'faction_spelling': tex.faction, 'texture': tex.texture, 'normal': tex.normal, 'sprite': tex.sprite})
                    for path in [*e.mesh_files(), tex.texture, tex.normal, tex.sprite]:
                        add(k, path)
    units = blocks(edu_raw, 'type')
    assert len(units) == 503
    missing_models = []
    for u in units:
        owners = [k for x in fields(u['active'], 'ownership') for k in token_list(x)]
        dictionary = fields(u['active'], 'dictionary')[0].strip()
        model_refs = [x.split(',')[0].strip() for x in fields(u['active'], 'soldier')]
        model_refs += [x.strip() for x in fields(u['active'], 'officer')]
        model_refs += [v for x in fields(u['active'], 'armour_ug_models') for v in token_list(x)]
        for owner in owners:
            if owner not in bykey:
                continue
            bykey[owner]['owned_units'].append({'type': u['name'], 'definition_sha256': u['sha256'], 'line': u['line'],
                'dictionary': dictionary, 'model_references': list(dict.fromkeys(model_refs)), 'mount': fields(u['active'], 'mount')})
            for mr in set(model_refs):
                if mr.casefold() not in model_index:
                    missing_models.append({'owner': owner, 'unit': u['name'], 'model': mr})
            for family in ['units', 'unit_info']:
                filename = '#' + dictionary + '.tga' if family == 'units' else dictionary + '_info.tga'
                t = f'data/ui/{family}/{owner}/{filename}'
                bykey[owner]['implicit_UI_paths'].append({'unit': u['name'], 'dictionary': dictionary, 'role': family,
                    'expected_path': t, 'basis': 'Existing project path convention; exact dictionary case retained. Native fallback not asserted.',
                    'provider_record': add(owner, t)})
        for match in re.finditer(r'(?m)^era\s+(\d+)\s+([^\n]+)', u['active']):
            for owner in token_list(match.group(2)):
                if owner in bykey:
                    bykey[owner]['era_memberships'].append({'unit': u['name'], 'era': int(match.group(1))})

    def descriptor(name):
        item = plan['files']['data/' + name]
        assert item['source']['provider'] == 'repository'
        return take(REPO / item['source']['path'], item['source'])

    faction_raw = descriptor('descr_sm_factions.txt')
    faction_blocks = blocks(faction_raw, 'faction')
    assert {f['name'].split(',', 1)[0].strip() for f in faction_blocks} == set(keys)
    for f in faction_blocks:
        k = f['name'].split(',', 1)[0].strip()
        obj = {name: fields(f['active'], name) for name in ['culture', 'symbol', 'rebel_symbol', 'loading_logo', 'standard_index', 'logo_index', 'small_logo_index']}
        obj.update({'line': f['line'], 'offset': f['offset'], 'block_sha256': f['sha256'],
                    'complete_faction_header': f['name'], 'header_qualifiers_require_Factions_review': ',' in f['name']})
        bykey[k]['faction_descriptor'] = obj
        for name in ['symbol', 'rebel_symbol', 'loading_logo']:
            for path in obj[name]:
                add(k, path, rehash=True)
    strat_raw = descriptor('descr_model_strat.txt')
    for b in blocks(strat_raw, 'type'):
        shared_paths = []
        for line in b['active'].splitlines():
            m = re.match(r'(?:model_\w+|shadow_model_\w+)\s+([^,\s]+\.(?:cas|mesh|spr))', line, re.I)
            if m:
                shared_paths.append(m.group(1))
        for m in re.finditer(r'(?m)^texture\s+([^,\n]+),\s*([^\n]+)', b['active']):
            owner, path = m.group(1).strip(), m.group(2).strip()
            if owner.casefold() in bykey:
                k = owner.casefold()
                bykey[k]['strategy_texture_references'].append({'type': b['name'], 'faction_spelling': owner, 'texture': path,
                    'type_block_line': b['line'], 'model_paths': shared_paths})
                for path in [*shared_paths, path]:
                    add(k, path)
    char_raw = descriptor('descr_character.txt')
    for b in blocks(char_raw, 'type'):
        groups = re.split(r'(?m)^faction\s+', b['active'])[1:]
        for group in groups:
            first, _, rest = group.partition('\n')
            for owner in token_list(first):
                if owner in bykey:
                    bykey[owner]['character_model_groups'].append({'character_type': b['name'], 'strat_models': fields(rest, 'strat_model'),
                        'battle_models': fields(rest, 'battle_model'), 'source_type_line': b['line']})
    banner_raw = descriptor('descr_banners_new.xml')
    banner_xml = ET.fromstring(banner_raw)
    for banner in banner_xml.iter('Banner'):
        shared = [v for key, v in banner.attrib.items() if key.endswith('Mesh')]
        for tex in banner.iter('Texture'):
            owner = tex.get('Faction', '')
            if owner.casefold() in bykey:
                k = owner.casefold()
                bykey[k]['banner_texture_references'].append({'banner': banner.get('Name'), 'faction_spelling': owner,
                    'attributes': dict(tex.attrib), 'mesh_paths': shared})
                for path in shared + [v for attr, v in tex.attrib.items() if attr.endswith('Map')]:
                    add(k, path)
    edb = descriptor('export_descr_buildings.txt').decode('latin1')
    active_edb = '\n'.join(x.split(';', 1)[0] for x in edb.splitlines())
    for match in re.finditer(r'\bfactions\s*\{([^}]*)\}', active_edb):
        values = token_list(match.group(1))
        line = active_edb.count('\n', 0, match.start()) + 1
        for owner in values:
            if owner in bykey:
                bykey[owner]['EDB_faction_predicates'].append({'line': line, 'clause': match.group(0), 'qualification': 'Source predicate only, not current recruitment availability.'})
    # Paths are hints distinct from explicit faction fields. Do not rewrite these automatically.
    for p in sorted(set(plan['files']) | {x['target'] for x in projection['files']}):
        if not p.startswith('data/') or not any(x in p.casefold() for x in ['ui/', 'texture', 'models_strat/', 'banners/', 'loading_screen/']):
            continue
        for k in path_key_tokens(p, keys):
            bykey[k]['lexical_path_hints'].append(p)
            add(k, p)
    for obj in bykey.values():
        obj['assets'] = sorted(obj['assets'])
    collisions = [{'old_key': a, 'candidate': b, 'candidate_is_another_current_native_key': b in keys}
                  for a, b in zip(keys, proposed) if a != b and b in keys]
    summary = {'schema': 'dlva-faction-asset-id-dependency-summary/1', 'status': 'INVENTORY_COMPLETE_NATIVE_MIGRATION_TARGETS_PENDING',
        'catalogue_ref': catalogue['source_ref'], 'catalogue_path': str(catalogue_path), 'catalogue_pin': READS[str(catalogue_path)],
        'catalogue_is_aliases_first_not_final_native_migration': True, 'native_keys': len(keys), 'candidate_key_changes': 44,
        'model_records': len(db.entries), 'unit_definitions': len(units), 'provider_references': len(assets),
        'provider_status_counts': dict(collections.Counter(x['status'] for x in assets.values())),
        'case_variant_reference_count': sum(x['reference_case_differs_from_listed_target'] for x in assets.values()),
        'staged_assets_rehashed': len(stage), 'source_files_read': len(READS), 'model_references_missing_from_EDU_graph': missing_models,
        'target_namespace_overlap_hazards': collisions,
        'case_and_format_rules': ['Preserve observed key/path case until Factions specifies exact canonical spellings and engine handling is tested.',
            'Case-fold joins in this inventory are candidates for review, not evidence of engine case insensitivity.',
            'BMDB is length-prefixed Latin-1 serialization; faction tag byte lengths must be updated by its parser/writer.',
            'Banner XML faction spellings include title-case forms; keep those observations distinct from lower-case EDU ownership.',
            'EDU dictionary/unit/model IDs are separate from faction IDs. Shared texture/model filenames must not be blindly rewritten.',
            'Implicit UI paths are faction directories plus dictionary filenames, not proof that a fallback or a compiled texture resolves.',
            'Cycles/overlaps require simultaneous namespace migration and collision checks, not cascading string replacements.'],
        'exclusions': ['No movie-field write or movie/consumer inventory.', 'No scripts, save records, engine binaries, installed target, live logs or protection controls inspected.',
            'No global native consumer closure, complete rendering graph, historical acceptance or engine-key admissibility claimed.',
            'No raw model, texture, UI, library or production file rewritten or copied.'],
        'next_required_input': 'Factions final native/display migration map and exact target source pins, with asset-component ownership boundaries. Current project IDs are not final native approval.',
        'castle_asset_obligation': 'Separate request received at task-3/priority-castles-1180-27/ASSETS-REQUEST-THREE-CASTLES.json; reviewed in a distinct packet, not included here.'}
    out = {'PER-KEY-MANIFEST.json': {'schema': 'dlva-faction-asset-id-dependencies/1', 'factions': list(bykey.values())},
           'ASSET-PROVIDERS.json': {'schema': 'dlva-faction-id-asset-provider-inventory/1', 'assets': assets},
           'MODEL-RECORDS.json': {'schema': 'dlva-faction-id-model-index/1', 'models': models}, 'SUMMARY.json': summary,
           'SOURCE-READSET.json': {'files': [{'path': p, **m} for p, m in sorted(READS.items())], 'nofollow_paths_checked': len(ANCESTORS)}}
    for name, obj in out.items():
        with (HERE / name).open('x', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps(obj, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({k: v for k, v in summary.items() if k in ['status', 'native_keys', 'candidate_key_changes', 'model_records', 'unit_definitions', 'provider_references', 'provider_status_counts', 'source_files_read', 'case_variant_reference_count']}))


if __name__ == '__main__':
    main()
