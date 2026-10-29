"""Verify the native guild integration candidate without external dependencies."""
import hashlib
import json
import re
import struct
import sys
from pathlib import Path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def text(data):
    if data.startswith((b'\xff\xfe', b'\xfe\xff')):
        return data.decode('utf-16')
    try:
        return data.decode('utf-8-sig')
    except UnicodeDecodeError:
        return data.decode('cp1252')


def clean(value):
    return '\n'.join(re.split(r';(?=(?:[^\"]*\"[^\"]*\")*[^\"]*$)', line, maxsplit=1)[0]
                     for line in value.splitlines())


def run(root):
    manifest = json.loads((root / 'INTEGRATION-MANIFEST.json').read_text())
    original, expected = manifest['baseline_active_data_sha256'], manifest['active_data_sha256']
    actual = {p.relative_to(root / 'data').as_posix(): sha(p.read_bytes())
              for p in (root / 'data').rglob('*') if p.is_file()}
    checks = {}
    checks['all_candidate_native_file_hashes_match'] = actual == expected
    checks['all_377_V8_files_retained'] = len(original) == 377 and set(original) <= set(actual)
    checks['baseline_data_seal_matches_published_V8'] = sha(json.dumps(original,sort_keys=True,separators=(',',':')).encode()) == '8671ec0090f1ce499747bfb3e6c45aa4194e87569683e6cfc82b744bf64a1f48'
    religion = manifest.get('religion_module')
    additions = {'export_descr_guilds.txt'}
    allowed_changes = {'export_descr_buildings.txt', 'text/export_buildings.txt'}
    if religion:
        additions |= {'descr_religions_lookup.txt'} | {p['path'] for p in religion['pips'].values()}
        allowed_changes |= {'descr_religions.txt', 'text/religions.txt'} | set(religion['region_transforms'])
    checks['only_declared_native_module_files_added'] = set(actual) - set(original) == additions
    changed = {k for k in original if actual.get(k) != original[k]}
    checks['changes_limited_to_declared_native_modules'] = (
        'export_descr_buildings.txt' in changed and changed <= allowed_changes)
    checks['all_other_baseline_bytes_preserved'] = all(actual[k] == value for k, value in original.items() if k not in changed)
    checks['map_geometry_factions_scenario_and_personalities_exact'] = all(actual[k] == original[k] for k in [
        'world/maps/base/map_regions.tga',
        'world/maps/campaign/Ascendance_Editing/descr_strat.txt', 'descr_sm_factions.txt', 'descr_campaign_ai_db_ex.xml'])
    checks['original_building_and_localization_prefixes_exact'] = all(
        sha((root / 'data' / name).read_bytes()[:length]) == original[name]
        for name, length in manifest['baseline_prefix_lengths'].items())
    edb = clean(text((root / 'data/export_descr_buildings.txt').read_bytes()))
    faction = clean(text((root / 'data/descr_sm_factions.txt').read_bytes()))
    units = clean(text((root / 'data/export_descr_unit.txt').read_bytes()))
    guild = clean(text((root / 'data/export_descr_guilds.txt').read_bytes()))
    building_ids = re.findall(r'(?m)^\s*building\s+(\w+)', edb)
    checks['unique_buildings_with_three_smithing_chains'] = len(building_ids) == len(set(building_ids)) == (120 if religion else 119) and {
        'guild_axesmiths_guild', 'guild_spearsmiths_guild', 'guild_macesmiths_guild'} <= set(building_ids)
    depth = 0
    braces_ok = True
    for char in re.sub(r'"(?:\\.|[^"\\])*"', '', edb):
        depth += (char == '{') - (char == '}')
        braces_ok = braces_ok and depth >= 0
    checks['native_building_braces_balanced'] = braces_ok and depth == 0
    levels = set(building_ids)
    for value in re.findall(r'(?m)^\s*levels\s+([^\r\n{]+)', edb):
        levels.update(value.split())
    guild_ids = re.findall(r'(?m)^\s*Guild\s+(\w+)\s*$', guild)
    trigger_ids = re.findall(r'(?m)^\s*Trigger\s+(\w+)\s*$', guild)
    checks['guild_and_trigger_ids_unique'] = len(guild_ids) == len(set(guild_ids)) == 19 and len(trigger_ids) == len(set(trigger_ids)) > 0
    checks['guild_building_references_resolve'] = set(re.findall(r'(?m)^\s*building\s+(\w+)', guild)) <= set(building_ids)
    checks['guild_action_targets_resolve'] = set(re.findall(r'(?m)^\s*Guild\s+(\w+)\s+\w+\s+-?\d+', guild)) <= set(guild_ids) | {'all', 'this'}
    unit_ids = {value.strip() for value in re.findall(r'(?m)^\s*type[ \t]+([^\r\n]+)', units)}
    checks['guild_unit_conditions_resolve'] = {value.strip().strip('"') for value in re.findall(r'(?m)\bUnitType\s+([^\r\n]+)', guild)} <= unit_ids
    checks['guild_building_conditions_resolve'] = set(re.findall(r'\b(?:SettlementBuildingFinished|SettlementBuildingExists)\s*(?:=\s*)?(\w+)', guild)) <= levels
    faction_ids = set(re.findall(r'(?m)^\s*faction\s+(\w+)', faction))
    checks['93_factions_preserved_and_guild_actor_conditions_resolve'] = len(faction_ids) == 93 and set(re.findall(r'\bFactionType\s*(?:=\s*)?(\w+)', guild)) <= faction_ids
    checks['no_unbound_custom_counter_conditions_installed'] = 'I_CompareCounter' not in guild
    keys = re.findall(r'(?m)^\{([^}\r\n]+)\}', text((root / 'data/text/export_buildings.txt').read_bytes()))
    required = {prefix + kind + suffix for kind in ['axesmiths_guild', 'spearsmiths_guild', 'macesmiths_guild']
                for prefix in ['', 'm_', 'gm_'] for suffix in ['', '_desc', '_desc_short']}
    checks['all_27_smithing_level_localization_keys_present_once'] = all(keys.count(key) == 1 for key in required)
    status = json.loads((root / 'reports/integration-status.json').read_text())
    checks['staged_and_quarantined_program_counts_match'] = status['modules']['economic_guilds']['accepted_triggers'] == len(trigger_ids) and status['modules']['economic_guilds']['quarantined_triggers'] == len(json.loads((root / 'reports/guild-trigger-quarantine.json').read_text()))
    checks['runtime_and_binary_import_limits_explicit'] = manifest['runtime_tested'] is False and manifest['binary_assets_imported'] is False and status['runtime_tested'] is False
    if religion:
        descriptor = text((root / 'data/descr_religions.txt').read_bytes())
        order = re.search(r'(?s)religions\s*\{([^}]*)\}', descriptor)[1].split()
        checks['twelve_native_religions_keep_six_original_indices'] = order == religion['native_order'] and order[:6] == ['catholic', 'orthodox', 'islam', 'judaism', 'pagan', 'heretic'] and len(order) == len(set(order)) == 12
        transform = religion['descriptor_transform']
        restored = descriptor.removesuffix(transform['appendix']).replace(transform['insertion'], '', 1).encode(transform['encoding'])
        checks['original_religion_descriptor_restores_exactly'] = sha(restored) == original['descr_religions.txt']
        checks['lookup_order_matches_native_indices'] = (root / 'data/descr_religions_lookup.txt').read_text().split() == order
        labels = text((root / 'data/text/religions.txt').read_bytes())
        checks['all_twelve_religions_have_exactly_one_localized_name'] = all(len(re.findall(r'(?m)^\{' + re.escape(name) + r'\}', labels)) == 1 for name in order)
        pips_ok = True
        for name, item in religion['pips'].items():
            raw = (root / 'data' / item['path']).read_bytes()
            pips_ok = pips_ok and raw[2] == 2 and raw[16] == 24 and struct.unpack_from('<HH', raw, 12) == (16, 16) and sha(raw) == item['sha256']
            block = re.search(r'religion\s+' + re.escape(name) + r'\s*\{([^}]*)\}', descriptor)
            pips_ok = pips_ok and bool(block and item['path'] in block[1])
        checks['seven_generated_pips_are_real_24bit_uncompressed_TGAs_and_paths_resolve'] = pips_ok and len(religion['pips']) == 7
        shares_ok = True
        for rel, item in religion['region_transforms'].items():
            raw = (root / 'data' / rel).read_bytes()
            restored_text = text(raw)
            normalization = religion.get('normalization', {}).get('files', {}).get(rel, [])
            patches = {row['religion_line_ordinal']: row for row in normalization}
            ordinal = 0
            def restore_share(match):
                nonlocal ordinal
                index = ordinal
                ordinal += 1
                if index not in patches:
                    return match[0]
                if match[0] != patches[index]['normalized_line']:
                    raise ValueError('Normalization patch differs from candidate')
                return patches[index]['original_line']
            restored_text = re.sub(r'(?m)^[ \t]*religions[ \t]*\{[^}\r\n]*\}', restore_share, restored_text)
            for suffix in sorted(item['insertions'], key=len, reverse=True):
                restored_text = restored_text.replace(suffix, '')
            restored = restored_text.encode(item['encoding'])
            shares_ok = shares_ok and sha(restored) == original[rel]
            lines = re.findall(r'(?m)^\s*religions\s*\{([^}\r\n]*)\}', text(raw))
            shares_ok = shares_ok and len(lines) == item['region_lines']
            for line in lines:
                fields = line.split();values = {fields[i]: int(fields[i+1]) for i in range(0, len(fields), 2)}
                shares_ok = shares_ok and set(values) == set(order)
        checks['region_records_restore_exactly_after_zero_entries_and_approved_normalization'] = shares_ok
        checks['all_region_religion_distributions_total_100'] = all(sum(int(x) for x in line.split()[1::2]) == 100 for rel in religion['region_transforms'] for line in re.findall(r'(?m)^\s*religions\s*\{([^}\r\n]*)\}', text((root/'data'/rel).read_bytes())))
        checks['exactly_42_inherited_distributions_normalized_with_approval'] = religion.get('normalization', {}).get('approved_by_user') is True and religion['normalization']['changed_region_distributions'] == 42
        checks['tengrism_temple_references_registered_native_faith'] = bool(re.search(r'building\s+temple_velnias_mongols\s*\{\s*religion\s+tengriism', edb))
        checks['M2EX_requirement_and_unverified_runtime_explicit'] = religion['native_limit_without_extensions'] == 9 and religion['vanilla_executable_supported'] is False and religion['runtime_tested'] is False
    result = {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks': checks,
              'active_data_files': len(actual), 'counts': {'building_chains': len(building_ids), 'guilds': len(guild_ids), 'guild_triggers': len(trigger_ids)},
              'runtime_tested': False,
              'review_items': {'inherited_population_totals_normalized': religion.get('normalization', {}).get('changed_region_distributions', 0) if religion else 0, 'religion_slots_require_M2EX': bool(religion)}}
    print(json.dumps(result, indent=2))
    return result


if __name__ == '__main__':
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent
    sys.exit(0 if run(root)['status'] == 'PASS' else 1)
