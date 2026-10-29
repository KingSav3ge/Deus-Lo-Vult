"""Register the donor's missing religions and generated native TGA symbols.

Preserves the six V8 religion indices and every existing population share.
Twelve religions require an M2EX build with expanded religion support.
"""
import argparse
import hashlib
import json
import re
import struct
import zipfile
from pathlib import Path

from integrate_reconciliation import append_text, building_records, decode, digest, inventory, write_csv, DONOR_SHA, PREFIX

OLD = ['catholic', 'orthodox', 'islam', 'judaism', 'pagan', 'heretic']
NEW = ['shia', 'oriental', 'tengriism', 'spirit', 'sun', 'protestant']
LABELS = {'shia': 'Shia Islam', 'oriental': 'Oriental Orthodox', 'tengriism': 'Tengrism',
          'spirit': 'Local spirit traditions', 'sun': 'Sun worship', 'protestant': 'Protestant'}
ZERO_SUFFIX = ''.join(' ' + name + ' 0' for name in NEW)


def descriptor(data):
    value, encoding = decode(data)
    match = re.search(r'(?s)religions\s*\{([^}]*)\}', value)
    if match is None or match[1].split() != OLD:
        raise ValueError('Unexpected baseline religion order')
    ending = '\r\n' if '\r\n' in value else '\n'
    insertion = ''.join('\t' + name + ending for name in NEW)
    at = match.end() - 1
    appendix = ''.join(ending + 'religion ' + name + ending + '{' + ending +
                       '\tpip_path ui/pips/pip_' + name + '.tga' + ending + '}' + ending for name in NEW)
    value = value[:at] + insertion + value[at:] + appendix
    return value.encode(encoding), {'insertion': insertion, 'appendix': appendix, 'encoding': encoding}


def region_zeros(data):
    value, encoding = decode(data)
    counts = {'region_lines': 0, 'inherited_non100_totals': 0, 'insertions': {}}
    def replace(match):
        pairs = match[2].split()
        if len(pairs) % 2:
            raise ValueError('Malformed region religion shares')
        shares = {pairs[i]: int(pairs[i + 1]) for i in range(0, len(pairs), 2)}
        if len(shares) != len(pairs) // 2 or set(shares) - set(OLD + NEW):
            raise ValueError('Unexpected source religion identity')
        if any(n < 0 or n > 100 for n in shares.values()):
            raise ValueError('Invalid religion percentage')
        counts['region_lines'] += 1
        counts['inherited_non100_totals'] += sum(shares.values()) != 100
        suffix = ''.join(' ' + name + ' 0' for name in OLD + NEW if name not in shares)
        counts['insertions'][suffix] = counts['insertions'].get(suffix, 0) + 1
        return match[1] + match[2] + suffix + match[3]
    value = re.sub(r'(?m)^([ \t]*religions[ \t]*\{)([^}\r\n]*)(\})', replace, value)
    if not counts['region_lines']:
        raise ValueError('No region religion lines')
    return value.encode(encoding), dict(counts, encoding=encoding)


def validate_pip(raw):
    if len(raw) < 18 or raw[0] != 0 or raw[1] != 0 or raw[2] != 2 or raw[16] != 24:
        raise ValueError('Native religion pip must be a 24-bit uncompressed true-colour TGA')
    if struct.unpack_from('<HH', raw, 12) != (16, 16) or len(raw) < 18 + 16 * 16 * 3:
        raise ValueError('Native religion pip must be 16 by 16')


def register(candidate, assets, reference, donor_zip):
    candidate = candidate.resolve()
    manifest_path = candidate / 'INTEGRATION-MANIFEST.json'
    manifest = json.loads(manifest_path.read_text())
    if inventory(candidate / 'data') != manifest['active_data_sha256']:
        raise ValueError('Candidate changed since its recorded inventory')
    if manifest.get('religion_module'):
        raise ValueError('Religions already integrated; build a fresh candidate')
    reference_raw = reference.read_bytes()
    reference_text = decode(reference_raw)[0]
    if not re.match(r'\s*tengrism_religion\s*=\s*\{', reference_text):
        raise ValueError('Unrecognized CK3-style Tengrism reference')
    updates = {}
    raw = (candidate / 'data/descr_religions.txt').read_bytes()
    updates['descr_religions.txt'], descriptor_transform = descriptor(raw)
    updates['descr_religions_lookup.txt'] = ('\r\n'.join(OLD + NEW) + '\r\n').encode('utf-8')
    if (candidate / 'data/descr_religions_lookup.txt').exists():
        raise ValueError('Existing religion lookup requires reconciliation')
    raw = (candidate / 'data/text/religions.txt').read_bytes()
    religion_label_prefix_length = len(raw)
    updates['text/religions.txt'] = append_text(raw, ['{' + name + '}' + LABELS[name] + '\n' for name in NEW])
    region_transforms = {}
    for path in sorted((candidate / 'data/world/maps').rglob('descr_regions.txt')):
        rel = path.relative_to(candidate / 'data').as_posix()
        updates[rel], region_transforms[rel] = region_zeros(path.read_bytes())
    pips = {}
    art_receipt = json.loads((assets / 'ART-RECEIPT.json').read_text())
    for name in ['judaism'] + NEW:
        rel = 'ui/pips/pip_' + name + '.tga'
        raw = (assets / rel).read_bytes()
        validate_pip(raw)
        if digest(raw) != art_receipt['icons'][name]['sha256']:
            raise ValueError('Generated pip differs from its art receipt: ' + name)
        if (candidate / 'data' / rel).exists():
            raise ValueError('Existing pip requires review: ' + name)
        updates[rel] = raw
        pips[name] = {'path': rel, 'sha256': digest(raw), 'bytes': len(raw)}
    # The previously held native donor temple now resolves to a registered religion.
    edb_path = candidate / 'data/export_descr_buildings.txt'
    if digest(donor_zip.read_bytes()) != DONOR_SHA:
        raise ValueError('Donor archive checksum mismatch')
    with zipfile.ZipFile(donor_zip) as archive:
        source = building_records(decode(archive.read(PREFIX + 'merged/export_descr_buildings.txt'))[0])
    temple = source['temple_velnias_mongols']
    if 'religion tengriism' not in temple:
        raise ValueError('Unexpected donor temple faith')
    updates['export_descr_buildings.txt'] = append_text(edb_path.read_bytes(), [temple])
    module = {
        'native_order': OLD + NEW, 'existing_six_indices_preserved': True,
        'display_names': LABELS, 'native_limit_without_extensions': 9,
        'required_engine': 'M2EX with expanded religion-slot support',
        'vanilla_executable_supported': False, 'runtime_tested': False,
        'new_population_shares': 0, 'faction_religions_changed': False,
        'registry_category_scope': {'spirit': 'Legacy technical grouping, not a single universal Indigenous religion.',
                                    'sun': 'Legacy technical grouping; no automatic ethnic or political assignment.'},
        'descriptor_transform': descriptor_transform, 'zero_share_suffix': ZERO_SUFFIX,
        'region_transforms': region_transforms, 'pips': pips,
        'Mongol_temple_staged': True,
        'source_reference': {'file_name': reference.name, 'sha256': digest(reference_raw), 'bytes': len(reference_raw),
            'format': 'CK3-style faith definition; retained as design evidence, never installed as M2TW configuration.',
            'doctrine_ids_as_design_data': re.findall(r'(?m)^\s*doctrine\s*=\s*(\w+)', reference_text),
            'mechanical_doctrine_translation': False, 'historical_claims_independently_certified': False},
        'art_receipt': art_receipt}
    # Validate all source data and icon formats before changing the isolated candidate.
    before = inventory(candidate / 'data')
    for name, data in updates.items():
        path = candidate / 'data' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    manifest['religion_module'] = module
    manifest['active_data_sha256'] = inventory(candidate / 'data')
    if any(manifest['active_data_sha256'][key] != value for key, value in before.items() if key not in updates):
        raise AssertionError('An undeclared native file changed during religion integration')
    original = manifest['baseline_active_data_sha256']
    manifest['changed_active_files'] = sorted(k for k in original if original[k] != manifest['active_data_sha256'][k])
    manifest['added_active_files'] = sorted(set(manifest['active_data_sha256']) - set(original))
    for key in ['descr_religions.txt'] + list(region_transforms):
        manifest['baseline_prefix_lengths'].pop(key, None)
    if digest(updates['text/religions.txt'][:religion_label_prefix_length]) != original['text/religions.txt']:
        raise AssertionError('Religion localization prefix failed verification')
    manifest['baseline_prefix_lengths']['text/religions.txt'] = religion_label_prefix_length
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
    (candidate / 'reports/religion-integration.json').write_text(json.dumps(module, indent=2) + '\n')
    status_path = candidate / 'reports/integration-status.json'
    status = json.loads(status_path.read_text())
    status['modules']['religion_registration'] = {'registered': NEW, 'Mongol_temple_staged': True,
        'generated_native_TGAs': 7, 'existing_factions_and_population_shares_preserved': True,
        'engine_requirement': module['required_engine'], 'runtime_tested': False}
    status_path.write_text(json.dumps(status, indent=2) + '\n')
    delta_path = candidate / 'reports/definition-deltas.json'
    deltas = json.loads(delta_path.read_text())
    for row in deltas:
        if row['domain'] == 'buildings' and row['id'] == 'temple_velnias_mongols':
            row['status'] = 'staged_new_after_religion_registration'
    delta_path.write_text(json.dumps(deltas, indent=2) + '\n')
    write_csv(candidate / 'reports/definition-deltas.csv', deltas)
    with (candidate / 'OPEN-IN-EDITOR.txt').open('a') as stream:
        stream.write('\nSix new religions and seven generated 24-bit TGA pips are registered.\n'
                     'The twelve-religion candidate requires M2EX; vanilla M2TW supports at most nine.\n'
                     'Existing religion indices, faction religions and population shares are preserved.\n')
    return module


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ['candidate', 'assets', 'reference', 'donor']:
        parser.add_argument('--' + flag, type=Path, required=True)
    args = parser.parse_args()
    result = register(args.candidate, args.assets, args.reference, args.donor)
    print(json.dumps({'religions': result['native_order'], 'pips': result['pips'], 'regions': result['region_transforms']}, indent=2))
