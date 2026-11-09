#!/usr/bin/env python3
"""Check unified source bytes and inactive review attachments, without Git/game use.

This checks the declared source checkpoint, not historical truth, tool execution,
engine compatibility, remote publication authority or native playability.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
import stat
import struct
import zipfile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = 'integration/coordinator/UNIFIED-SOURCE-MANIFEST.json'
PREVIOUS_BUILD = 'reports/coordinator/history/2026.10.31.2/qualified-source/CURRENT-BUILD.json'
BASELINE = '61422607177de62a4ea4b076778196146d21be43'
J04_PACKET = '8fb4d6ffa3e9791060d283216afe5097f4bdbfaab1fba110f024f640f3d8e707'
J04_MANIFEST = 'f66b889481fa3e8492410a0414bd7f88841ff34feeece67027b378225675e299'
J04_BUILD = '3062e41dc69fde3f2a678f6d2f97fe0a893df5eeeea59d7a14904d93e40e5ef1'
GUARD_CODE = {
    'tools/run_campaign_qa.py': '3fed1e5d83a9c446e3b3e9300b2ab6dea57d14c832c8f0ff1e4aa6fe3679af4e',
    'tests/test_campaign_qa_receipts.py': 'e93df87f6f75df7a98a31a0f401104f9e915c5f0dea9a69053b29f1b17a69ee6',
}
ASSETS = {'.tga', '.hgt', '.zip', '.png', '.npz', '.dds', '.cas', '.mesh', '.texture', '.modeldb'}
UNCHANGED_NATIVE_BASELINE = {
    'commit': 'c8881a316448547b57436c8ca2e889a7af652ec4',
    'path': 'reports/coordinator/history/2026.10.31.6/CURRENT-BUILD.json',
    'bytes': 73137,
    'sha256': '093bec5ef8447c3d376bfff2392796fd338b3e577846288ed2ba9ec6476441e5',
}
POST_PORTABILITY_SOURCE_ADMISSIONS = {
    'tests/test_runtime_identity.py': {'source_patch_path': 'reports/coordinator/overnight-integration-20261109/runtime-identity-windows-symlink.patch', 'source_patch_sha256': 'df8815a5d7afd72423fec9225e818e129e20cc1b5325d1f4fb07f6d140d7c6f5', 'before': {'bytes': 11741, 'sha256': '405bb21ba93da2f513305a2834f931eb83ee83714acba7b6c8afdabc06cd4e38'}, 'after': {'bytes': 11963, 'sha256': '55acd06780fe195394abfc6bcf860ca6dbc8c0233f06186083d5ce87a473f0d6'}},
    'tools/verify_current.py': {
        'source_patch_sha256': '11b6d27e94c13a5f8978ae56debe93f10f3d69288a0d71a39a011147431f2076',
        'before': {'bytes': 14352, 'sha256': 'cbc46a0bf025c9f0735b2753fda8297e10168c8757585192aba98c48e2dac745'},
        'after': {'bytes': 14844, 'sha256': 'a710d47379f784e38a9a611bf432ba5fddd176b85034f1c9c6c93f6da92a53fe'},
    },
    'tools/build_campaign_candidates.py': {
        'commit': '827078e6179b9f9de11e93ea5fb14155347b1ee1',
        'before': {'bytes': 27516, 'sha256': 'b248a7a6e9fe3ce105617235f0464c1d067416829ea3bfa2e1d16e97ed924b11'},
        'after': {'bytes': 35213, 'sha256': '3bb6445ca3e0892905dde3f5db77ab3c0dd0e04c3bdaea634e3d6965a1324904'},
    },
    'tools/audit_campaign_build.py': {
        'commit': '827078e6179b9f9de11e93ea5fb14155347b1ee1',
        'before': {'bytes': 4762, 'sha256': '221df06c67f0c04cdb8249a132a2b83603ee2eeab7bdf82ba4694392399753b7'},
        'after': {'bytes': 5165, 'sha256': '839e9b9cd43ed45f17cf2586356a17750fdd6d097b99b1a5fc7320dd8fe1b793'},
    },
    'tests/test_faction_status_experiment.py': {
        'commit': 'c344a6f101437585016ea3100301df92183a856f',
        'before': {'bytes': 11152, 'sha256': '1500cb02157f11d374b576681b1fbe0817ddc864015873958705e5c69adf8af9'},
        'after': {'bytes': 11577, 'sha256': '5c84ee39b05b8968b62c4ae1aec25205a38515c5cbc9d15c2502ed0591ae2941'},
    },
    'tests/test_campaign_portable_receipts.py': {
        'commit': '827078e6179b9f9de11e93ea5fb14155347b1ee1',
        'before': {'bytes': 2366, 'sha256': '7cb5f54a47b93f5fb8cde9fcb66248f4e749e62b077903e0328e785a13e3476a'},
        'after': {'bytes': 2366, 'sha256': '654c7b2cb8580619749419d0298a5a7955bdb5fa4f9514ae96dcb32374f65f15'},
        'subsequent': [{
            'source_patch_sha256': '0ff176ef8e4e867c50ff8f4c7c3d503a6fe861d8f436e95776fbf323b7731fc4',
            'fingerprint': {'bytes': 2364, 'sha256': '7bc0181c85afbafac7146886d58a31c661130e56db7d094ca513647bfa300f82'},
        }],
    },
}


def require(value, message):
    if not value:
        raise ValueError(message)


def strict_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'duplicate JSON key: '+key)
            result[key] = value
        return result
    def constant(value):
        raise ValueError('nonfinite JSON value: '+value)
    def number(value):
        result = float(value)
        require(math.isfinite(result), 'nonfinite JSON number')
        return result
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant, parse_float=number)


def safe_relative(value):
    require(type(value) is str and value and '\\' not in value and '\0' not in value,
            'invalid relative path')
    p = PurePosixPath(value)
    require(not p.is_absolute() and '..' not in p.parts and ':' not in value
            and p.as_posix() == value and '.' not in p.parts, 'unsafe relative path: '+value)
    return value


def hash_record(row):
    require(type(row) is dict and type(row.get('bytes')) is int and row['bytes'] >= 0
            and type(row.get('sha256')) is str and re.fullmatch('[0-9a-f]{64}', row['sha256']),
            'invalid size/SHA256 record')
    return {'bytes': row['bytes'], 'sha256': row['sha256']}


def false_flags(obj, names):
    require(type(obj) is dict and all(obj.get(name) is False for name in names),
            'required false flags changed: '+', '.join(names))


def portability_source_record(relative, declared, actual):
    """Retain historical correction pins and admit only reviewed later bytes."""
    declared, actual = hash_record(declared), hash_record(actual)
    admission = POST_PORTABILITY_SOURCE_ADMISSIONS.get(relative)
    if admission is None:
        require(actual == declared, 'file bytes differ: '+relative)
        return None
    require(declared == admission['before'], 'historical correction pin changed: '+relative)
    if actual == admission['before']:
        return None
    if actual == admission['after']:
        if 'commit' in admission:
            return admission['commit']
        return 'source-patch:'+admission['source_patch_sha256']
    for later in admission.get('subsequent', []):
        if actual == later['fingerprint']:
            return 'source-patch:'+later['source_patch_sha256']
    require(False, 'file bytes differ: '+relative)


def selected_pending_scenarios(selection, read):
    """Check the nine selected scenarios without counting retained research files."""
    selected = selection.get('selected_bookmarks')
    require(type(selected) is list and len(selected) == 9, 'nine selected bookmarks required')
    ids, scenarios = set(), []
    for row in selected:
        require(type(row) is dict, 'selected bookmark must be an object')
        key, year = row.get('id'), row.get('year')
        require(type(key) is str and re.fullmatch(r'campaign_[0-9]{4}', key)
                and type(year) is int and key == 'campaign_'+str(year)
                and key not in ids, 'invalid or duplicate selected campaign identity')
        ids.add(key)
        scenario = read('campaigns/scenarios/'+key+'.json')
        require(type(scenario) is dict and scenario.get('id') == key
                and type(scenario.get('year')) is int and scenario['year'] == year,
                'selected campaign scenario identity differs')
        require('exact_start_date' in scenario and scenario['exact_start_date'] is None
                and 'engine_start_season' in scenario and scenario['engine_start_season'] is None
                and scenario.get('native_ready') is False
                and type(scenario.get('starting_state')) is dict
                and set(scenario['starting_state']) == {'rulers', 'holdings', 'diplomacy',
                                                       'armies', 'institutions', 'religion'}
                and all(value is None for value in scenario['starting_state'].values()),
                'campaign undecided starts/native states changed')
        scenarios.append(scenario)
    return scenarios


def unchanged_native_baseline(current, previous, declaration):
    """Inherited display labels do not imply a delta from the previous edition."""
    require(declaration == UNCHANGED_NATIVE_BASELINE, 'Unrecognized unchanged-native baseline')
    require(current.get('native_data_changed_from_previous_edition') is False,
            'Unchanged-native baseline requires an explicit false change flag')
    require(previous.get('edition') == '2026.10.31.6'
            and type(previous.get('native_data')) is dict and len(previous['native_data']) == 391
            and current.get('native_data') == previous['native_data'],
            'Native manifest differs from the qualified previous edition')
    return True


def zip_members(archive):
    result = {}
    folded = set()
    for row in archive.infolist():
        name = safe_relative(row.filename)
        mode = row.external_attr >> 16
        require(not row.is_dir() and stat.S_IFMT(mode) in (0, stat.S_IFREG)
                and not row.flag_bits & 1, 'unsafe/encrypted ZIP member: '+name)
        require(name not in result and name.casefold() not in folded, 'duplicate ZIP member: '+name)
        result[name] = row
        folded.add(name.casefold())
    return result


def stream_record(stream):
    digest = hashlib.sha256()
    size = 0
    for chunk in iter(lambda: stream.read(1024*1024), b''):
        digest.update(chunk)
        size += len(chunk)
    return {'bytes': size, 'sha256': digest.hexdigest()}


def tga_header(raw, size, dimensions=None):
    require(len(raw) >= 18, 'truncated TGA header')
    h = struct.unpack('<BBBHHBHHHHBB', raw[:18])
    require(h[1] == 0 and h[2] in (2, 10) and h[8] > 0 and h[9] > 0
            and h[10] in (24, 32), 'invalid native true-colour TGA header')
    if dimensions is not None:
        require((h[8], h[9]) == dimensions, 'native TGA dimensions changed')
    if h[2] == 2:
        require(size >= 18+h[0]+h[8]*h[9]*(h[10]//8), 'truncated native TGA pixels')
    return [h[8], h[9], h[10]]


def hgt_header(raw, size, dimensions):
    require(len(raw) >= 8, 'truncated HGT header')
    width, height = struct.unpack('<II', raw[:8])
    require((width, height) == dimensions and size == 8+4*width*height,
            'native HGT dimensions/length changed')
    return [width, height]


def verify(root=ROOT):
    root = Path(root).resolve()
    checks, details, inputs, cache = {}, {}, {}, {}
    stage = 'manifest_flags'
    def path(relative):
        relative = safe_relative(relative)
        p = root/relative
        require(p.resolve().is_relative_to(root) and not any(
            (root/Path(*PurePosixPath(relative).parts[:i])).is_symlink()
            for i in range(1, len(PurePosixPath(relative).parts)+1)), 'symlink/escaping input: '+relative)
        require(p.is_file(), 'missing file: '+relative)
        return p
    def fingerprint(relative):
        if relative not in cache:
            p = path(relative)
            with p.open('rb') as stream:
                prefix = stream.read(256)
                require(not (p.suffix.lower() in ASSETS and prefix.startswith(
                    b'version https://git-lfs.github.com/spec/v1')), 'unhydrated Git LFS payload: '+relative)
                stream.seek(0)
                cache[relative] = stream_record(stream)
            inputs[relative] = cache[relative]
        return cache[relative]
    def load(relative):
        fingerprint(relative)
        value = strict_json(path(relative).read_bytes())
        require(type(value) is dict, 'expected JSON object: '+relative)
        return value
    def match(relative, record):
        require(fingerprint(relative) == hash_record(record), 'file bytes differ: '+relative)
    def finish(name, detail=None):
        checks[name] = True
        if detail is not None:
            details[name] = detail
    try:
        m = load(MANIFEST)
        b = load('CURRENT-BUILD.json')
        require(m.get('schema') == 'dlva-unified-source-inclusion/1'
                and m.get('edition') == b.get('edition') and m.get('authoritative_branch') == b.get('branch') == 'main',
                'wrong unified manifest/edition/branch')
        false_flags(m, ['native_runtime_tested'])
        false_flags(b, ['runtime_tested', 'runtime_verified_playable'])
        naming = b.get('faction_display_names')
        region_amendment = None
        if b.get('region_map_amendment'):
            from verify_region_map_amendment import BASELINE_COMMIT, RECEIPT, REGIONS, reconstruct
            region_amendment = reconstruct(root)
            require('unchanged_native_baseline' not in m
                    and m.get('region_map_amendment') == {
                        'baseline': BASELINE_COMMIT, 'receipt': RECEIPT,
                        'owner_commit': b['region_map_amendment_owner_commit'],
                        'native_files': 391, 'changed_native_paths': region_amendment.report['changed_native_paths'],
                        'historical_windows_edition': region_amendment.build['edition']},
                    'Explicit amended-native profile differs')
        elif m.get('unchanged_native_baseline'):
            reference = m['unchanged_native_baseline']
            require(reference == UNCHANGED_NATIVE_BASELINE, 'Unrecognized unchanged-native reference')
            match(reference['path'], {'bytes': reference['bytes'], 'sha256': reference['sha256']})
            unchanged_native_baseline(b, load(reference['path']), reference)
        else:
            require(b.get('native_data_changed_from_previous_edition') is bool(naming),
                    'Native display-change flag differs')
        false_flags(b['runtime_validation'], ['map_cache_compiled', 'front_end_observed', 'faction_selection_observed',
                    'campaign_start_stable', 'battle_test_passed', 'end_turn_passed', 'save_reload_passed'])
        require(b.get('canonical_merged_components_are_not_automatically_qualified') is True
                and m.get('accepted_dependency_pin') == m['selected_sources']['dependency_tooling']
                == '0f1e52e748ecc43680b0afce5f2a24dd0b8d1354', 'dependency/qualification policy differs')
        native_choice = m['active_native_choice']
        choice_kind = ('b3_region_amendment_with_English_faction_display_names' if region_amendment
                       else 'canonical_geography_with_English_faction_display_names'
                       if naming else 'unchanged_canonical_baseline')
        choice_baseline = BASELINE_COMMIT if region_amendment else BASELINE
        require(native_choice.get('kind') == choice_kind
                and native_choice.get('baseline') == choice_baseline
                and type(native_choice.get('native_files')) is int and native_choice['native_files'] == 391,
                'active native choice changed')
        if region_amendment:
            require(native_choice.get('region_map_amendment_applied') is True
                    and native_choice.get('native_geography_changed') is True,
                    'Region amendment incorrectly declared unchanged')
        if b.get('kizilirmak_map_amendment'):
            from verify_region_map_amendment import KIZ_BASELINE_COMMIT, KIZ_RECEIPT, KIZ_OWNER_COMMIT, FEATURES
            require(region_amendment is not None
                    and region_amendment.report.get('upstream_Kizilirmak_amendment', {}).get('status')
                    == 'PASS_EXACT_B2_FEATURE_ROLLBACK'
                    and m.get('kizilirmak_map_amendment') == {
                        'baseline': KIZ_BASELINE_COMMIT, 'receipt': KIZ_RECEIPT,
                        'owner_commit': KIZ_OWNER_COMMIT, 'changed_native_paths': [FEATURES],
                        'parent_region_receipt': RECEIPT}
                    and native_choice.get('kizilirmak_map_amendment_applied') is True,
                    'Explicit Kizilirmak predecessor/profile differs')
        else:
            require(not m.get('kizilirmak_map_amendment')
                    and not native_choice.get('kizilirmak_map_amendment_applied'),
                    'Unselected Kizilirmak profile declared active')
        if b.get('greenland_surface_amendment'):
            from verify_greenland_map_amendment import BASELINE as GR_BASE, OWNER as GR_OWNER, RECEIPT as GR_RECEIPT, PROFILE as GR_PROFILE, PACKET_SHA, NAMES, NATIVE
            require(region_amendment is not None and region_amendment.report.get(
                    'upstream_Greenland_surface_amendment', {}).get('status') == 'PASS_EXACT_2C_GREENLAND_ROLLBACK'
                    and m.get('greenland_surface_amendment') == {
                        'baseline': GR_BASE, 'receipt': GR_RECEIPT, 'owner_commit': GR_OWNER,
                        'profile': GR_PROFILE, 'packet_inventory_sha256': PACKET_SHA,
                        'changed_native_paths': [NATIVE+n for n in NAMES]}
                    and native_choice.get('greenland_surface_amendment_applied') is True,
                    'Explicit Greenland predecessor/model/platform profile differs')
        else:
            require(not m.get('greenland_surface_amendment')
                    and not native_choice.get('greenland_surface_amendment_applied'),
                    'Unselected Greenland profile declared active')
        false_flags(native_choice, ['map_packet_applied'])
        false_flags(m['held_merged_map_source'], ['canonical_native_applied'])
        require(m['held_merged_map_source'].get('qualification_not_inferred_from_merge') is True,
                'merge is incorrectly treated as qualification')
        finish(stage)

        stage = 'canonical_native_391_bytes'
        previous = load(PREVIOUS_BUILD)
        native = b['native_data']
        from verify_faction_display_names import historical_native_manifest
        historical_native = historical_native_manifest(root, native)
        require(type(native) is dict and len(native) == 391 and historical_native == previous['native_data'],
                'native identity differs from preserved qualified .2 source')
        require(b.get('counts', {}).get('native_data_files') == 391
                and {p.relative_to(root/'data').as_posix() for p in (root/'data').rglob('*') if p.is_file()} == set(native),
                'native file set/count differs')
        headers = {}
        frame = b['frame']
        require(frame.get('width') == 4080 and frame.get('height') == 2040, 'native frame differs')
        dimension_map = {'map_regions.tga': (4080, 2040), 'map_features.tga': (4080, 2040),
            'map_heights.tga': (8161, 4081), 'map_climates.tga': (8161, 4081),
            'map_ground_types.tga': (8161, 4081), 'map_fog.tga': (8161, 4081),
            'map_roughness.tga': (8160, 4080), 'map_trade_routes.tga': (4080, 2040)}
        for relative, row in native.items():
            full = 'data/'+safe_relative(relative)
            match(full, row)
            if relative.startswith('world/maps/base/') and Path(relative).suffix.lower() in ('.tga', '.hgt'):
                with path(full).open('rb') as stream:
                    raw = stream.read(256)
                name = Path(relative).name
                headers[name] = (hgt_header(raw, row['bytes'], (8161, 4081)) if name.endswith('.hgt')
                                 else tga_header(raw, row['bytes'], dimension_map.get(name)))
        finish(stage, {'files': len(native), 'map_headers': headers})

        stage = 'current_contracts_and_overlay_bytes'
        region = load('REGION-COUNT-CONTRACT.json')
        physical = load('PHYSICAL-ACCESS-CONTRACT.json')
        require(region.get('frame') == b['frame'] and physical.get('dimensions') == [4080, 2040],
                'contract frame differs')
        require(fingerprint('data/world/maps/campaign/Ascendance_Editing/descr_strat.txt')['sha256'] == region['scenario_sha256'],
                'scenario differs from region contract')
        require(fingerprint(physical['mask_path'])['sha256'] == physical['mask_sha256'], 'physical mask differs')
        overlay = load(b['runtime_overlay'])
        false_flags(overlay, ['historical_bookmark_certified'])
        require(overlay.get('canonical_map') == 'CURRENT-BUILD.json' and type(overlay['files']) is dict,
                'overlay canonical identity differs')
        for relative, row in overlay['files'].items():
            match('runtime-overlay/files/'+safe_relative(relative), row)
        actual_overlay = {p.relative_to(root/'runtime-overlay/files').as_posix()
                          for p in (root/'runtime-overlay/files').rglob('*') if p.is_file()}
        require(actual_overlay == set(overlay['files']), 'overlay file set differs')
        finish(stage, {'overlay_files': len(overlay['files'])})

        stage = 'held_guard_inactive_and_exact_reference'
        held = m['held_guard']
        false_flags(held, ['independent_clearance', 'active_tool_or_test'])
        folder = safe_relative(held['folder'])
        prov = load(folder+'/PROVENANCE.json')
        require(prov.get('state') == 'HELD_REFERENCE_NOT_ACTIVE_UNIFIED_TOOLING'
                and prov.get('publication_pin') == held['publication']
                and prov.get('implementation_pin') == prov.get('publication_commit_parent') == held['implementation'],
                'held guard provenance differs')
        false_flags(prov, ['private_payload_added', 'native_execution_performed'])
        require(set(prov['active_paths_excluded']) == set(GUARD_CODE)
                and all(not (root/p).exists() and not (root/p).is_symlink() for p in GUARD_CODE),
                'held guard exists in active tools/tests')
        require(not any(p.suffix.lower() in ('.py', '.pyc', '.pyo')
                        for p in (root/folder).rglob('*') if p.is_file()), 'held reference is importable/discoverable')
        held_paths = list((root/folder).rglob('*'))
        require(not any(p.is_symlink() or p.is_file() and p.stat().st_mode & 0o111 for p in held_paths),
                'held reference contains symlink/executable file')
        rows = prov['original_source_files']
        require(type(rows) is list and len(rows) == prov['original_file_count'] == 227,
                'held source inventory count differs')
        nested = prov['nested_audit_archive']
        archive_path = folder+'/'+safe_relative(nested['path'])
        match(archive_path, nested)
        seen, archive_expected, total = set(), {}, 0
        with zipfile.ZipFile(path(archive_path)) as archive:
            members = zip_members(archive)
            for row in rows:
                original = safe_relative(row['original_path'])
                require(original not in seen and row.get('mode') == '100644'
                        and type(row.get('git_blob')) is str and re.fullmatch('[0-9a-f]{40}', row['git_blob']),
                        'duplicate/invalid held source record')
                seen.add(original)
                require(('held_path' in row) != ('held_archive_member' in row), 'held record must have one mapping')
                record = hash_record(row)
                total += record['bytes']
                if 'held_path' in row:
                    require(original in GUARD_CODE and row['sha256'] == GUARD_CODE[original]
                            and row['held_path'] == 'code/'+Path(original).name+'.txt', 'held code mapping differs')
                    target = folder+'/'+safe_relative(row['held_path'])
                    match(target, row)
                    data = path(target).read_bytes()
                else:
                    member = safe_relative(row['held_archive_member'])
                    require(member == original and member not in archive_expected, 'held archive mapping differs')
                    archive_expected[member] = record
                    require(member in members and members[member].file_size == record['bytes'], 'missing/truncated held archive member')
                    data = archive.read(member)
                    require({'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()} == record,
                            'held archive bytes differ: '+member)
                require(hashlib.sha1(('blob '+str(len(data))+'\0').encode()+data).hexdigest() == row['git_blob'],
                        'held original Git blob differs: '+original)
            require(set(members) == set(archive_expected) and len(members) == nested['members'] == 225
                    and total == prov['original_bytes'], 'held archive member set/total differs')
        require({p.relative_to(root/folder).as_posix() for p in held_paths if p.is_file()}
                == {'README.md', 'PROVENANCE.json', nested['path']}
                | {'code/'+Path(p).name+'.txt' for p in GUARD_CODE}, 'held folder has unrecorded/missing files')
        finish(stage, {'source_files': len(rows), 'archive_members': len(archive_expected)})

        stage = 'optional_J04_bytes_and_once_only_baseline'
        optional = m['optional_J04']
        false_flags(optional, ['apply_to_unified_source', 'promotable', 'native_tested'])
        require(optional.get('apply_once_never_stack') is True and optional.get('only_baseline') == BASELINE
                and optional.get('baseline_build_sha256') == J04_BUILD
                and optional.get('packet_sha256') == J04_PACKET and optional.get('manifest_sha256') == J04_MANIFEST,
                'J04 baseline/hash/once-only policy changed')
        folder = safe_relative(optional['folder'])
        inventory = load(folder+'/CONTENTS.json')
        false_flags(inventory, ['native_activation'])
        require(inventory.get('candidate_commit') == optional['implementation']
                and inventory.get('intended_candidate_relative_path') == folder
                and inventory.get('kind') == 'unpromoted_review_attachment_only', 'J04 inventory identity differs')
        require(type(inventory['files']) is dict and set(inventory['files']) == {
            p.relative_to(root/folder).as_posix() for p in (root/folder).rglob('*') if p.is_file()
            and p.relative_to(root/folder).as_posix() != 'CONTENTS.json'}, 'J04 attachment file set differs')
        source_only = b.get('source_distribution', {}).get('kind') == 'hydrated_git_checkout'
        for relative, record in inventory['files'].items():
            if source_only and relative == 'DLVA-J04-conservative-old-world.zip':
                continue
            match(folder+'/'+safe_relative(relative), record)
        candidate = load(folder+'/CANDIDATE.json')
        require(fingerprint(folder+'/CANDIDATE.json')['sha256'] == J04_MANIFEST
                and candidate.get('baseline_commit') == BASELINE and candidate.get('baseline_build_sha256') == J04_BUILD,
                'J04 candidate identity differs')
        false_flags(candidate, ['promotable', 'native_runtime_tested'])
        packet = folder+'/DLVA-J04-conservative-old-world.zip'
        if source_only:
            # A completed optional archive is retained by immutable identity only.
            # Source checkout never needs to hydrate or unpack it for the editor.
            p = path(packet)
            record = hash_record(inventory['files']['DLVA-J04-conservative-old-world.zip'])
            with p.open('rb') as stream:
                head = stream.read(256)
                if head.startswith(b'version https://git-lfs.github.com/spec/v1'):
                    pointer = re.fullmatch(rb'version https://git-lfs.github.com/spec/v1\noid sha256:([0-9a-f]{64})\nsize ([0-9]+)\n', head)
                    require(pointer is not None and p.stat().st_size == len(head)
                            and pointer[1].decode() == record['sha256'] == J04_PACKET
                            and int(pointer[2]) == record['bytes'], 'held archive pointer identity differs')
                else:
                    stream.seek(0)
                    require(stream_record(stream) == record and record['sha256'] == J04_PACKET,
                            'retained archive bytes differ')
            require(set(candidate['maps']) == {'map_heights.tga', 'map_heights.hgt', 'map_roughness.tga'}
                    and all(row['before_sha256'] == historical_native['world/maps/base/'+name]['sha256']
                            for name, row in candidate['maps'].items()), 'held packet baseline differs')
            finish(stage, {'attachment_files': len(inventory['files']),
                           'historical_packet_sha256': J04_PACKET, 'archive_hydration_required': False,
                           'archive_unpacked': False, 'applied': False})
        else:
            require(fingerprint(packet)['sha256'] == J04_PACKET, 'J04 packet differs')
            with zipfile.ZipFile(path(packet)) as archive:
                members = zip_members(archive)
                expected = {'CANDIDATE.json'} | {'data/world/maps/base/'+n for n in candidate['maps']}
                require(set(candidate['maps']) == {'map_heights.tga', 'map_heights.hgt', 'map_roughness.tga'}
                        and set(members) == expected, 'J04 ZIP member set differs')
                require(archive.read('CANDIDATE.json') == path(folder+'/CANDIDATE.json').read_bytes(), 'J04 ZIP manifest differs')
                for name, row in candidate['maps'].items():
                    member = 'data/world/maps/base/'+name
                    require(row['before_sha256'] == historical_native['world/maps/base/'+name]['sha256'], 'J04 requires different historical baseline bytes')
                    with archive.open(member) as stream:
                        actual = stream_record(stream)
                    require(actual == hash_record({'bytes': row['bytes'], 'sha256': row['after_sha256']}), 'J04 ZIP terrain bytes differ')
            finish(stage, {'attachment_files': len(inventory['files']), 'ZIP_members': len(members), 'applied': False})

        stage = 'readiness_provenance_and_correction_limits'
        provenance = load(m['source_library_provenance'])
        require(provenance.get('source_reference_only') is True, 'source library is not reference-only')
        false_flags(provenance, ['runtime_input', 'new_Library_access_or_rehash', 'source_library_is_runtime_installation'])
        false_flags(provenance['public_contract'], ['dependency_closure_verified'])
        readiness = load(m['readiness_addendum'])
        require(readiness.get('physical_Escape_pause_respected') is True
                and readiness.get('metadata_and_Library_pauses_unchanged') is True, 'readiness pauses changed')
        false_flags(readiness['readiness'], ['loose_base_is_clean_control', 'unchanged_control_launch_proposal_allowed_now',
                                           'clean_baseline_or_restoration_plan_reviewed'])
        correction = m['coordinator_correction']
        require(fingerprint('tools/audit_native_trait_closure.py')['sha256'] == correction['corrected_tool_sha256']
                and fingerprint('tests/test_native_trait_features.py')['sha256'] == correction['corrected_test_sha256'],
                'coordinator trait correction differs')
        scenarios = selected_pending_scenarios(load('config/campaign-bookmarks.json'), load)
        require(m['null_fields'] == {'starting_state': 54, 'actual_dates': 9, 'engine_seasons': 9}, 'null-state counts differ')
        finish(stage)

        if 'source_portability_correction' in m:
            stage = 'retained_user_merged_J04_reference'
            retained = path('regional-maps/old-world-conservative-v2/evidence/DLVA-J04-conservative-old-world.zip')
            with retained.open('rb') as stream:
                first = stream.read(256)
                if first.startswith(b'version https://git-lfs.github.com/spec/v1'):
                    require(first == ('version https://git-lfs.github.com/spec/v1\noid sha256:' +
                        J04_PACKET + '\nsize 28549964\n').encode(), 'merged retained J04 pointer differs')
                else:
                    stream.seek(0)
                    require(stream_record(stream) == {'bytes': 28549964, 'sha256': J04_PACKET},
                            'merged retained J04 archive identity differs')
            finish(stage)
            stage = 'portable_source_correction_and_retained_windows_hold'
            correction = m['source_portability_correction']
            require(correction['baseline'] == m.get('portability_baseline', m['prior_canonical_main'])
                    and correction['editor_diagnostic_owner_pin'] == m['selected_sources']['editor_diagnostics'],
                    'source correction provenance differs')
            false_flags(correction, ['Windows_execution_rerun',
                                     'symlink_privileges_or_security_changed', 'native_files_changed'])
            require(set(correction['files']) == {'tools/build_campaign_candidates.py',
                    'tools/audit_campaign_build.py', 'tools/verify_current.py',
                    'tests/test_faction_status_experiment.py', 'tests/test_campaign_portable_receipts.py'},
                    'source correction file set differs')
            for relative, record in correction['files'].items():
                portability_source_record(relative, record, fingerprint(relative))
            require(set(correction['unchanged_capture_files']) == {'tests/test_runtime_identity.py'},
                    'capture preservation file set differs')
            for relative, record in correction['unchanged_capture_files'].items():
                admitted = portability_source_record(relative, record, fingerprint(relative))
                if admitted is not None:
                    admission = POST_PORTABILITY_SOURCE_ADMISSIONS[relative]
                    require(fingerprint(admission['source_patch_path'])['sha256']
                            == admission['source_patch_sha256'],
                            'capture capability source patch differs')
            identity = m['windows_identity_correction']
            require(correction['runtime_identity_guard_changed'] is True
                    and identity['reviewer_snapshot_sha256'] ==
                    '0255bc204d8e7dcbd54156a013915640334ee4756cd4302247005d50ef3fd586'
                    and identity['Windows_full_suite_qualified'] is False
                    and identity['cross_API_Windows_change_time_guaranteed'] is False,
                    'identity correction provenance or boundary differs')
            require(set(identity['files']) == {'tools/capture_runtime_identity.py',
                    'tests/test_runtime_identity_stat_guard.py'}, 'identity correction files differ')
            for relative, record in identity['files'].items():
                match(relative, record)
            for relative, record in m['editor_source_preflight']['files'].items():
                match(relative, record)
            require(fingerprint(correction['patch'])['sha256'] == correction['patch_sha256'],
                    'source correction patch differs')
            windows = load(m['windows_validation_status'])
            require(windows['tested_source_commit'] == correction['baseline']
                    and windows['existing_run']['tests'] == 467
                    and windows['existing_run']['failures'] == 5
                    and windows['existing_run']['errors'] == 43
                    and windows['existing_run']['errors_by_class'] == {
                        'UnicodeEncodeError': 35, 'ValueError': 5, 'OSError': 3}
                    and windows['current_edition'] == (region_amendment.build['edition']
                        if region_amendment else m['edition'])
                    and windows['current_edition_Windows_validation'] == 'NOT_RUN',
                    'historical Windows failure or current unrun state differs')
            false_flags(windows, ['native_game_tested'])
            if windows.get('qualified_naming_source'):
                qualified = windows['qualified_naming_source']
                require(qualified['commit'] == 'c3c65620efc9f6dae44c2a634983bab413c43160'
                        and qualified['Windows_checks'] == {
                            'naming_tests': 19, 'source_checks': 25, 'naming_checks': 5,
                            'editor_asset_checks': 6, 'map_refinement_checks': 8,
                            'runtime_map_reconstruction_checks': 18}
                        and qualified['full_Windows_suite_claimed'] is False
                        and qualified['user_observation']['text'] == 'Map and English labels load correctly'
                        and qualified['user_observation']['tool_observed'] is False
                        and qualified['user_observation']['receipt_sha256'] ==
                            'a19414a581803d7da7ceb9b0d05576b493b4a09a8730c498e1008e60ea2500ab'
                        and windows['desktop_backup_performed'] is True
                        and windows['desktop_cutover_performed'] is True
                        and windows['desktop_cutover_source_commit'] ==
                            'e39441e0552e20cfdfa2eb29151af509b75e2e60',
                        'Scoped naming qualification or completed stable cutover evidence differs')
            else:
                false_flags(windows, ['desktop_backup_performed', 'desktop_cutover_performed'])
            finish(stage)
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, struct.error, zipfile.BadZipFile, RuntimeError) as error:
        checks[stage] = False
        details['error'] = {'check': stage, 'message': str(error)}
    return {'status': 'PASS' if checks and all(checks.values()) else 'FAIL', 'checks': checks,
            'details': details, 'inputs': inputs, 'native_runtime_tested': False, 'promotable': False,
            'scope': 'Read-only source bytes, metadata and inactive attachment integrity; no Git, guard, map or game execution.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = verify(args.root)
    text = json.dumps(result, indent=2, allow_nan=False)+'\n'
    if args.output:
        output = args.output.resolve()
        require(output not in {(args.root.resolve()/p).resolve() for p in result['inputs']}, 'output would overwrite an input')
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text)
    print(text, end='')
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
