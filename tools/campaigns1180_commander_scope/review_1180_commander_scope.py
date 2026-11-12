"""Read-only companion to the tier checker; emits policy scope, never native files."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import types


SCHEMA = 'dlva-village-commander-exception/1'
CITY_LEVELS = {'village', 'town', 'large_town', 'city', 'large_city', 'huge_city'}
CASTLE_LEVELS = {'village', 'town', 'large_town', 'city', 'large_city'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def meta(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def encoded(value):
    return (json.dumps(value, indent=2) + '\n').encode()


def read_pin(pin, held):
    path = Path(pin['path'])
    raw = path.read_bytes()
    require(meta(raw) == {k: pin[k] for k in ('bytes', 'sha256')}, 'Input drift: ' + str(path))
    require(path not in held or held[path] == raw, 'Conflicting input: ' + str(path))
    held[path] = raw
    return raw


def village_exempt(kind, level):
    require(kind in {'city', 'castle'}, 'Unknown settlement branch')
    require(level in (CITY_LEVELS if kind == 'city' else CASTLE_LEVELS), 'Unknown settlement level')
    # Native castle/village means a castle tier, not a civil village.
    return kind == 'city' and level == 'village'


def scope_rows(parser, scene, ledger):
    require(isinstance(ledger, list), 'Ledger must be a list')
    index = {}
    for row in ledger:
        region = row['region']
        require(region not in index, 'Duplicate ledger region')
        require(type(row['persistent_commander_hold_retained']) is bool, 'Invalid old hold flag')
        require(isinstance(row['xy'], list) and len(row['xy']) == 2 and
                all(type(v) is int for v in row['xy']), 'Invalid exact site coordinate')
        index[region] = row
    result = []
    seen = set()
    for owner, block in parser.faction_blocks(scene).items():
        characters = parser.character_records(block['raw'], block['start'])
        for site in parser.settlements(block['raw']):
            region = site['region']
            require(region not in seen and region in index, 'Duplicate or unjoined settlement')
            seen.add(region)
            old = index[region]
            require(old['owner'] == owner, 'Ledger ownership mismatch')
            residents = [c for c in characters if c['xy'] == old['xy']]
            armies = [c for c in residents if c['has_army_keyword'] and c['unit_records']]
            named = [c for c in armies if c['type'] == 'named character']
            exempt = village_exempt(site['kind'], site['level'])
            # A source named character is observed syntax, not a historical/native certification.
            status = ('NOT_REQUIRED_VILLAGE' if exempt else
                      'SOURCE_NAMED_CHARACTER_PRESENT_UNQUALIFIED' if named else
                      'REQUIRED_UNRESOLVED')
            result.append({
                'region': region, 'owner': owner, 'xy': old['xy'],
                'kind': site['kind'], 'native_level': site['level'],
                'commander_required': not exempt, 'commander_status': status,
                'previous_persistent_commander_hold': old['persistent_commander_hold_retained'],
                'previous_hold_waived_for_village': exempt and old['persistent_commander_hold_retained'],
                'military_source_present': bool(armies),
                'source_named_character_present': bool(named),
                'source_residents': [{'name': c['name'], 'type': c['type'],
                                      'unit_records': len(c['unit_records'])} for c in residents],
                'historical_identity_qualified': False,
                'native_persistence_or_TWME_conversion_qualified': False,
                'optional_higher_quality_unit_selected': False,
                'native_mutation': False,
            })
    require(seen == set(index), 'Extra or missing ledger sites')
    return sorted(result, key=lambda row: row['region'])


def summarize(rows):
    required = [r for r in rows if r['commander_required']]
    unresolved = [r for r in required if r['commander_status'] == 'REQUIRED_UNRESOLVED']
    villages = [r for r in rows if not r['commander_required']]
    return {
        'settlements': len(rows), 'civil_villages_exempt': len(villages),
        'non_village_commander_scope': len(required),
        'required_sites_with_source_named_character': sum(r['source_named_character_present'] for r in required),
        'required_sites_unresolved': len(unresolved),
        'required_unresolved_regions': [r['region'] for r in unresolved],
        'old_village_holds_waived': sum(r['previous_hold_waived_for_village'] for r in villages),
        'retained_village_sites_with_named_characters': sum(r['source_named_character_present'] for r in villages),
        'sites_with_units_in_source': sum(r['military_source_present'] for r in rows),
        'new_units_or_characters': 0, 'TWME_conversion_proven': False,
        'native_qualification': False, 'historical_identity_qualification': False,
    }


def validate_policy(policy):
    require(policy['schema'] == SCHEMA, 'Unknown policy')
    require(policy['village_exception'] == {'kind': 'city', 'native_level': 'village'}, 'Unbounded village exception')
    require(policy['non_village_commander_required'] is True, 'Non-village requirement lost')
    require(policy['optional_higher_quality_unit']['required'] is False, 'Optional unit made mandatory')
    require(policy['optional_higher_quality_unit']['automatic_placement'] is False, 'Automatic optional placement')
    require(policy['optional_higher_quality_unit']['max_additional_companies_per_site'] == 1, 'Optional count widened')
    require(policy['optional_higher_quality_unit']['TWME_conversion_proven'] is False, 'Unproved TWME conversion')
    require(policy['selected_optional_unit_proposals'] == [], 'A unit proposal needs its own typed admission, not this amendment')


def write_verified_new(path, raw):
    with path.open('xb') as stream:
        require(stream.write(raw) == len(raw), 'Short output write')
    require(path.read_bytes() == raw, 'Output readback differs')


def build(config_path, output):
    config_path = Path(config_path)
    config_raw = config_path.read_bytes()
    cfg = json.loads(config_raw)
    require(cfg['schema'] == 'dlva-commander-scope-inputs/1', 'Unknown inputs')
    held = {config_path: config_raw}
    policy_raw = read_pin(cfg['policy'], held)
    policy = json.loads(policy_raw)
    validate_policy(policy)
    parser_raw = read_pin(cfg['parser'], held)
    parser = types.ModuleType('pinned_campaign_source_parser')
    exec(compile(parser_raw, cfg['parser']['path'], 'exec'), parser.__dict__)
    reports = []
    row_outputs = {}
    for source in cfg['sources']:
        label = source['id']
        require(label.replace('-', '').isalnum() and label not in row_outputs, 'Bad/duplicate source ID')
        scene = read_pin(source['scene'], held)
        ledger = json.loads(read_pin(source['ledger'], held))
        component_raw = read_pin(source['component'], held)
        component = json.loads(component_raw)
        target = [x for x in component['targets'] if x['path'] == 'data/world/maps/campaign/imperial_campaign/descr_strat.txt']
        require(len(target) == 1 and target[0]['after'] == meta(scene), 'Scene not bound to component')
        manifest_raw = read_pin(source['manifest'], held)
        manifest = json.loads(manifest_raw)
        manifest_root = Path(source['manifest']['path']).parent
        # Verify all immutable old seal members; no old source or report is changed.
        for name, pin in manifest['files'].items():
            read_pin({'path': str(manifest_root / name), **pin}, held)
        rows = scope_rows(parser, scene, ledger)
        reports.append({'source': label, 'component': meta(component_raw), 'scene': meta(scene),
                        'summary': summarize(rows),
                        'non_village_rows': [r for r in rows if r['commander_required']]})
        row_outputs[label] = rows
    require(reports, 'No source scenarios')
    output = Path(output)
    output.mkdir()  # New directory only; never replace a saved run.
    documents = {'COMMANDER-POLICY.json': policy,
                 'COMMANDER-SCOPE.json': {'schema': 'dlva-commander-scope-review/1',
                                          'policy': meta(policy_raw), 'sources': reports}}
    for label, rows in row_outputs.items():
        documents['ROWS-' + label + '.json'] = rows
    proofs = {}
    for name, doc in documents.items():
        raw = encoded(doc)
        write_verified_new(output / name, raw)
        proofs[name] = meta(raw)
    for path, raw in held.items():
        require(path.read_bytes() == raw, 'Final input drift: ' + str(path))
    receipt = {
        'schema': 'dlva-commander-scope-source-receipt/1',
        'status': 'SOURCE_POLICY_AMENDMENT_NATIVE_UNQUALIFIED',
        'producer': meta(Path(__file__).read_bytes()),
        'inputs': [{'path': str(p), **meta(raw)} for p, raw in sorted(held.items(), key=lambda x: str(x[0]))],
        'outputs': proofs, 'native_files_written': 0, 'native_tests': 0,
        'installed_or_save_access': False, 'existing_seals_unchanged': True,
    }
    raw = encoded(receipt)
    pending = output / 'SOURCE-RECEIPT.pending.json'
    write_verified_new(pending, raw)
    for path, original in held.items():
        require(path.read_bytes() == original, 'Input drift before receipt publication: ' + str(path))
    for name, proof in proofs.items():
        require(meta((output / name).read_bytes()) == proof, 'Output drift before receipt publication')
    pending.rename(output / 'SOURCE-RECEIPT.json')
    return reports


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--inputs', required=True)
    ap.add_argument('--output-new', required=True)
    args = ap.parse_args()
    try:
        reports = build(args.inputs, args.output_new)
        print(json.dumps([{'source': r['source'], **r['summary']} for r in reports], indent=2))
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(2)
