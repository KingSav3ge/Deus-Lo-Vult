"""Build a separate native guild-system candidate from pinned V8 and donor data.

Uploaded scripts are parsed as source data and are never executed. The published
map, faction identities, scenario and personality settings remain the baseline.
"""
import argparse
import csv
import hashlib
import io
import json
import re
import shutil
import zipfile
from collections import Counter
from pathlib import Path

BASE_COMMIT = '13669aebd7b99c87789ab490dc3feceaf7f2c20b'
BASE_DATA_SHA256 = '8671ec0090f1ce499747bfb3e6c45aa4194e87569683e6cfc82b744bf64a1f48'
DONOR_COMMIT = '958aa017420c0b2eb6f09efd16f93a75dfc554f4'
DONOR_SHA = 'd840344da25c0c184df19519989e719d369e082bfb3bc2fe2aedfb95dea011d7'
PREFIX = 'M2EX_DLVA_reconciliation_v2/'
GUILDS = {'guild_axesmiths_guild', 'guild_spearsmiths_guild', 'guild_macesmiths_guild'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def decode(data):
    if data.startswith((b'\xff\xfe', b'\xfe\xff')):
        return data.decode('utf-16'), 'utf-16le' if data[:2] == b'\xff\xfe' else 'utf-16be'
    try:
        return data.decode('utf-8-sig'), 'utf-8'
    except UnicodeDecodeError:
        return data.decode('cp1252'), 'cp1252'


def code(line):
    """Remove semicolon comments while respecting quoted strings."""
    quoted = escaped = False
    for i, char in enumerate(line):
        if char == '"' and not escaped:
            quoted = not quoted
        if char == ';' and not quoted:
            return line[:i]
        escaped = char == '\\' and not escaped
    return line


def active(text):
    return '\n'.join(code(line) for line in text.splitlines())


def sections(text, kinds, spaces=False, allow_duplicates=False):
    """Ordered, unbraced records. Guild actions cannot become declarations."""
    pattern = re.compile(r'^\s*(' + '|'.join(kinds) + r')[ \t]+(' +
                         (r'[^\r\n]+' if spaces else r'\w+') + r')[ \t]*$', re.I)
    lines = text.splitlines(keepends=True)
    headers = []
    for i, line in enumerate(lines):
        match = pattern.match(code(line).strip())
        if match:
            headers.append((i, match[1].lower(), match[2].strip()))
    result = []
    for n, (start, kind, identity) in enumerate(headers):
        end = headers[n + 1][0] if n + 1 < len(headers) else len(lines)
        result.append({'kind': kind, 'id': identity, 'text': ''.join(lines[start:end])})
    keys = [(r['kind'], r['id']) for r in result]
    if not allow_duplicates and len(keys) != len(set(keys)):
        raise ValueError('Duplicate record identities')
    return result


def building_records(text):
    """Only depth-zero building declarations, through their closing brace."""
    result = {}
    depth = 0
    name = None
    start = None
    opened = False
    lines = text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        plain = code(line)
        match = re.match(r'^\s*building\s+(\w+)\s*$', plain)
        if match and depth == 0:
            if name is not None or match[1] in result:
                raise ValueError('Duplicate/incomplete building record')
            name, start, opened = match[1], i, False
        braces = re.sub(r'"(?:\\.|[^"\\])*"', '""', plain)
        for char in braces:
            if char == '{':
                depth += 1
                opened = True
            elif char == '}':
                depth -= 1
                if depth < 0:
                    raise ValueError('Unbalanced building braces')
        if name is not None and opened and depth == 0:
            result[name] = ''.join(lines[start:i + 1])
            name = None
    if depth or name is not None:
        raise ValueError('Unclosed building record')
    return result


def keyed_strings(text, required=None):
    result = {}
    matches = list(re.finditer(r'(?m)^\{([^}\r\n]+)\}', text))
    for i, match in enumerate(matches):
        if required is not None and match[1] not in required:
            continue
        if match[1] in result:
            raise ValueError('Duplicate localization key: ' + match[1])
        result[match[1]] = text[match.start():matches[i + 1].start() if i + 1 < len(matches) else len(text)]
    return result


def canonical(text):
    return re.findall(r'"(?:\\.|[^"\\])*"|[^\s]+', active(text))


def append_text(original, additions):
    if not additions:
        return original
    _, encoding = decode(original)
    ending = '\r\n' if b'\r\n' in original or b'\r\x00\n\x00' in original else '\n'
    text = ending * 2
    if not additions[0].lstrip().startswith('{'):
        text += '; DLVA staged reconciliation module' + ending
    text += (ending * 2).join(s.replace('\r\n', '\n').replace('\n', ending) for s in additions)
    return original + text.encode(encoding)


def trigger_problems(text, units, buildings, guilds, factions, cultures):
    """Resolve exact native references; unknown aliases and counters stay pending."""
    problems = []
    body = active(text)
    for match in re.finditer(r'(?mi)\bUnitType\s+([^\r\n]+)', body):
        identity = match[1].strip().strip('"')
        if identity not in units:
            problems.append('unit:' + identity)
    for match in re.finditer(r'(?mi)\b(?:SettlementBuildingFinished|SettlementBuildingExists)\s*(?:=\s*)?(\w+)', body):
        if match[1] not in buildings:
            problems.append('building:' + match[1])
    for match in re.finditer(r'(?mi)^\s*Guild\s+(\w+)\s+\w+\s+-?\d+', body):
        if match[1] not in guilds | {'this', 'all'}:
            problems.append('guild:' + match[1])
    for match in re.finditer(r'(?mi)\bFactionType\s*(?:=\s*)?(\w+)', body):
        if match[1] not in factions:
            problems.append('faction:' + match[1])
    for match in re.finditer(r'(?mi)\bFactionCultureType\s*(?:=\s*)?(\w+)', body):
        if match[1] not in cultures:
            problems.append('culture:' + match[1])
    for match in re.finditer(r'(?mi)\bI_CompareCounter\s+(\w+)', body):
        problems.append('counter_requires_port:' + match[1])
    if len(re.findall(r'(?mi)^\s*WhenToTest\s+\w+', body)) != 1:
        problems.append('requires_exactly_one_WhenToTest')
    return sorted(set(problems))


def inventory(root):
    return {p.relative_to(root).as_posix(): digest(p.read_bytes())
            for p in root.rglob('*') if p.is_file()}


def write_csv(path, rows):
    if rows:
        with path.open('w', encoding='utf-8-sig', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def build(baseline, donor_zip, output):
    baseline, output = baseline.resolve(), output.resolve()
    if output.exists() or baseline == output or baseline in output.parents or output in baseline.parents:
        raise ValueError('Use a new, separate output directory')
    source_manifest = json.loads((baseline / 'manifest-standalone.json').read_text())
    before = inventory(baseline / 'data')
    if before != source_manifest['active_data_sha256'] or len(before) != 377 or digest(json.dumps(before,sort_keys=True,separators=(',',':')).encode()) != BASE_DATA_SHA256:
        raise ValueError('Baseline data differs from the pinned V8 dataset')
    if digest(donor_zip.read_bytes()) != DONOR_SHA:
        raise ValueError('Donor archive checksum mismatch')
    staged = {}
    reports = {}
    with zipfile.ZipFile(donor_zip) as archive:
        names = archive.namelist()
        if len(names) != len(set(n.lower() for n in names)) or any('..' in Path(n).parts or n.startswith('/') or '\\' in n for n in names):
            raise ValueError('Unsafe or duplicate archive member')
        if archive.testzip() is not None:
            raise ValueError('Donor archive CRC failure')
        file_report = list(csv.DictReader(io.StringIO(archive.read(PREFIX + 'reports/file_report.csv').decode('utf-8-sig'))))
        file_rows = {r['file'].lower(): r for r in file_report}

        def source(name):
            raw = archive.read(PREFIX + 'merged/' + name)
            if digest(raw) != file_rows[name.lower()]['output_sha256']:
                raise ValueError('Donor member checksum mismatch: ' + name)
            return raw

        base_buildings_raw = (baseline / 'data/export_descr_buildings.txt').read_bytes()
        base_buildings = building_records(decode(base_buildings_raw)[0])
        proposed_buildings = building_records(decode(source('export_descr_buildings.txt'))[0])
        if not GUILDS <= set(proposed_buildings) or GUILDS & set(base_buildings):
            raise ValueError('Unexpected guild-chain identities')
        base_units = {r['id'] for r in sections(decode((baseline / 'data/export_descr_unit.txt').read_bytes())[0], ['type'], True)}
        faction_text = active(decode((baseline / 'data/descr_sm_factions.txt').read_bytes())[0])
        factions = set(re.findall(r'(?m)^\s*faction\s+(\w+)', faction_text))
        cultures = set(re.findall(r'(?m)^\s*culture\s+(\w+)', faction_text))
        levels = set(base_buildings) | GUILDS
        for text in list(base_buildings.values()) + [proposed_buildings[k] for k in GUILDS]:
            for match in re.finditer(r'(?m)^\s*levels\s+([^\r\n{]+)', active(text)):
                levels.update(match[1].split())
        # Extend only new chains. Existing economics and recruitment remain exact.
        staged['export_descr_buildings.txt'] = append_text(base_buildings_raw, [proposed_buildings[k] for k in sorted(GUILDS)])
        strings_path = 'text/export_buildings.txt'
        strings_raw = (baseline / 'data' / strings_path).read_bytes()
        required = set()
        for key in GUILDS:
            values = re.search(r'(?m)^\s*levels\s+([^\r\n{]+)', active(proposed_buildings[key]))[1].split()
            required.update(level + suffix for level in values for suffix in ['', '_desc', '_desc_short'])
        strings = keyed_strings(decode(strings_raw)[0], required)
        donor_strings = keyed_strings(decode(source('export_buildings.txt'))[0], required)
        missing = required - set(strings) - set(donor_strings)
        authored = json.loads((Path(__file__).resolve().parents[1] / 'integration/reconciliation-v2/guild-localization.json').read_text())['strings']
        if missing - set(authored):
            raise ValueError('Missing guild localization: ' + repr(sorted(missing - set(authored))))
        added_keys = sorted(required - set(strings))
        if added_keys:
            staged[strings_path] = append_text(strings_raw, [donor_strings.get(key) or '{'+key+'}'+authored[key]+'\n' for key in added_keys])
        guild_records = sections(decode(source('export_descr_guilds.txt'))[0], ['Guild', 'Trigger'])
        declarations = [r for r in guild_records if r['kind'] == 'guild']
        guild_ids = {r['id'] for r in declarations}
        for r in declarations:
            match = re.search(r'(?mi)^\s*building\s+(\w+)', active(r['text']))
            if not match or match[1] not in set(base_buildings) | GUILDS:
                raise ValueError('Guild references unknown building: ' + r['id'])
            excludes = re.findall(r'(?mi)^\s*exclude\s+(\w+)', active(r['text']))
            if not set(excludes) <= guild_ids:
                raise ValueError('Guild excludes unknown identity')
        accepted, rejected = [], []
        for r in guild_records:
            if r['kind'] != 'trigger':
                continue
            problems = trigger_problems(r['text'], base_units, levels, guild_ids, factions, cultures)
            if problems:
                rejected.append(dict(r, problems=problems))
            else:
                accepted.append(r)
        if (baseline / 'data/export_descr_guilds.txt').exists():
            raise ValueError('A baseline guild file needs record-level reconciliation')
        staged['export_descr_guilds.txt'] = ('; DLVA donor guild module; dependency-gated review candidate\r\n' +
            '\r\n'.join(r['text'] for r in declarations + accepted)).encode('utf-8')
        deltas = []
        domains = [('units', 'export_descr_unit.txt', ['type'], True),
                   ('mounts', 'descr_mount.txt', ['type'], True),
                   ('traits', 'export_descr_character_traits.txt', ['Trait', 'Trigger'], False),
                   ('ancillaries', 'export_descr_ancillaries.txt', ['Ancillary', 'Trigger'], False)]
        for kind, filename, headers, spaces in domains:
            b = sections(decode((baseline / 'data' / filename).read_bytes())[0], headers, spaces, allow_duplicates=True)
            d = sections(decode(source(filename))[0], headers, spaces, allow_duplicates=True)
            old = {}
            for existing in b:
                old.setdefault((existing['kind'], existing['id']), []).append(existing)
            for r in d:
                key = r['kind'], r['id']
                status = ('new_pending' if key not in old else
                          'inherited_duplicate_identity_keep_v8' if len(old[key]) != 1 else
                          'equivalent' if canonical(old[key][0]['text']) == canonical(r['text']) else 'conflict_keep_v8')
                deltas.append({'domain': kind, 'record_kind': r['kind'], 'id': r['id'], 'status': status,
                               'source_sha256': digest(r['text'].encode('utf-8'))})
        for key, text in proposed_buildings.items():
            status = 'staged_new' if key in GUILDS else 'blocked_missing_religion_tengriism' if key not in base_buildings else 'equivalent' if canonical(text) == canonical(base_buildings[key]) else 'conflict_keep_v8'
            deltas.append({'domain': 'buildings', 'record_kind': 'building', 'id': key, 'status': status,
                           'source_sha256': digest(text.encode('utf-8'))})
        for name in ['dependency_audit.json', 'sound_audit_summary.json', 'asset_audit_summary.json']:
            reports[name] = json.loads(archive.read(PREFIX + 'reports/' + name))
        script = json.loads(archive.read(PREFIX + 'reports/script_audit.json'))
        reports['script-porting-summary.json'] = {k: script[k] for k in ['selected_complete_top_level_programs', 'unique_programs_across_sources', 'unique_programs_absent_selected', 'same_trigger_different_program_groups', 'initialization_variants', 'dependency_caution']}
        reports['guild-trigger-quarantine.json'] = rejected
        reports['guild-trigger-accepted.json'] = [{'id': r['id'], 'source_sha256': digest(r['text'].encode('utf-8'))} for r in accepted]
        reports['definition-deltas.json'] = deltas
        reports['integration-status.json'] = {
            'status': 'staged_native_guild_module_not_runtime_validated',
            'baseline_commit': BASE_COMMIT, 'donor_commit': DONOR_COMMIT, 'donor_zip_sha256': DONOR_SHA,
            'modules': {
                'economic_guilds': {'new_chains': sorted(GUILDS), 'guild_declarations': len(declarations), 'accepted_triggers': len(accepted), 'quarantined_triggers': len(rejected), 'added_localization_keys': added_keys},
                'military': 'New unit and mount definitions pending model/texture, ownership and localization dependency verification.',
                'character_systems': 'Trait and ancillary definitions/triggers catalogued; existing V8 records retained.',
                'political_and_historical_events': 'Donor campaign scripts catalogued; counter meanings, actor IDs, regions, ordering and event eligibility require porting.',
                'audio': 'Donor sound selector overlaps and alternatives remain review items.',
                'factions_and_map': 'V8 93 actors, approved Ife/Benin map and 547 ownership assignments preserved.'},
            'runtime_tested': False, 'binary_assets_imported': False,
            'source_dependency_report_scope': 'Reports copied from donor describe its flat merged collection, not unresolved counts in this candidate.'}
    # All source and dependency checks precede writes to a new output folder.
    (output / 'reports').mkdir(parents=True)
    shutil.copytree(baseline / 'data', output / 'data')
    for path, raw in staged.items():
        (output / 'data' / path).write_bytes(raw)
    for name, report in reports.items():
        (output / 'reports' / name).write_text(json.dumps(report, indent=2) + '\n')
    write_csv(output / 'reports/definition-deltas.csv', deltas)
    after = inventory(output / 'data')
    manifest = {'schema_version': 1, 'status': 'integration_review_candidate', 'baseline_commit': BASE_COMMIT,
                'donor_commit': DONOR_COMMIT, 'donor_archive_sha256': DONOR_SHA,
                'baseline_active_data_sha256': before, 'active_data_sha256': after,
                'changed_active_files': sorted(k for k in before if before[k] != after[k]),
                'added_active_files': sorted(set(after) - set(before)),
                'baseline_prefix_lengths': {name: (baseline / 'data' / name).stat().st_size for name in before if before[name] != after[name]},
                'source_untouched': before == inventory(baseline / 'data'),
                'runtime_tested': False, 'binary_assets_imported': False}
    if not manifest['source_untouched']:
        raise AssertionError('Source changed while staging')
    (output / 'INTEGRATION-MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n')
    (output / 'OPEN-IN-EDITOR.txt').write_text(
        'DLVA systems integration candidate 1\n\nOpen this folder\'s data directory in Campaign Editor and select Ascendance_Editing.\n'
        'The approved V8 map, 93 factions, 547 ownership assignments and personalities are preserved.\n'
        'Three smithing chains and a dependency-gated native guild database are staged.\n'
        'This is an isolated integration review, with Windows/game runtime testing outstanding.\n'
        'Reports distinguish staged guild content from pending military, character, script and audio work.\n'
        'The donor map, merged campaign, binary assets and selected campaign script were not installed.\n')
    shutil.copyfile(Path(__file__).with_name('verify_systems_candidate.py'), output / 'verify_candidate.py')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--donor', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = build(args.baseline, args.donor, args.output)
    print(json.dumps({k: v for k, v in result.items() if not k.endswith('_sha256')}, indent=2))
