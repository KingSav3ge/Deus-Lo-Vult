"""Build DLVA's versioned research release from preserved CSV extracts and reviewed amendments."""
from __future__ import annotations

import csv
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVED_LINKS = ROOT / 'historical-registry/research/editor-reference-links.json'
ARCHIVED_LINKS_SHA256 = '0807f0d966c1b0ffe4cf4b214abad1974782a7947d27feef8da9ebda40daf048'
TRACKED_LINK_WORKBOOK = {
    'repository_path': 'historical-registry/DLVA_Historical_Registry_v0.3.0.xlsx',
    'bytes': 392597,
    'sha256': 'f352642b4897ff0f488769b09d3a8bd787f8b77ff12397ccc9af4084b93e694f',
}


def selected_editor_link_inputs(receiver, input_epoch):
    # Historical standalone reproduction still uses only the copied archival inputs.
    import faction_authoring_v2 as epochs
    from import_registry import _selected_link_descriptor_root

    descriptor_root = _selected_link_descriptor_root(receiver)
    if descriptor_root is None:
        raise ValueError('Version 3 link export requires the selected authoring receiver')
    binding = epochs.binding(input_epoch)
    catalogue = epochs.bind(binding, receiver, descriptor_root=descriptor_root)
    raw = ARCHIVED_LINKS.read_bytes()
    if hashlib.sha256(raw).hexdigest() != ARCHIVED_LINKS_SHA256:
        raise ValueError('Frozen donor reference batch differs')
    rows = epochs.unique_json(raw)
    ids = epochs.id_api()
    for row in rows:
        selected = [ids.native_id(token, catalogue, input_epoch=epochs.BEFORE)
                    for token in row['editor_faction_ids']]
        if input_epoch == epochs.AFTER:
            row['editor_faction_ids'] = selected
    envelope = {'schema': 'dlva-editor-reference-links/3', 'faction_ids': binding, 'links': rows}
    return envelope, epochs.read_pin(receiver, TRACKED_LINK_WORKBOOK)


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=Path, required=True, help='New, empty release directory outside the checkout')
parser.add_argument('--editor-links-epoch', choices=('donor_1180_v1', 'standard_1180_v2'),
                    help='Emit version 3 links and the pinned tracked workbook for selected authoring')
parser.add_argument('--editor-links-receiver', type=Path, help='Pinned selected authoring checkout for version 3 links')
args = parser.parse_args()
RELEASE = args.output.resolve()
if RELEASE.exists() and any(RELEASE.iterdir()):
    raise SystemExit('Use a new, empty release directory; frozen releases must not be overwritten.')
if (args.editor_links_epoch is None) != (args.editor_links_receiver is None):
    parser.error('--editor-links-epoch and --editor-links-receiver must be supplied together')
editor_links = tracked_workbook = None
if args.editor_links_epoch is not None:
    try:
        editor_links, tracked_workbook = selected_editor_link_inputs(
            args.editor_links_receiver.resolve(), args.editor_links_epoch)
    except (OSError, ValueError, ImportError) as error:
        parser.error(str(error))
SOURCE = ROOT / 'historical-registry' / 'research' / 'legacy'
DATA = json.loads((ROOT / 'historical-registry/research/curation.json').read_text(encoding='utf-8'))
workbook_name = f"DLVA_Historical_Registry_v{DATA['version']}.xlsx"
if tracked_workbook is not None and workbook_name != Path(TRACKED_LINK_WORKBOOK['repository_path']).name:
    parser.error('The pinned link workbook is for a different registry release')
OUT = RELEASE / 'exports'
OUT.mkdir(parents=True, exist_ok=True)
DATES = ['1000-01-01', '1180-01-01', '1320-01-01', '1548-01-01']

def read_csv(name):
    with (SOURCE / name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

legacy = read_csv('faction_registry_read.csv')
legacy_forms = read_csv('formation_events_read.csv')
source_by_id = {r['source_id']: r for r in DATA['sources']}

def year(value):
    return int(value) if str(value).strip() else None

def scope(r):
    t = r['Political type']
    if t in {'Polity network', 'Dynastic states', 'Dynastic principalities', 'Fragmented polities', 'Colonial collection', 'Colonial system'}:
        return 'multi_polity_aggregate'
    if t == 'Periodization / empire':
        return 'periodization'
    if t == 'Military order':
        return 'institution'
    if r['ID'] in {'DLVA-0275', 'DLVA-0276'}:
        return 'archaeological_or_community_reference'
    if t in {'Dynastic union', 'Personal union', 'Dynastic conglomerate', 'Composite crown', 'Composite monarchy', 'Composite territories'}:
        return 'composite_framework'
    return 'political_entity'

master = []
for r in legacy:
    master.append(dict(
        id=r['ID'], canonical_name=r['Polity'], alternate_names=[], region=r['Geography'],
        classification=r['Political type'], record_scope=scope(r),
        start_year=year(r['Historical start (year)']), end_year=year(r['End / transform (year)']),
        emergence_date=None, historical_end_date=None, start_precision='year_inherited', end_precision='year_inherited',
        cultural_context='', religious_context='', chronology_requires_review=True,
        cutoff_status='not_independently_verified', formation_event_ids=[r['Formation event ID']] if r['Formation event ID'] else [],
        associated_union_ids=[r['Associated future union event']] if r['Associated future union event'] else [],
        legacy_predecessor_text=r['Predecessor(s)'], legacy_successor_text=r['Successor(s)'],
        legacy_temperament_unverified=r['AI political temperament'], caution=r['Notes / historical caution'],
        source_ids=[], legacy_source_url=r['Source URL'], legacy_confidence_label=r['Chronology confidence'],
        review_status='unreviewed_inherited', verified_fields=[], overall_confidence='unassessed_as_complete_entry',
    ))
by_id = {r['id']: r for r in master}
template = {k: '' for k in master[0]}
for a in DATA['additions']:
    r = dict(template)
    r.update(dict(alternate_names=[], emergence_date=None, historical_end_date=None,
                  chronology_requires_review=True, cutoff_status='not_independently_verified',
                  formation_event_ids=[], associated_union_ids=[], source_ids=[], verified_fields=[],
                  review_status='partial_review', legacy_source_url='', legacy_confidence_label='',
                  overall_confidence='unassessed_as_complete_entry'))
    r.update(a)
    # New records declare their actual claim scope; identity review need not
    # establish any founding milestone, ruler or date-specific territory.
    r['verified_fields'] = a.get('verified_fields', ['identity', 'listed_chronological_milestones_only'])
    master.append(r)
    by_id[r['id']] = r
changes = []
for i, c in enumerate(DATA['changes'], 1):
    row = by_id[c['entity_id']]
    old = row.get(c['field'])
    row[c['field']] = c['value']
    row['source_ids'] = sorted(set(row['source_ids'] + c['source_ids']))
    row['review_status'] = 'partial_review'
    row['verified_fields'].append(c['field'])
    changes.append(dict(change_id=f'CH-{i:04}', entity_id=c['entity_id'], field=c['field'],
                        previous_value=old, revised_value=c['value'], reason=c['reason'], source_ids=c['source_ids'],
                        verification_scope='supported_field_amendment' if c['source_ids'] else 'structural_or_precision_correction'))
# Per-field review never certifies an entire political entry.
for o in DATA['snapshot_overrides']:
    r = by_id[o['entity_id']]
    r['review_status'] = 'partial_review'
    r['source_ids'] = sorted(set(r['source_ids'] + o['source_ids']))
    r['verified_fields'] = sorted(set(r['verified_fields'] + [f"snapshot_{o['snapshot_date']}"]))

def infer_presence(r, date):
    y = int(date[:4])
    begin, end = r['start_year'], r['end_year']
    if r.get('emergence_date') and date < r['emergence_date']:
        return 'not_yet', 'before_attested_milestone'
    if begin is not None and y < begin:
        if str(r['start_precision']).startswith('attested_by'):
            return 'uncertain', 'before_first_listed_attestation_not_known_foundation'
        return 'not_yet', 'before_inherited_start_year'
    if r.get('historical_end_date') and date >= r['historical_end_date']:
        return 'ended_or_transformed', 'after_attested_transition'
    if end is not None and y > end:
        return 'ended_or_transformed', 'after_inherited_end_year'
    if begin is None or (y == begin and not r.get('emergence_date')) or (y == end and not r.get('historical_end_date')):
        return 'uncertain', 'year_boundary_or_unknown_date'
    if r['record_scope'] in {'multi_polity_aggregate', 'community_reference', 'periodization', 'archaeological_or_community_reference', 'institution', 'imperial_framework'}:
        return 'reference_only', 'non_single_territorial_actor'
    return 'provisional_present', 'inherited_interval_only'

overrides = {(x['entity_id'], x['snapshot_date']): x for x in DATA['snapshot_overrides']}
snapshots = {}
for date in DATES:
    rows = []
    for r in master:
        presence, status = infer_presence(r, date)
        row = dict(snapshot_date=date, entity_id=r['id'], canonical_name=r['canonical_name'],
                   region=r['region'], presence=presence, political_status=status, record_scope=r['record_scope'],
                   classification=r['classification'], governing_authority='', political_conditions='',
                   parent_ids=[], source_ids=[], verification='inherited_not_independently_verified',
                   historical_calendar='conventional_source_dates_not_automatically_converted',
                   gameplay_actor_mapping='not_assigned')
        o = overrides.get((r['id'], date))
        if o:
            for key in ['presence', 'governing_authority', 'political_conditions', 'parent_ids', 'source_ids']:
                row[key] = o[key]
            row['political_status'] = o['status']
            row['verification'] = 'listed_claims_reviewed_only'
        rows.append(row)
    order = {'present': 0, 'provisional_present': 1, 'uncertain': 2, 'reference_only': 3,
             'not_as_separate_state': 4, 'not_yet': 5, 'ended_or_transformed': 6}
    snapshots[date] = sorted(rows, key=lambda r: (order.get(r['presence'], 9), r['region'], r['entity_id']))

forms_by_id = {r['event_id']: r for r in DATA['formations']}
name_ids = {r['Polity']: r['ID'] for r in legacy}
formations = []
for f in legacy_forms:
    original_date = f['Earliest eligible (not automatic)']
    row = dict(event_id=f['Event ID'], forms_entity_id=name_ids.get(f['Forms polity'], ''),
               canonical_name=f['Forms polity'], eligibility_year=int(original_date[:4]), eligibility_date=None,
               date_precision='year_inherited_unverified', reported_legacy_date=original_date,
               formation_classification=f['Formation type'], constituent_ids=[],
               legacy_participant_text=f['Participants'], historical_circumstances='',
               historical_prerequisites='', alternative_prerequisites='',
               legacy_mandatory_text=f['Mandatory prerequisites'], legacy_conditional_text=f['Conditional prerequisites'],
               legacy_gameplay_consequences=f['On formation'], legacy_fracture_proposal=f['Dissolution / fracture'],
               disputed_interpretations='', source_ids=[], legacy_source_url=f['Research source'],
               review_status='unreviewed_inherited', eligibility_policy='Never automatic; day-level gate unresolved unless separately sourced.')
    if row['event_id'] in forms_by_id:
        row.update(forms_by_id[row['event_id']])
        row['historical_prerequisites'] = row['historical_circumstances']
    formations.append(row)

relations = DATA['relations']
legacy_relationships = []
for r in legacy:
    for k, kind in [('Predecessor(s)', 'predecessor_claim'), ('Successor(s)', 'successor_claim')]:
        if r[k]:
            legacy_relationships.append(dict(subject_id=r['ID'], relationship_type=kind,
                                             unresolved_target_text=r[k], resolution_status='unresolved_inherited_text'))

dissolutions = list(DATA['dissolutions'])
covered = {r['entity_id'] for r in dissolutions}
for r in master:
    if r['id'] not in covered:
        dissolutions.append(dict(dissolution_id='DS-PENDING-' + r['id'][5:], entity_id=r['id'],
                                 historical_milestone=str(r.get('historical_end_date') or r['end_year']) if (r.get('historical_end_date') or r['end_year']) is not None else None,
                                 date_precision=r['end_precision'], historical_causes='', successor_ids=[], source_ids=[],
                                 conditional_gameplay_proposal='', caution='Inherited endpoint or open interval only; causes and successors not verified.',
                                 review_status='unreviewed_inherited' if int(r['id'][5:]) <= 351 else 'not_researched'))

phases = DATA['phases']
phase_counts = Counter(r['entity_id'] for r in phases)
territory_counts = Counter(r['entity_id'] for r in DATA['territories'])
coverage = []
for r in master:
    coverage.append(dict(entity_id=r['id'], canonical_name=r['canonical_name'], review_status=r['review_status'],
                         fields_with_review=r['verified_fields'], behavioural_phase_count=phase_counts[r['id']],
                         territorial_reference_count=territory_counts[r['id']],
                         behaviour_coverage='partial' if phase_counts[r['id']] else 'not_researched',
                         full_entry_verified=False, priority='P1' if r['id'] in {'DLVA-0001','DLVA-0111','DLVA-0113','DLVA-0154','DLVA-0277','DLVA-0309'} else 'P2'))

issues = list(DATA['issues'])
for r in master:
    # A narrow field review must not silently close an older full-entry issue.
    if r['review_status'] == 'unreviewed_inherited' or r['id'] in DATA.get('inherited_entry_issue_ids_to_retain', []):
        issues.append(dict(issue_id='RQ-ENTRY-' + r['id'][5:], priority='P2', record_ids=r['id'],
                           issue_type='entry_verification', finding='Identity retained; chronology, classifications and inherited source require direct verification.',
                           required_action='Review relevant historical literature, then add claim-level source links and dated behavioural/territorial records.', status='open'))

dictionary = [
    dict(dataset='master_registry', field='id', type='string', definition='Stable DLVA ID; never recycled. New allocations append after the last preserved release ID.'),
    dict(dataset='master_registry', field='canonical_name', type='string', definition='Historical label; an umbrella or research category is not necessarily one state.'),
    dict(dataset='master_registry', field='record_scope', type='enum', definition='Distinguishes political entities, composite frameworks, institutions, aggregates, periodizations and archaeological references.'),
    dict(dataset='master_registry', field='overall_confidence', type='enum', definition='Whole-entry historical confidence is unassessed in this release. A narrow sourced amendment does not certify the entire entry; see verified_fields and per-claim scope.'),
    dict(dataset='master_registry', field='start_year/end_year', type='integer_or_null', definition='Historical bounds at declared precision. An inherited end may mean transformation rather than extinction. Null means unresolved, not eternal existence.'),
    dict(dataset='all', field='ISO date fields', type='historical_date_string', definition='Conventional source-calendar dates, not silently converted to proleptic Gregorian. Stored as sortable text because ordinary Excel date serials do not support the medieval years.'),
    dict(dataset='all', field='date_precision', type='string', definition='Day, month, year, approximate, disputed or process. Year-only bounds do not become January 1 facts.'),
    dict(dataset='all', field='source_ids', type='array_string', definition='Join to sources.source_id. Applies only to the stated claim/scope. Legacy links are retained separately as unverified.'),
    dict(dataset='snapshots', field='presence', type='enum', definition='present=listed sourced claims; provisional_present=inherited interval; uncertain=unresolved date; reference_only=context applicable but not one territorial actor; not_yet; ended_or_transformed; not_as_separate_state. An undated reference may be uncertain at a snapshot.'),
    dict(dataset='snapshots', field='verification', type='enum', definition='A reviewed snapshot note does not certify all territory, rulers or relationships for the entity.'),
    dict(dataset='snapshots', field='parent_ids', type='array_string', definition='Reviewed composite/overlord relationships only. These are historical references, not an implemented gameplay hierarchy.'),
    dict(dataset='behaviour', field='period_begin/period_end', type='precision_qualified_string', definition='Phases bounded by historical milestones or expressly approximate research windows. A year-only boundary is not an exact half-open day interval.'),
    dict(dataset='behaviour', field='interpretation_note', type='string', definition='Separates analytical inference about priorities from directly documented events; no AI weights or decision rules.'),
    dict(dataset='formations', field='eligibility_date', type='historical_date_or_null', definition='Populated only for a specifically reviewed day milestone; null requires day-level resolution or an explicit design choice.'),
    dict(dataset='formations', field='alternative_prerequisites', type='string', definition='Explicit historical-gameplay proposal; not evidence of what actually happened and not an implemented trigger.'),
    dict(dataset='dissolution', field='conditional_gameplay_proposal', type='string', definition='Suggested contingent circumstances; historical dates never force disappearance.'),
    dict(dataset='territorial', field='geographic_precision', type='enum', definition='Regional textual references only in this release. No province allocation, coordinates, terrain or map raster edits.'),
    dict(dataset='coverage', field='full_entry_verified', type='boolean', definition='False for every entry in this working release; field-level reviews must not be promoted to whole-entry certification.'),
    dict(dataset='exports', field='CSV arrays/objects', type='JSON_in_CSV_cell', definition='Arrays and objects are JSON-encoded within an RFC 4180 CSV field; JSON exports retain native arrays. UTF-8 BOM on CSV supports Excel.'),
]

stats = dict(legacy_entries=len(legacy), legacy_formation_events=len(legacy_forms), master_entries=len(master),
             added_entries=len(DATA['additions']), field_amendments=len(changes), sources=len(DATA['sources']),
             reviewed_snapshot_notes=len(overrides), behavioural_phases=len(phases),
             entities_with_behavioural_phases=len(phase_counts), reviewed_formations=len(DATA['formations']),
             reviewed_dissolution_records=len(DATA['dissolutions']), reviewed_relationships=len(relations),
             territorial_references=len(DATA['territories']), partially_reviewed_entries=sum(r['review_status']=='partial_review' for r in master),
             unreviewed_entries=sum(r['review_status']=='unreviewed_inherited' for r in master),
             fully_verified_entries=0, open_research_issues=len(issues), existence_episodes=len(DATA['episodes']),
             snapshot_presence_counts={date:dict(Counter(r['presence'] for r in rows)) for date,rows in snapshots.items()})

datasets = dict(master_registry=master, behaviour=phases, formations=formations, dissolution=dissolutions,
                existence_episodes=DATA['episodes'],
                relationships=relations, territorial=DATA['territories'], research_issues=issues,
                coverage=coverage, sources=DATA['sources'], changes=changes, data_dictionary=dictionary,
                legacy_registry=legacy, legacy_formations=legacy_forms, legacy_relationship_claims=legacy_relationships)
for date, rows in snapshots.items():
    datasets['snapshot_' + date] = rows

def cell(v):
    if isinstance(v, (list, dict)):
        return json.dumps(v, ensure_ascii=False, separators=(',', ':'))
    if isinstance(v, bool):
        return 'true' if v else 'false'
    return '' if v is None else v

for name, rows in datasets.items():
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with (OUT / (name + '.csv')).open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows({k:cell(r.get(k)) for k in fields} for r in rows)
    (OUT / (name + '.json')).write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')

# Independent structural and boundary checks, including cases that defeat year-only filtering.
ids = set(by_id)
assert len(ids) == len(master) == len(legacy) + len(DATA['additions'])
assert {r['ID'] for r in legacy} <= ids
assert len({r['event_id'] for r in formations}) == len(legacy_forms)
assert all(r['Formation event ID'] in {f['event_id'] for f in formations} for r in legacy if r['Formation event ID'])
assert overrides[('DLVA-0113','1320-01-01')]['presence'] == 'not_yet'
assert infer_presence(by_id['DLVA-0038'], '1707-01-01')[0] == 'not_yet'
assert infer_presence(by_id['DLVA-0038'], '1707-05-01')[0] == 'provisional_present'
assert infer_presence(by_id['DLVA-0113'], '1320-01-19')[0] == 'not_yet'
assert infer_presence(by_id['DLVA-0113'], '1320-01-20')[0] == 'provisional_present'
assert infer_presence(by_id['DLVA-0108'], '1000-01-01')[0] == 'uncertain'
assert by_id['DLVA-0001']['end_year'] == 1620
assert by_id['DLVA-0019']['end_year'] is None
assert by_id['DLVA-0277']['start_year'] is None
for name, rows in datasets.items():
    for r in rows:
        for source in r.get('source_ids', []):
            assert source in source_by_id, (name, source)
        for k in ['entity_id','subject_id','object_id','forms_entity_id']:
            if r.get(k):
                assert r[k] in ids, (name, k, r[k])
        for k in ['parent_ids','successor_ids','constituent_ids']:
            assert all(v in ids for v in r.get(k, [])), (name,k)
assert all(len(rows) == len(master) for rows in snapshots.values())
assert all(not r['full_entry_verified'] for r in coverage)

# Historical release builds still generate their workbook from the research dataset.
import shutil

workbook = RELEASE / workbook_name
if tracked_workbook is None:
    from build_registry_workbook import write_workbook

    write_workbook(workbook, datasets, stats, DATA['version'], DATA['release_date'])
else:
    with workbook.open('xb') as stream:
        stream.write(tracked_workbook)
manifest = dict(project='Deus Lo Vult: Ascendance', release=DATA['version'], release_date=DATA['release_date'],
    status='working_research_release_partial_claim_review', parent_release='0.2.0',
    database_coverage=['1000-01-01','1799-12-31'], research_snapshot_dates=DATES,
    research_snapshots_are_playable_bookmarks=False, statistics=stats,
    source_commit='e47832befd58fa5f21b938829d6bb6ac248d935d',
    frozen_registry_020_workbook_sha256='ab0fa536914457df154d051403b0bdf29e1137b472480655bb902c19bfc616ee',
    workbook=workbook.name, workbook_sha256=hashlib.sha256(workbook.read_bytes()).hexdigest(),
    source_extracts=[dict(path=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
                     for p in [SOURCE/'faction_registry_read.csv',SOURCE/'formation_events_read.csv']],
    date_policy='Source calendars and declared precision; no year-only event becomes January 1.',
    limitations=['No whole entry certified in full.', 'New reference links do not certify summer 1180 governments or borders.',
                 'Most inherited records remain unreviewed.', 'Source access limits are listed per source.',
                 'No map, ownership, faction-slot, AI-profile or runtime-script changes.'])
(RELEASE/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
for name in ['curation.json','editor-reference-links.json','source-access.json','BASELINE_AUDIT.json','BATCH_REPORT.md','VERSION_HISTORY.md']:
    p=ROOT/'historical-registry/research'/name
    if p.exists():
        dest=RELEASE/'research'/name;dest.parent.mkdir(exist_ok=True);shutil.copyfile(p,dest)
        preserved=RELEASE/'reproduce/historical-registry/research'/name
        preserved.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,preserved)
if editor_links is not None:
    with (RELEASE / 'research/editor-reference-links-v3.json').open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(json.dumps(editor_links, ensure_ascii=False, indent=2) + '\n')
for p in SOURCE.iterdir():
    dest=RELEASE/'reproduce/historical-registry/research/legacy'/p.name
    dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
for name in ['curation.json','editor-reference-links.json','source-access.json']:
    dest=RELEASE/'reproduce/historical-registry/research'/name
    shutil.copyfile(ROOT/'historical-registry/research'/name,dest)
for name in ['build_registry_release.py','build_registry_workbook.py','validate_registry_release.py','package_registry_release.py']:
    dest=RELEASE/'reproduce/tools'/name;dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(ROOT/'tools'/name,dest)
(RELEASE/'README.md').write_text(f"""# DLVA faction registry {DATA['version']}

Worldwide history, 1000–1799. Working release with field-level review only.
Start with research/BATCH_REPORT.md and the workbook Overview. manifest.json records counts.

exports/ provides matching UTF-8 CSV and JSON tables, including every entity at each
January 1 research snapshot. These dates are not approved playable bookmarks.
Lists and objects are JSON-encoded in CSV/workbook cells and native in JSON.
Unknown bounds remain null/blank. A reference link to an editor slot is not an
owner mapping, a shared ruler, or proof of a medieval united state.

All original IDs, legacy fields and formation designs remain. Source coverage is
partial; blank behavior is unknown. The source catalogue and research/source-access.json
state exactly what was read, including Marajoara abstract/preview restrictions.

To reproduce in an environment with Python and openpyxl==3.1.5:
`python reproduce/tools/build_registry_release.py --output /new/empty/directory`
Then run `python reproduce/tools/validate_registry_release.py --release /new/empty/directory`.
The builders operate on the included curation and legacy extracts and do not require
GitHub, a game installation or credentials. The workbook has static overview counts,
sortable tables and frozen headers; no formula engine is required.
""",encoding='utf-8')
print(json.dumps(stats,ensure_ascii=False,indent=2))
