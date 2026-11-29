"""Export a separately verified selected Imperial matrix. This is source evidence."""
import argparse
import csv
import hashlib
import io
import json
import os
import stat
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from openpyxl import Workbook, load_workbook

import verify_selected_matrix_inputs as selected
from current_authoring import canonical, load, pin, require, resolve
from faction_authoring_v2 import unique_json
from verify_current_matrix import DIRECTED_SCOPE, FIELDS, workbook_value_matches

REGISTRY = 'historical-registry/faction-registry.json'
LINKS = 'historical-registry/registry-editor-crosswalk.csv'
PHASES = 'historical-registry/tables/behaviour.csv'
SOURCES = 'historical-registry/tables/sources.csv'
REVIEW = 'historical-registry/research/editor-reference-links.json'
IMPORT = 'historical-registry/import-receipt.json'
REGISTRY_PINS = {
    REGISTRY: (705094, '09ee561db01fa89daaad8d84de4b0e8f446c3b394da1f09d2092505dc245d8ee'),
    LINKS: (74317, 'ba4e2498b6c7afe7374ebe19abe6a01a9dd1e9249ae705ba31e360cf5cb3fec3'),
    PHASES: (19205, '8350bdf390b49d1ba40c61b7a12b54901c5d0c57b4ad2ee5e54ab1de2210224c'),
    SOURCES: (32293, 'e71b751cdb58e08f555e636a7523167c28a639b5a0d3b7519f6bc4f90e75d3fb'),
    REVIEW: (10088, '0807f0d966c1b0ffe4cf4b214abad1974782a7947d27feef8da9ebda40daf048'),
    IMPORT: (23217, 'a182048308b1721084e09968f2e1267bab5e03da2998d1ef427c0136937c2c36'),
}
WORKBOOK = 'Ascendance_Selected_Imperial_Personality_Matrix.xlsx'
RECEIPT = 'SOURCE_RECEIPT.json'
ANCHORED_OUTPUT = (hasattr(os, 'O_DIRECTORY') and hasattr(os, 'O_NOFOLLOW')
                   and {os.open, os.link, os.stat} <= os.supports_dir_fd
                   and os.listdir in os.supports_fd and os.link in os.supports_follow_symlinks
                   and os.stat in os.supports_follow_symlinks)


def csv_rows(raw):
    return list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline='')))


def indexed(rows, key, label):
    table = {}
    for row in rows:
        value = row[key]
        require(type(value) is str and value and value not in table, f'{label} duplicate or empty ID: {value}')
        table[value] = row
    return table


def read_registry(root):
    root, _, manifest = load(root)
    data = {}
    for name, (size, sha) in REGISTRY_PINS.items():
        row = manifest['files'][name]
        require(row['bytes'] == size and row['sha256'] == sha, 'Registry input authority differs: ' + name)
        data[name] = resolve(root, name, row)
    return data


def registry_links(data, catalogue, legacy_to_actor):
    registry = unique_json(data[REGISTRY])
    sources = indexed(csv_rows(data[SOURCES]), 'source_id', 'Source table')
    records = indexed(registry['records'], 'id', 'Registry')
    links = indexed(csv_rows(data[LINKS]), 'entity_id', 'Registry crosswalk')
    require(set(links) == set(records), 'Registry and crosswalk entity coverage differs')
    expected = {entity: set() for entity in records}
    for actor in catalogue['factions']:
        for entity in actor['registry_reference_ids']:
            require(entity in expected, f"Catalogue references unknown entity {entity}: {actor['native_id']}")
            expected[entity].add(actor['native_id'])

    for entity, row in links.items():
        typed = dict(row)
        for field in ('source_ids', 'editor_faction_ids'):
            items = json.loads(row[field])
            require(type(items) is list and all(type(v) is str for v in items)
                    and len(items) == len(set(items)), f'Invalid registry {field}: {entity}')
            typed[field] = items
        for field in ('automatic_ownership_assignment', 'summer_1180_identity_certified'):
            require(row[field] == 'False', f'Registry link exceeds its reference scope: {entity} {field}')
            typed[field] = False
        require(set(typed['source_ids']) <= sources.keys(), 'Unknown registry source reference: ' + entity)
        actual = set(typed['editor_faction_ids'])
        require(actual == expected[entity],
                f'Registry association differs at {entity}: expected {sorted(expected[entity])}, got {sorted(actual)}')
        require(records[entity]['editor_integration'] == typed
                and records[entity]['canonical_name'] == row['canonical_name'],
                'Registry JSON/crosswalk disagreement: ' + entity)

    reviews = indexed(unique_json(data[REVIEW]), 'entity_id', 'Reviewed legacy links')
    receipt = unique_json(data[IMPORT])
    require(receipt['editor_reference_links_sha256'] == pin(data[REVIEW])['sha256']
            and receipt['additive_reference_link_records'] == len(reviews)
            and receipt['registry_version'] == registry['registry_version']
            and receipt['automatic_ownership_changes'] is False
            and receipt['reference_links_certify_summer_1180_identity'] is False,
            'Registry reviewed-link import receipt differs')
    imported = {entity for entity, row in links.items() if row['mapping_basis'] in (
        'registry_030_source_backed_reference_association', 'registry_030_distinct_institution_reference')}
    require(set(reviews) == imported, 'Reviewed legacy-link entity coverage differs')
    for entity, row in reviews.items():
        current = records[entity]['editor_integration']
        require(all(old in legacy_to_actor for old in row['editor_faction_ids']),
                'Unknown reviewed legacy slot: ' + entity)
        resolved = [legacy_to_actor[old] for old in row['editor_faction_ids']]
        require(resolved == current['editor_faction_ids'], 'Reviewed legacy slot association differs: ' + entity)
        for field in ('source_ids', 'identity_relation', 'integration_role', 'mapping_basis'):
            require(row[field] == current[field], f'Reviewed registry {field} differs: {entity}')
        require(row['note'] == current['identity_note'] and row['source_ids']
                and row['automatic_ownership_assignment'] is False
                and row['summer_1180_identity_certified'] is False,
                'Reviewed registry evidence or scope differs: ' + entity)

    phases = indexed(csv_rows(data[PHASES]), 'phase_id', 'Behaviour table')
    phase_rows = []
    for identity, phase in phases.items():
        entity = phase['entity_id']
        require(entity in links and set(json.loads(phase['source_ids'])) <= sources.keys(),
                'Behaviour phase entity/source reference differs: ' + identity)
        link = links[entity]
        phase_rows.append(dict(phase,
                               linked_editor_factions='; '.join(json.loads(link['editor_faction_ids'])),
                               mapping_relation=link['identity_relation'],
                               implementation_status='historical_design_only'))
    facts = {'registry_version': registry['registry_version'], 'registry_entities': len(links),
             'actor_reference_links': sum(map(len, expected.values())),
             'reviewed_legacy_link_rows': len(reviews)}
    return links, phase_rows, list(sources.values()), facts


def profile_targets(profiles, xml_bytes, families):
    xml = ET.fromstring(xml_bytes)
    labels = indexed([{'name': node.get('name'), 'node': node}
                      for node in xml.findall('faction_ai_label')], 'name', 'AI XML')
    relations = {}
    for key, profile in profiles.items():
        require(profile['family'] in families, 'Profile family absent from the selected cohort: ' + key)
        name = 'asc_' + key
        require(name in labels, 'Profile XML label missing: ' + name)
        rules = labels[name]['node'].findall('invasion_decisions/decision_entry')
        checks = (('invasion_priority', 'faction_attitude', 'invade_priority'),
                  ('strength_required', 'min_entry', 'frontline_balance'),
                  ('truce_turns', 'max_entry', 'num_turns_ceasfire'))
        for field, element, attribute in checks:
            require(any(node.get(attribute) == str(profile[field])
                        for rule in rules for node in rule.findall(element)),
                    f'Profile XML setting differs: {key} {field}')
        relations[key] = {}
        for field, attrs in (
            ('rivals', {'invade_priority': '140', 'continue': 'true'}),
            ('partners', {'want_ally': 'true', 'pts_alliance': '150', 'invade': 'invade_none'}),
        ):
            require(all(family in families for family in profile[field]),
                    f'Unknown declared legacy target family: {key} {field}')
            expected = [families[family] for family in profile[field]]
            actual = []
            for rule in rules:
                attitude = rule.find('faction_attitude')
                if attitude is None or any(attitude.get(attr) != value for attr, value in attrs.items()):
                    continue
                minimum, maximum = rule.find('min_entry'), rule.find('max_entry')
                require(minimum is not None and maximum is not None
                        and minimum.get('target_faction') == maximum.get('target_faction'),
                        f'AI XML target bounds disagree: {key} {field}')
                actual.append(minimum.get('target_faction'))
            require(len(expected) == len(actual) == len(set(expected)) and set(actual) == set(expected),
                    f'Profile XML targets differ: {key} {field}')
            relations[key][field] = expected
    return relations


def datasets(report, inputs, registry):
    actors, rebel = report['actors'], report['reserved_actor']
    families = {row['legacy_slot']: actor for actor, row in actors.items()}
    catalogue = unique_json(inputs[selected.CATALOGUE])
    links, phases, sources, facts = registry_links(registry, catalogue, families)
    profiles = unique_json(inputs[selected.PROFILES])
    roster = indexed(csv_rows(inputs[selected.ROSTER]), 'canonical_id', 'Selected roster')
    relations = profile_targets(profiles, inputs[selected.AI_XML],
                                {row['profile_family']: actor for actor, row in actors.items()
                                 if row['profile_key'] is not None})
    rows, variants, holdings, preferences, directed = [], [], [], [], []
    for actor, meta in actors.items():
        key = meta['profile_key']
        profile = profiles[key] if key is not None else {}
        regions = meta['settlement_regions']
        linked = [entity for entity, row in links.items() if actor in json.loads(row['editor_faction_ids'])]
        rivals, partners = (relations[key][role] if key else [] for role in ('rivals', 'partners'))
        row = {'canonical_id': actor, 'display_name': meta['display_name'],
               'role': 'technical_rebels' if actor == rebel else 'historical_or_regional_identity',
               'roster_chronology': roster[actor]['chronology'], 'roster_note': roster[actor]['note'],
               'legacy_slot': meta['legacy_slot'], 'ai_label': meta['scene_ai_label'],
               'profile_key': key or '', 'profile_family': meta['profile_family'] or '',
               'style': profile.get('style', 'native_rebel'),
               'rivals': '; '.join(rivals), 'partners': '; '.join(partners),
               'era_variants': '; '.join(name for name, variant in profiles.items()
                                         if variant['family'] == meta['profile_family'] and name != key),
               'owned_regions': len(regions), 'current_owned_region_ids': '; '.join(regions),
               'registry_entity_ids': '; '.join(linked),
               'linked_behaviour_phases': '; '.join(phase['phase_id'] for phase in phases if phase['entity_id'] in linked)}
        rows.append({**row, **{field: profile.get(field, '') for field in FIELDS}})
        holdings.extend({'canonical_id': actor, 'display_name': meta['display_name'],
                         'region_id': region, 'basis': 'selected_Imperial_scene_owner'}
                        for region in regions)
        rivals, partners = set(rivals), set(partners)
        wide = {'observer_id': actor}
        for target in actors:
            if actor == target:
                wide[target] = 'SELF'
                continue
            rival, partner = target in rivals, target in partners
            if rebel in (actor, target):
                kind = 'REBEL_RULES'
            elif rival and partner:
                kind = 'RIVAL_AND_PARTNER'
            elif rival:
                kind = 'RIVAL'
            elif partner:
                kind = 'PARTNER'
            else:
                kind = 'CONDITIONAL'
            wide[target] = kind
            directed.append({'observer_id': actor, 'target_id': target, 'preference': kind,
                             'rival_priority_bonus': 140 if rival else 0,
                             'partner_peacetime_restraint': partner, 'scope': DIRECTED_SCOPE})
        preferences.append(wide)
    for key, profile in profiles.items():
        actor = families[profile['family']]
        row = {'profile_key': key, 'ai_label': 'asc_' + key, 'family': profile['family'],
               'native_faction': actor, 'profile_name': profile['name'], 'era_from': profile.get('era_from', 1180),
               'current_campaign_assignment': actor if actors[actor]['profile_key'] == key else '',
               'style': profile['style'], 'rivals': '; '.join(relations[key]['rivals']),
               'partners': '; '.join(relations[key]['partners']), 'policy': profile['policy']}
        variants.append({**row, **{field: profile[field] for field in FIELDS}})
    validation = [{'check': name, 'count': count} for name, count in report['counts'].items()]
    validation.extend({'check': name, 'count': count} for name, count in facts.items() if type(count) is int)
    notes = [{'topic': key, 'meaning': value} for key, value in (
        ('Source epoch', report['source_epoch']), ('Native ID epoch', report['native_faction_epoch']),
        ('Ownership', 'Selected Imperial scene only. Blank settled crosswalk owners correspond to independents.'),
        ('Registry', 'Scoped associations retain their original record scope and review state. They establish no ownership.'),
        ('Preferences', DIRECTED_SCOPE), ('Engine', 'Native loading and gameplay were not tested.'),
    )]
    return {'Faction Matrix': rows, 'Profile Variants': variants, 'Pairwise Preferences': preferences,
            'Directed Relations': directed, 'Current Holdings': holdings, 'Historical Phases': phases,
            'Registry Links': list(links.values()), 'Validation': validation, 'Read Me': notes,
            'Historical Sources': sources}, facts


def filename(sheet):
    return sheet.lower().replace(' ', '_') + '.csv'


def text_row(row):
    return {key: str(value) if value is not None else '' for key, value in row.items()}


def write_tables(stage, tables):
    wb = Workbook()
    wb.remove(wb.active)
    for name, rows in tables.items():
        headers = list(rows[0])
        with (stage / filename(name)).open('w', encoding='utf-8-sig', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=headers)
            writer.writeheader()
            writer.writerows(rows)
        sheet = wb.create_sheet(name)
        sheet.append(headers)
        for row in rows:
            sheet.append(["'" + v if isinstance(v, str) and v.startswith(('=', '+', '-', '@')) else v
                          for v in row.values()])
        sheet.freeze_panes = 'B2'
        sheet.auto_filter.ref = sheet.dimensions
    wb.save(stage / WORKBOOK)
    wb.close()


def verify_tables(stage, tables):
    with io.BytesIO((stage / WORKBOOK).read_bytes()) as binary:
        wb = load_workbook(binary, read_only=True, data_only=False)
        try:
            require(wb.sheetnames == list(tables), 'Workbook sheet order or coverage differs')
            for name, rows in tables.items():
                plain = [text_row(row) for row in rows]
                csv_data = csv_rows((stage / filename(name)).read_bytes())
                require(csv_data == plain, 'CSV values differ: ' + name)
                sheet = wb[name]
                headers = list(plain[0])
                require((sheet.max_row, sheet.max_column) == (len(rows) + 1, len(headers)),
                        'Workbook dimensions differ: ' + name)
                cells = sheet.iter_rows()
                require([c.value for c in next(cells)] == headers, 'Workbook headers differ: ' + name)
                for number, (cells_row, row) in enumerate(zip(cells, plain), 2):
                    require(all(workbook_value_matches(cell, row[field]) for cell, field in zip(cells_row, headers)),
                            f'Workbook value differs: {name} row {number}')
        finally:
            wb.close()


def file_state(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def publish(stage, destination, receipt):
    """Leave failed output unsealed and never unlink or replace its entries."""
    require(ANCHORED_OUTPUT, 'Directory-relative no-replace publication is unavailable')
    raw_receipt = (json.dumps(receipt, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
    pending = stage / RECEIPT
    with pending.open('xb') as stream:
        require(stream.write(raw_receipt) == len(raw_receipt), 'Short completion receipt write')
    require(pending.read_bytes() == raw_receipt, 'Completion receipt staging readback differs')

    destination.mkdir(mode=0o700)
    created = destination.lstat()
    require(stat.S_ISDIR(created.st_mode), 'Output directory identity changed')
    fd = os.open(destination, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        require(os.path.samestat(created, os.fstat(fd)), 'Output directory identity changed')
        outputs = receipt['output_pins']
        for name in outputs:
            os.link(stage / name, name, dst_dir_fd=fd, follow_symlinks=False)
        states = {}
        for name, expected in outputs.items():
            with os.fdopen(os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                                   dir_fd=fd), 'rb') as stream:
                initial = os.fstat(stream.fileno())
                require(stat.S_ISREG(initial.st_mode), 'Output is not a regular file: ' + name)
                observed = pin(stream.read(expected['bytes'] + 1))
                final = file_state(os.fstat(stream.fileno()))
            require(observed == expected and final == file_state(initial),
                    'Output readback differs: ' + name)
            states[name] = final
        require(set(os.listdir(fd)) == set(outputs), 'Unexpected output directory entry')
        for name, state in states.items():
            require(file_state(os.stat(name, dir_fd=fd, follow_symlinks=False)) == state,
                    'Output changed after readback: ' + name)
        require(os.path.samestat(created, destination.lstat()), 'Output directory identity changed')
        os.link(pending, RECEIPT, dst_dir_fd=fd, follow_symlinks=False)
        require(os.path.samestat(created, destination.lstat()), 'Output directory identity changed')
    finally:
        os.close(fd)


def export(root, destination):
    root = Path(root).resolve()
    destination = Path(destination)
    require(not destination.exists() and not destination.is_symlink(), 'Output destination must be fresh')
    destination = destination.resolve()
    require(destination != root and root not in destination.parents and destination.parent.is_dir(),
            'Output requires an existing parent outside the source tree')
    contract, selected_inputs = selected.load_readset(root)
    selection = selected.inspect_readset(contract, selected_inputs)
    registry = read_registry(root)
    tables, facts = datasets(selection, selected_inputs, registry)
    with tempfile.TemporaryDirectory(prefix='.selected-matrix-', dir=destination.parent) as scratch:
        stage = Path(scratch)
        write_tables(stage, tables)
        verify_tables(stage, tables)
        receipt = {'schema': 'dlva-selected-imperial-matrix-export/1',
                   'source_epoch': selection['source_epoch'], 'native_faction_epoch': selection['native_faction_epoch'],
                   'selected_preflight': selection['counts'], 'registry': facts,
                   'input_pins': {name: pin(body) for name, body in {**selected_inputs, **registry}.items()},
                   'owner_context_contract': selected.CONTRACT_PIN,
                   'exporter_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                   'sheet_counts': {name: len(rows) for name, rows in tables.items()},
                   'semantic_sha256': hashlib.sha256(canonical(
                       [(name, [list(row.items()) for row in rows]) for name, rows in tables.items()]
                   )).hexdigest(),
                   'output_pins': {p.name: pin(p.read_bytes()) for p in sorted(stage.iterdir())},
                   'runtime_verified': False, 'historical_ownership_certified': False}
        publish(stage, destination, receipt)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=selected.ROOT)
    parser.add_argument('--output-new', type=Path, required=True)
    args = parser.parse_args()
    try:
        receipt = export(args.root, args.output_new)
    except (OSError, ValueError, KeyError, IndexError, TypeError, ET.ParseError) as error:
        print(json.dumps({'status': 'FAIL_SELECTED_MATRIX_EXPORT', 'reason': str(error)}))
        return 1
    print(json.dumps({'status': 'PASS_SELECTED_MATRIX_EXPORT_ONLY',
                      'sheet_counts': receipt['sheet_counts'], 'semantic_sha256': receipt['semantic_sha256']}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
