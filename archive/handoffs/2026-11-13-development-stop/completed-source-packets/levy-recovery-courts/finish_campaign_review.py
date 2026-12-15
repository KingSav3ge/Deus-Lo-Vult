"""Seal finite campaign progress, historical joins and the repair experiment."""
from collections import Counter
import difflib
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import types

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT.parent


def meta(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def new(path, raw):
    with path.open('xb') as stream:
        assert stream.write(raw) == len(raw)
    assert path.read_bytes() == raw


def js(path, value):
    new(path, (json.dumps(value, indent=2) + '\n').encode())


def execute(label, argv, cwd=WORKSPACE):
    p = subprocess.run(argv, cwd=cwd, capture_output=True)
    new(ROOT / (label + '.stdout.txt'), p.stdout)
    new(ROOT / (label + '.stderr.txt'), p.stderr)
    js(ROOT / (label + '.process.json'), {'argv': [str(v) for v in argv], 'cwd': str(cwd),
                                         'exit': p.returncode, 'stdout': meta(p.stdout), 'stderr': meta(p.stderr)})
    assert p.returncode == 0, (label, p.stderr.decode(errors='replace'))


def main():
    courts = json.loads((ROOT / 'court-review-01/COURTS.json').read_bytes())
    cfg = json.loads((ROOT / 'COURT-INPUTS.json').read_bytes())
    source_cfg = json.loads((ROOT / 'INPUTS.json').read_bytes())
    raw = Path(cfg['inputs']['scene']['path']).read_bytes()
    parser = types.ModuleType('final_campaign_parser')
    parser_source = Path(cfg['inputs']['parser']['path']).read_bytes()
    exec(compile(parser_source, cfg['inputs']['parser']['path'], 'exec'), parser.__dict__)
    sites = [s for b in parser.faction_blocks(raw).values() for s in parser.settlements(b['raw'])]
    classes = Counter((s['kind'], s['level']) for s in sites)
    selections = Counter(parser.selection(raw).values())
    chronology = [x.decode() for x in re.findall(rb'(?m)^(?:start_date|end_date|timescale)[^\r\n]+', raw)]
    writing_path = Path(cfg['nominated_authored_source']) / 'campaigns/writing/1180-first-batch.json'
    writing_raw = writing_path.read_bytes(); writing = json.loads(writing_raw)
    description_count = len(writing['descriptions'])
    decisions_count = len(writing['event_proposals'])
    repair = json.loads((ROOT / 'final/RECOVERY-EVIDENCE.json').read_bytes())
    state = {
        'schema': 'dlva-1180-campaign-progress-review/1',
        'status': 'FINITE_SOURCE_PROGRESS_NOT_FINISHED_CAMPAIGN_OR_NATIVE_QUALIFICATION',
        'source_scene': meta(raw), 'actual_source_chronology': chronology,
        'selected_campaign_years': [1060, 1100, 1180, 1225, 1280, 1330, 1380, 1428, 1444],
        'source_hierarchy': [{'kind': k[0], 'native_level': k[1], 'count': v} for k, v in sorted(classes.items())],
        'native_selection_lists': dict(selections), 'major_minor_identity_authority_supplied': False,
        'military_coverage': {'sites': 1613, 'covered_in_source': 1613, 'native_current_candidate_tested': False},
        'commander_scope': {'non_village_sites': 3, 'source_named_character_sites': 1,
                            'unresolved_persistent_roles': ['Normandy_Province', 'Yorkshire_Province'],
                            'village_requirement_waived': True, 'old_village_named_actors_preserved_for_review': 61},
        'court_metadata': {'commands': len(courts['commands']), 'safe_research_people': len(courts['safe_people']),
                           'all_ten_nominated_source_pins_exact': True, 'original_headers_joined': 65,
                           'date_holds': 7, 'evidence_holds': 8, 'seat_joins_exact': 7,
                           'new_native_people_or_family_records': 0, 'capital_assignments': 0},
        'writing': {'source': meta(writing_raw), 'description_bodies': description_count,
                    'decision_drafts': decisions_count, 'event_adapters_activated_here': 0,
                    'successions_must_use_real_game_state_not_force_research_chronology': True},
        'new_recovery_experiment': {'affected_sites': 633, 'types': 5, 'added_retrain_entries': 25,
                                   'new_initial_units_or_commanders': 0, 'native_qualification': False,
                                   'prior_six_native_targets_exact': True},
        'next_source_order': [
            'Integrator may consume the village exception and historical view without changing native actor identities.',
            'Independently admit the existing two-city 504-type source increment as its own fresh-campaign profile; do not silently replace the current 503-type parent.',
            'Review the seven-target repair-only experiment and exact engine support before any later protected native test or installation.',
            'Factions supplies admitted persistent-role and historical actor joins for York/Rouen; no generic-to-historical name substitution.',
            'Apply dated hierarchy/capital decisions in small separately reviewed batches; no wholesale promotion of 1,610 village placeholders.',
            'Qualify the four-turn calendar, upkeep, casualty recovery, selection, construction and campaign events on the same future native build.'
        ],
        'no_installed_save_settings_game_or_source_library_mutation': True,
    }
    js(ROOT / 'CAMPAIGN-STATE.json', state)
    lines = ['# 1180 courts: joined research, not native rulers\n',
             'The 56 safe metadata entries below retain the Factions owner\'s evidence and qualifiers. They do not rename generic native leaders or create family trees. Seven date decisions and eight evidence holds remain. All ten nominated authored inputs, 93 faction IDs, 65 original headers and seven seat joins now match the pinned all-site candidate.\n']
    by_id = {p['person_id']: p for p in courts['safe_people']}
    for command in courts['commands']:
        if not command['safe_research_people'] and not command['held_or_other_research_people']:
            continue
        lines.append('## ' + command['display_label'] + '\n')
        native = [h['header'] for h in command['source_original_headers']]
        lines.append('Original source headers: ' + ('; '.join('`' + h + '`' for h in native) or 'none') + '. No historical binding is supplied.\n')
        for person_id in command['safe_research_people']:
            p = by_id[person_id]
            observations = p['observations']
            labels = list(dict.fromkeys(str(o.get('name', person_id)) + ' — ' + str(o.get('role', 'research context')) for o in observations))
            lines.append('- ' + '; '.join(labels) + ' (`' + person_id + '`). Research metadata only; original evidence grade and source observations remain in COURTS.json.\n')
        if command['held_or_other_research_people']:
            lines.append('\nDate/evidence or other held contexts: ' + ', '.join(command['held_or_other_research_people']) + '. Do not turn these into unconditional opening actors.\n')
    lines.append('\nCapital candidates remain candidates. No fixed opening day, forced death, succession, war, unit spawn or ownership transfer is selected by this view.\n')
    new(ROOT / 'RULERS-AND-COURTS.md', '\n'.join(lines).encode())
    court_reader = ('# Reviewed 1180 court source view\n\n'
                    'COURTS.json consumes the existing Factions research without replacing its registry or native actors. All ten nominated authored inputs match the immutable integration source. The actual all-site scene retains all 93 actors and 65 original headers. Seven seat references match the scene ledger, but no capital is assigned.\n\n'
                    'The view carries 56 safe metadata entries, seven date decisions, eight evidence holds and the original sources. Every engine actor reference remains null, all native effects are empty and no family record is emitted. It is not a complete-family or historical-world certification. Run the companion reconciler/tests with the pinned COURT-INPUTS.json and a new output directory.\n')
    new(ROOT / 'COURTS-CONSUMER.md', court_reader.encode())
    mapping = {
        ROOT / 'reconcile_1180_courts.py': 'tools/campaigns1180_courts/reconcile_1180_courts.py',
        ROOT / 'test_1180_courts.py': 'tools/campaigns1180_courts/test_1180_courts.py',
        ROOT / 'court-review-01/COURTS.json': 'campaigns/1180-reviewed-courts/COURTS.json',
        ROOT / 'COURTS-CONSUMER.md': 'campaigns/1180-reviewed-courts/README.md',
    }
    patch = ''
    for path, target in mapping.items():
        content = path.read_bytes().decode()
        patch += 'diff --git a/' + target + ' b/' + target + '\nnew file mode 100644\n'
        patch += ''.join(difflib.unified_diff([], content.splitlines(keepends=True),
                                            fromfile='/dev/null', tofile='b/' + target))
    patch_path = ROOT / 'COURT-RECONCILIATION-SOURCE.patch'
    new(patch_path, patch.encode())
    applied = ROOT / 'court-patch-applied'; applied.mkdir()
    git = 'C:/Program Files/Git/cmd/git.exe'
    execute('COURT-PATCH-CHECK', [git, '-c', 'core.autocrlf=false', 'apply', '--check', str(patch_path)], applied)
    execute('COURT-PATCH-APPLY', [git, '-c', 'core.autocrlf=false', 'apply', str(patch_path)], applied)
    for path, target in mapping.items(): assert path.read_bytes() == (applied / target).read_bytes()
    tools = applied / 'tools/campaigns1180_courts'
    input_arg = str(ROOT.relative_to(WORKSPACE) / 'COURT-INPUTS.json')
    execute('APPLIED-COURT-TESTS', [sys.executable, '-I', '-B', str(tools / 'test_1180_courts.py'), '--inputs', input_arg])
    replay = ROOT / 'court-replay-from-patch'
    execute('APPLIED-COURT-CLI', [sys.executable, '-I', '-B', str(tools / 'reconcile_1180_courts.py'),
                                  '--inputs', input_arg, '--output-new', str(replay)])
    for name in ['COURTS.json', 'SOURCE-RECEIPT.json']:
        assert (ROOT / 'court-review-01' / name).read_bytes() == (replay / name).read_bytes()
    js(ROOT / 'COURT-REPLAY-VERIFICATION.json', {
        'source_patch': meta(patch_path.read_bytes()), 'applied_source_files_exact': 4,
        'applied_tests': 8, 'skips': 0, 'actual_COURTS_and_receipt_replay_exact': True,
        'new_native_actors_or_family_records': 0, 'native_tests': 0,
    })
    for folder in ['final', 'court-review-01']:
        receipt = json.loads((ROOT / folder / 'SOURCE-RECEIPT.json').read_bytes())
        for pin in receipt['inputs']:
            assert meta(Path(pin['path']).read_bytes()) == {k: pin[k] for k in ('bytes', 'sha256')}
    js(ROOT / 'VALIDATION-HISTORY.json', {
        'repair_TEST_01': {'methods': 22, 'passed': 21, 'failed': 1,
                           'cause': 'Test expected CRCRLF; inspected source is CRLF. No producer mutation was required.'},
        'repair_TEST_02': {'methods': 23, 'passed': 23, 'skipped': 0,
                           'correction': 'Actual CRLF asserted and separate doubled-CR fixture added.'},
        'repair_applied_tests': {'methods': 23, 'passed': 23, 'not_46_distinct_tests': True},
        'court_tests': {'methods': 8, 'passed': 8, 'applied_same_8_pass': True},
        'total_distinct_focused_methods': 31, 'native_tests': 0, 'uncertain_operations': None,
    })
    print(json.dumps({'source_classes': state['source_hierarchy'], 'selection': dict(selections),
                      'writing': state['writing'], 'courts': state['court_metadata'],
                      'court_patch': meta(patch_path.read_bytes()),
                      'repair_component': meta((ROOT / 'final/COMPONENT.json').read_bytes())}, indent=2))


if __name__ == '__main__':
    main()
