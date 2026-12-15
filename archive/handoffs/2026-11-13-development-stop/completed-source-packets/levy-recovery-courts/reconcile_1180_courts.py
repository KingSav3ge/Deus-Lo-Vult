"""Join the existing historical research to a pinned campaign without creating actors."""
from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import re
import types


def meta(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def join(contract, decisions, parser, scene, ledger):
    commands = contract['commands']
    blocks = parser.faction_blocks(scene)
    selection = parser.selection(scene)
    need(len({c['canonical_id'] for c in commands}) == len(commands), 'Duplicate research command')
    need(set(blocks) == {c['canonical_id'] for c in commands}, 'Campaign/research actor roster differs')
    safe_ids = decisions['first_safe_correction_set']['catalogue_person_ids']
    need(len(safe_ids) == len(set(safe_ids)), 'Duplicate safe research identity')
    people = {p['person_id']: p for p in contract['people']}
    need(len(people) == len(contract['people']), 'Duplicate research person')
    need(set(safe_ids) <= set(people), 'Missing safe identity')
    for person in contract['people']:
        need(person['engine_actor_ref'] is None and person['native_identity_admitted'] is False,
             'Unexpected native research binding')
    for person_id in safe_ids:
        need(people[person_id]['admission_lane'] == 'SAFE_ADDITIVE_RESEARCH_METADATA', 'Held person entered safe lane')
    rows = []
    originals = 0
    for command in commands:
        owner = command['canonical_id']
        need(selection[owner] == command['selection_class'], 'Native selection classification drift')
        actual_headers = Counter(c['raw'].splitlines()[0].decode('cp1252')
                                 for c in parser.character_records(blocks[owner]['raw'], blocks[owner]['start']))
        for header in command['native_character_headers']:
            need(actual_headers[header['header']] == 1, 'Original faction character header missing/duplicated: ' + owner)
            need(hashlib.sha256(header['header'].encode()).hexdigest() == header['sha256'], 'Historical header pin differs')
            originals += 1
        rows.append({
            'actor_id': owner, 'display_label': command['display_label'],
            'native_selection_class': selection[owner],
            'selection_is_not_major_minor_authority': True,
            'source_original_headers': copy.deepcopy(command['native_character_headers']),
            'safe_research_people': [p for p in command['reviewed_person_contexts'] if p in safe_ids],
            'held_or_other_research_people': [p for p in command['reviewed_person_contexts'] if p not in safe_ids],
            'native_actor_assignments': [], 'historical_identity_of_source_headers_qualified': False,
        })
    need(originals == 65, 'Expected 65 original source character headers')
    index = {r['region']: r for r in ledger}
    need(len(index) == len(ledger), 'Duplicate campaign ledger region')
    seat_rows = []
    for candidate in contract['seat_candidates']:
        old = candidate['current_authored_profile_join']['row']
        current = index.get(old['region'])
        exact = current is not None and current['owner'] == old['owner'] and current['xy'] == old['city_game_xy']
        seat_rows.append({'region': old['region'], 'owner': old['owner'], 'xy': old['city_game_xy'],
                          'current_scene_ledger_fields_exact': exact,
                          'candidate': copy.deepcopy(candidate), 'capital_assignment': None,
                          'native_region_ID_inferred': False})
    safe = [copy.deepcopy(people[p]) for p in safe_ids]
    return {
        'schema': 'dlva-1180-campaign-court-research-view/1',
        'status': 'SOURCE_RESEARCH_VIEW_NOT_NATIVE_ACTOR_OR_REGISTRY_ADMISSION',
        'opening': copy.deepcopy(contract['opening']),
        'commands': rows, 'safe_people': safe,
        'date_decision_lane': copy.deepcopy(decisions['opening_date_decisions']),
        'evidence_holds': copy.deepcopy(decisions['evidence_holds']),
        'seat_joins': seat_rows, 'cited_parentage_edges_in_owner_contract': len(contract['parentage_edges']),
        'parentage_or_family_records_created': 0, 'original_headers_joined': originals,
        'engine_actor_assignments': [], 'capital_assignments': [], 'native_effects': [],
        'native_activation': False, 'complete_family_certifications': 0,
        'research_sources': copy.deepcopy(contract['sources']),
    }


def run(inputs, output):
    config_path = Path(inputs)
    held = {config_path: config_path.read_bytes()}
    cfg = json.loads(held[config_path])
    need(cfg['schema'] == 'dlva-1180-court-join-inputs/1', 'Unknown court join inputs')
    def read(pin):
        path = Path(pin['path']); raw = path.read_bytes()
        need(meta(raw) == {k: pin[k] for k in ('bytes', 'sha256')}, 'Court input drift: ' + str(path))
        held[path] = raw
        return raw
    docs = {n: read(pin) for n, pin in cfg['inputs'].items()}
    contract = json.loads(docs['contract'])
    decisions = json.loads(docs['decisions'])
    need(decisions['contract_sha256'] == meta(docs['contract'])['sha256'], 'Decision/contract join differs')
    source = Path(cfg['nominated_authored_source'])
    for pin in contract['source_pins']:
        read({'path': str(source / pin['path']), **{k: pin[k] for k in ('bytes', 'sha256')}})
    parser = types.ModuleType('court_source_parser')
    exec(compile(docs['parser'], cfg['inputs']['parser']['path'], 'exec'), parser.__dict__)
    report = join(contract, decisions, parser, docs['scene'], json.loads(docs['ledger']))
    need(len(report['safe_people']) == 56 and len(report['commands']) == 93, 'Expected exact research view counts')
    need(len(report['date_decision_lane']) == 7 and len(report['evidence_holds']) == 8, 'Historical holds differ')
    report['source_binding'] = {'scene': meta(docs['scene']), 'owner_contract': meta(docs['contract']),
                                'all_ten_nominated_authored_inputs_exact': True,
                                'source_is_immutable_integration_copy_not_installed_or_current_Main': True}
    output = Path(output); output.mkdir()
    def write(name, value):
        raw = (json.dumps(value, indent=2) + '\n').encode()
        with (output / name).open('xb') as stream: need(stream.write(raw) == len(raw), 'Short court report write')
        need((output / name).read_bytes() == raw, 'Court report readback differs')
        return meta(raw)
    report_pin = write('COURTS.json', report)
    for path, raw in held.items(): need(path.read_bytes() == raw, 'Court source changed before publication')
    write('SOURCE-RECEIPT.json', {
        'schema': 'dlva-1180-court-join-receipt/1', 'status': 'SOURCE_RECONCILIATION_NATIVE_UNQUALIFIED',
        'producer': meta(Path(__file__).read_bytes()), 'outputs': {'COURTS.json': report_pin},
        'inputs': [{'path': str(p), **meta(raw)} for p, raw in sorted(held.items(), key=lambda x: str(x[0]))],
        'historical_registry_or_native_files_changed': False, 'native_tests': 0})
    return report


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--inputs', required=True); ap.add_argument('--output-new', required=True)
    args = ap.parse_args()
    result = run(args.inputs, args.output_new)
    print(json.dumps({'commands': len(result['commands']), 'safe_people': len(result['safe_people']),
                      'original_headers': result['original_headers_joined'],
                      'seat_joins_exact': sum(x['current_scene_ledger_fields_exact'] for x in result['seat_joins']),
                      'date_holds': len(result['date_decision_lane']), 'evidence_holds': len(result['evidence_holds']),
                      'native_mutations': 0}, indent=2))
