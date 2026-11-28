"""Independently verify an AI matrix against its source inputs and workbook cells.

The default checks the supplied root and refuses mixed source epochs. For the
retained historical editor export, use --historical-root with the complete
matrix and source cohort from 4bec3f6067672ae7ffea5726f511f9b13e4def4e.
Results cover source/editor evidence only.
"""
import argparse
import csv
import hashlib
import io
import json
import re
import zipfile
from decimal import Decimal, InvalidOperation
from pathlib import Path
import xml.etree.ElementTree as ET

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
MATRIX = Path('Ascendance_AI/matrix/current')
RETAINED_RECEIPT_SHA256 = '8d3128a063c4c3fdfa9fac3abf6e8acee61da7a6d760fcd8449fa1d39f0f7fb6'
INPUTS = (
    'FACTION-ROSTER.csv',
    'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt',
    'data/descr_campaign_ai_db_ex.xml',
    'Ascendance_AI/personalities.json',
    'Ascendance_AI/canonical_mapping.json',
    'historical-registry/tables/behaviour.csv',
    'historical-registry/registry-editor-crosswalk.csv',
    'historical-registry/tables/sources.csv',
    'CAMPAIGN-SUPPORT-POLICY.json',
    'CURRENT-BUILD.json',
    'CURRENT-REGION-CROSSWALK.json',
    'repository-manifest.json',
    'historical-registry/faction-registry.json',
    'Ascendance_AI/data/descr_campaign_ai_db_ex.xml',
)
SHEETS = (
    'Faction Matrix', 'Profile Variants', 'Pairwise Preferences',
    'Directed Relations', 'Current Holdings', 'Historical Phases',
    'Registry Links', 'Validation', 'Read Me', 'Historical Sources',
)
DIRECTED_SCOPE = 'active_assigned_profile; stance/strength/truce/alliance guards take precedence'
FIELDS = (
    'strength_required', 'invasion_priority', 'peace_below',
    'max_existing_enemies', 'opening_turns', 'truce_turns', 'legitimacy',
    'strategic_ambitions', 'diplomatic_temperament', 'military_disposition',
    'internal_pressures', 'adaptive_behaviour',
)


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def text(value):
    return '' if value is None else str(value)


def joined(values):
    return '; '.join(values)


def workbook_value_matches(cell, expected):
    # The exporter quotes formula-like text while retaining true numeric cells.
    if cell.data_type == 'f':
        return False
    value = cell.value
    if value is None:
        return expected == ''
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            return Decimal(str(value)) == Decimal(expected)
        except InvalidOperation:
            return False
    return str(value) == ("'" + expected if expected.startswith(('=', '+', '-', '@')) else expected)


def verify(root=ROOT, matrix=None, *, retained_history=False):
    root = Path(root)
    matrix = Path(matrix) if matrix is not None else root / MATRIX
    checks, details = {}, {}

    def check(name, good, detail=None):
        checks[name] = bool(good)
        if detail is not None:
            details[name] = detail

    try:
        receipt_path = matrix / 'SOURCE_RECEIPT.json'
        if retained_history:
            receipt_bytes = receipt_path.read_bytes()
            if hashlib.sha256(receipt_bytes).hexdigest() != RETAINED_RECEIPT_SHA256:
                raise ValueError('Historical replay requires the retained editor matrix source receipt')
            receipt = json.loads(receipt_bytes.decode('utf-8-sig'))
        else:
            receipt = read_json(receipt_path)
        mismatches = [name for name in INPUTS
                      if receipt.get('files', {}).get(name) != digest(root / name)]
        check('all_input_fingerprints_current',
              set(receipt.get('files', {})) == set(INPUTS) and not mismatches, mismatches)
        check('exporter_fingerprint_current', receipt.get('exporter_sha256') ==
              digest(root / 'Ascendance_AI/matrix/create_matrix.py'))
        check('runtime_qualification_not_claimed', receipt.get('runtime_verified') is False)
        data = {name: read_csv(matrix / (name.lower().replace(' ', '_') + '.csv'))
                for name in SHEETS}
        check('receipt_counts_match_all_exports', receipt['counts'] ==
              {name: len(rows) for name, rows in data.items()})

        roster = read_csv(root / 'FACTION-ROSTER.csv')
        profiles = read_json(root / 'Ascendance_AI/personalities.json')
        mapping = read_json(root / 'Ascendance_AI/canonical_mapping.json')
        registry = read_json(root / 'historical-registry/faction-registry.json')
        crosswalk = read_csv(root / 'historical-registry/registry-editor-crosswalk.csv')
        phases = read_csv(root / 'historical-registry/tables/behaviour.csv')
        sources = read_csv(root / 'historical-registry/tables/sources.csv')
        ids = [row['canonical_id'] for row in roster]
        entities = {row['id'] for row in registry['records']}
        check('registry_exports_exact', data['Registry Links'] == crosswalk
              and data['Historical Sources'] == sources
              and len({row['entity_id'] for row in crosswalk}) == len(crosswalk)
              and {row['entity_id'] for row in crosswalk} == entities)
        linked = {actor: [row for row in crosswalk
                         if actor in json.loads(row['editor_faction_ids'] or '[]')]
                  for actor in ids}
        check('registry_actor_references_resolve', all(
            set(json.loads(row['editor_faction_ids'] or '[]')) <= set(ids)
            for row in crosswalk))
        phase_ids = {row['phase_id'] for row in phases}
        check('phase_and_source_references_resolve',
              len(phase_ids) == len(phases)
              and all(row['entity_id'] in entities for row in phases)
              and all(set(json.loads(row['source_ids'] or '[]')) <=
                      {source['source_id'] for source in sources} for row in phases))

        strat = (root / INPUTS[1]).read_text(encoding='utf-8-sig')
        blocks = list(re.finditer(r'(?m)^\s*faction[ \t]+(\w+),[^\r\n]*', strat))
        campaign = {}
        for i, match in enumerate(blocks):
            block = strat[match.end():blocks[i+1].start() if i+1 < len(blocks) else len(strat)]
            label = re.search(r'(?m)^[ \t]*ai_label[ \t]+(\w+)', block)
            campaign[match[1]] = {'label': label[1] if label else '',
                                 'regions': [s.strip() for s in re.findall(
                                     r'(?m)^[ \t]*region[ \t]+([^\r\n;]+)', block)]}
        xml = ET.parse(root / 'data/descr_campaign_ai_db_ex.xml').getroot()
        labels = [row.get('name') for row in xml.findall('faction_ai_label')]
        check('native_actor_labels_and_mapping_resolve', len(ids) == len(set(ids))
              and set(campaign) == set(ids) and len(campaign) == len(blocks)
              and len(labels) == len(set(labels))
              and all(row['label'] in labels for row in campaign.values())
              and set(mapping) == set(ids) - {'slave'}
              and all(key in profiles and profiles[key]['family'] == actor
                      for actor, key in mapping.items())
              and (root / 'Ascendance_AI/data/descr_campaign_ai_db_ex.xml').read_bytes()
              == (root / 'data/descr_campaign_ai_db_ex.xml').read_bytes())

        rows = data['Faction Matrix']
        rowmap = {row['canonical_id']: row for row in rows}
        actor_errors = []
        for actor in roster:
            key = actor['canonical_id']
            row = rowmap.get(key, {})
            native = campaign[key]
            profile = profiles.get(native['label'].removeprefix('asc_'))
            expected = {
                'display_name': actor['display_name'], 'ai_label': native['label'],
                'owned_regions': len(native['regions']),
                'current_owned_region_ids': joined(native['regions']),
                'registry_entity_ids': joined(r['entity_id'] for r in linked[key]),
                'linked_behaviour_phases': joined(p['phase_id'] for r in linked[key]
                                                for p in phases if p['entity_id'] == r['entity_id']),
                'rivals': joined(profile.get('rivals', [])) if profile else '',
                'partners': joined(profile.get('partners', [])) if profile else '',
                'profile_key': native['label'].removeprefix('asc_') if profile else '',
            }
            expected.update({name: profile.get(name, '') if profile else '' for name in FIELDS})
            if any(row.get(name) != text(value) for name, value in expected.items()):
                actor_errors.append(key)
        check('actor_matrix_matches_native_and_registry',
              len(rowmap) == len(rows) == len(ids) and set(rowmap) == set(ids)
              and not actor_errors, actor_errors)
        variants = {row['profile_key']: row for row in data['Profile Variants']}
        profile_errors = []
        for key, profile in profiles.items():
            row = variants.get(key, {})
            expected = {name: profile.get(name, '') for name in FIELDS}
            expected.update({'ai_label': 'asc_' + key, 'family': profile['family'],
                             'profile_name': profile['name'],
                             'era_from': profile.get('era_from', 1180), 'policy': profile['policy'],
                             'style': profile['style'], 'rivals': joined(profile.get('rivals', [])),
                             'partners': joined(profile.get('partners', [])),
                             'current_campaign_assignment': joined(actor for actor in ids
                                                                  if campaign[actor]['label'] == 'asc_' + key)})
            if any(row.get(name) != text(value) for name, value in expected.items()):
                profile_errors.append(key)
        check('all_profile_variants_match_source', len(variants) == len(data['Profile Variants'])
              == len(profiles) and set(variants) == set(profiles) and not profile_errors, profile_errors)

        expected_holdings = [(actor['canonical_id'], actor['display_name'], region)
                             for actor in roster for region in campaign[actor['canonical_id']]['regions']]
        actual_holdings = [(r['canonical_id'], r['display_name'], r['region_id'])
                           for r in data['Current Holdings']]
        region_rows = read_json(root / 'CURRENT-REGION-CROSSWALK.json')
        regions = {row['region']: row for row in region_rows}
        check('holdings_match_scenario_and_crosswalk', actual_holdings == expected_holdings
              and len({row[2] for row in expected_holdings}) == len(expected_holdings)
              and len(regions) == len(region_rows)
              and {r['region']: r['owner'] for r in region_rows if r.get('owner')}
              == {region: actor for actor, _, region in expected_holdings}
              and all(regions[region]['active'] for _, _, region in expected_holdings))

        expected_phases = []
        for phase in phases:
            links = [row for row in crosswalk if row['entity_id'] == phase['entity_id']]
            expected_phases.append(dict(phase,
                linked_editor_factions=joined(dict.fromkeys(actor for row in links
                    for actor in json.loads(row['editor_faction_ids'] or '[]') if actor in ids)),
                mapping_relations=joined(dict.fromkeys(row['identity_relation'] for row in links)),
                implementation_status='historical_design_only; not an executable personality switch'))
        check('all_historical_phases_match_registry', data['Historical Phases'] == expected_phases)

        wide = {row['observer_id']: row for row in data['Pairwise Preferences']}
        directed = {(r['observer_id'], r['target_id']): r for r in data['Directed Relations']}
        bad_pairs = []
        for observer in ids:
            p = profiles.get(campaign[observer]['label'].removeprefix('asc_'), {})
            for target in ids:
                rival, partner = target in p.get('rivals', []), target in p.get('partners', [])
                kind = ('SELF' if observer == target else 'REBEL_RULES'
                        if 'slave' in (observer, target) else 'RIVAL_AND_PARTNER'
                        if rival and partner else 'RIVAL' if rival else 'PARTNER'
                        if partner else 'CONDITIONAL')
                valid = wide.get(observer, {}).get(target) == kind
                if observer != target:
                    row = directed.get((observer, target), {})
                    valid = (
                        valid and row.get('preference') == kind
                        and row.get('rival_priority_bonus') == (
                            '140' if kind in ('RIVAL', 'RIVAL_AND_PARTNER') else '0')
                        and row.get('partner_peacetime_restraint') == str(kind in ('PARTNER', 'RIVAL_AND_PARTNER'))
                        and row.get('scope') == DIRECTED_SCOPE
                    )
                if not valid:
                    bad_pairs.append([observer, target])
        check('all_directed_preferences_match_source', not bad_pairs
              and len(wide) == len(data['Pairwise Preferences']) == len(ids)
              and set(wide) == set(ids)
              and len(directed) == len(data['Directed Relations']) == len(ids) * (len(ids)-1),
              bad_pairs[:10])

        # Snapshot bytes release the OS file before read-only row generators exist.
        with io.BytesIO((matrix / 'Ascendance_Current_Personality_Matrix.xlsx').read_bytes()) as workbook_bytes:
            workbook = load_workbook(workbook_bytes,
                                     read_only=True, data_only=False)
            workbook_errors = []
            try:
                check('workbook_has_exact_dataset_sheets', set(workbook.sheetnames) == set(SHEETS))
                for name, rows in data.items():
                    sheet = workbook[name]
                    headers = list(rows[0])
                    if sheet.max_row != len(rows)+1 or sheet.max_column != len(headers):
                        workbook_errors.append(name + ': dimensions')
                        continue
                    cells = sheet.iter_rows()
                    if [cell.value for cell in next(cells)] != headers:
                        workbook_errors.append(name + ': headers')
                        continue
                    for number, (cells_row, row) in enumerate(zip(cells, rows), 2):
                        if any(not workbook_value_matches(cell, row[field])
                               for cell, field in zip(cells_row, headers)):
                            workbook_errors.append(f'{name}: row {number}')
                            break
            finally:
                workbook.close()
        check('every_workbook_data_cell_matches_csv', not workbook_errors, workbook_errors)
        reconciliation = read_json(matrix / 'RECONCILIATION.json')
        check('reconciliation_describes_current_registry', reconciliation.get('registry_version') ==
              registry['registry_version'] and reconciliation.get('counts') == receipt['counts']
              and reconciliation.get('runtime_verified') is False)
    except (OSError, ValueError, KeyError, TypeError, ET.ParseError, zipfile.BadZipFile) as error:
        check('all_required_data_readable', False, str(error))
    return {'status': 'PASS' if checks and all(checks.values()) else 'FAIL',
            'checks': checks, 'details': details, 'runtime_verified': False,
            'counts': {name: len(rows) for name, rows in data.items()} if 'data' in locals() else {}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--root', type=Path, help='source root to verify, defaults to this checkout')
    source.add_argument('--historical-root', type=Path,
                        help='root containing both the retained editor matrix and its pinned source inputs')
    parser.add_argument('--matrix', type=Path, help='matrix directory override for --root')
    args = parser.parse_args()
    if args.historical_root is not None:
        if args.matrix is not None:
            parser.error('--historical-root reads the matrix from that same root and cannot take --matrix')
        result = verify(args.historical_root.resolve(), retained_history=True)
        result['source_scope'] = 'retained_historical_editor_matrix'
    else:
        result = verify((args.root or ROOT).resolve(), args.matrix)
    print(json.dumps(result, indent=2))
    return result['status'] != 'PASS'


if __name__ == '__main__':
    raise SystemExit(main())
