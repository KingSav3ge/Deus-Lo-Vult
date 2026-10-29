"""Read-only reconciliation of the user-designated V8 baseline with registry 0.2.0."""
import csv
import hashlib
import json
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SRC = HERE / 'sources'
OUT = ROOT / 'outputs' / 'dlva-v8-registry-baseline-v0_1'
OUT.mkdir(parents=True, exist_ok=True)
COMMIT = '37f4e4a5f7a3a7ea3cee656eaaddd5ead69d63c4'
REPOSITORY = 'KingSav3ge/Deus-Lo-Vult'
DOWNLOAD = 'https://github.com/KingSav3ge/Deus-Lo-Vult/blob/main/downloads/ascendance-geography-factions-v8.zip?raw=true'

# Retained API text reproduces the exact checked input bytes without modifying
# the game package or requiring repository credentials.
payload = json.loads((HERE / 'source-payload.json').read_text(encoding='utf-8'))
for item in payload['files']:
    rel = Path(item['path'])
    assert not rel.is_absolute() and '..' not in rel.parts
    destination = SRC / rel
    if not destination.exists():
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(item['text'].encode('utf-8'))

def read_csv(p):
    with (SRC / p).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def read_json(p):
    return json.loads((SRC / p).read_text(encoding='utf-8-sig'))

roster = read_csv('FACTION-ROSTER.csv')
actor_history = read_csv('FACTION-ROSTER-WITH-HISTORY.csv')
crosswalk = read_csv('historical-registry/registry-editor-crosswalk.csv')
snapshot = read_csv('historical-registry/historical-snapshot-1180.csv')
master = read_csv('HISTORICAL-FACTION-REGISTRY.csv')
inventory = read_json('PACKAGE-CONTENTS.json')
manifest = read_json('manifest-standalone.json')
policy = read_json('config/campaign-bookmarks.json')
evidence = json.loads((HERE / 'package-evidence.json').read_text(encoding='utf-8'))
receipt = json.loads(evidence['files'][0]['text'])
published_validation = json.loads(evidence['files'][1]['text'])
payload = json.loads((HERE / 'source-payload.json').read_text(encoding='utf-8'))

hash_checks = []
for source in payload['files']:
    p = SRC / source['path']
    b = p.read_bytes()
    digest = hashlib.sha256(b).hexdigest()
    blob = hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest()
    expected = inventory['files'].get(source['path'])
    row = dict(path=source['path'], bytes=len(b), sha256=digest, git_blob_sha1=blob,
               github_blob_matches=(not source.get('sha') or blob == source['sha']),
               package_inventory_sha256=expected['sha256'] if expected else None,
               package_inventory_match=(digest == expected['sha256']) if expected else None)
    assert row['github_blob_matches'], row
    assert row['package_inventory_match'] is not False, row
    hash_checks.append(row)
assert receipt['sha256'] == evidence['archive_sha256'] == published_validation['standalone_package_sha256']
assert receipt['bytes'] == evidence['archive_blob']['size']
assert len(inventory['files']) + 1 == receipt['payload_files']

roster_ids = {r['canonical_id'] for r in roster}
master_ids = {r['id'] for r in master}
assert len(roster_ids) == len(roster) == 93
assert len(master_ids) == len(master) == 351
assert {r['entity_id'] for r in crosswalk} == master_ids
assert {r['entity_id'] for r in snapshot} == master_ids
assert {r['Editor faction ID'] for r in actor_history} == roster_ids
assert all(r['automatic_ownership_assignment'].lower() == 'false' for r in crosswalk)

def without_comments(text):
    return '\n'.join(line.split(';', 1)[0] for line in text.splitlines())

sm_text = without_comments((SRC / 'data/descr_sm_factions.txt').read_text(encoding='utf-8-sig'))
sm_ids = re.findall(r'^\s*faction\s+([^,\s]+)', sm_text, re.M)
assert len(sm_ids) == len(set(sm_ids)) == 93
assert set(sm_ids) == roster_ids

strat = without_comments((SRC / 'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt').read_text(encoding='utf-8-sig'))
assert re.search(r'^start_date\s+1180\s+summer\s*$', strat, re.M)
parts = re.split(r'^faction\s+([^,\s]+)[^\n]*\n', strat, flags=re.M)
owned = {}
for i in range(1, len(parts), 2):
    actor, body = parts[i], parts[i+1]
    assert actor not in owned
    owned[actor] = re.findall(r'^\s*region\s+(\S+)', body, re.M)
    assert len(owned[actor]) == len(set(owned[actor])), actor
assert set(owned) <= roster_ids
all_regions = [region for regions in owned.values() for region in regions]
assert len(all_regions) == len(set(all_regions)) == 547
for r in roster:
    assert int(r['owned_regions']) == len(owned.get(r['canonical_id'], [])), r['canonical_id']

master_by_id = {r['id']: r for r in master}
snapshot_by_id = {r['entity_id']: r for r in snapshot}
history_by_actor = {r['Editor faction ID']: r for r in actor_history}
refs_by_actor = defaultdict(list)
links = []
for r in crosswalk:
    for actor in json.loads(r['editor_faction_ids']):
        assert actor in roster_ids
        refs_by_actor[actor].append(r)
        s = snapshot_by_id[r['entity_id']]
        links.append(dict(editor_faction_id=actor, entity_id=r['entity_id'],
                          canonical_historical_name=r['canonical_name'], identity_relation=r['identity_relation'],
                          integration_role=r['integration_role'], record_scope=r['record_scope'],
                          january_1180_presence=s['presence'], january_1180_verification=s['verification'],
                          registry_review_status=r['registry_review_status'],
                          exact_equivalence_asserted=(r['identity_relation'] == 'same_polity'),
                          automatic_ownership_assignment=False))
for actor, row in history_by_actor.items():
    old = {s.strip() for s in row['Historical registry IDs'].split(';') if s.strip()}
    new = {r['entity_id'] for r in refs_by_actor[actor]}
    assert old == new, (actor, old ^ new)

aliases = {
    'timurids': ('Kingdom of Georgia', 'DLVA-0205', 'The engine token is a legacy slot name. It is not Timurid government in the 1180 fixture.'),
    'russia': ('Novgorod', 'DLVA-0136', 'The slot represents Novgorod; later Russian title phases and formations are separate identities.'),
    'spain': ('Castile in the 1180 fixture', 'DLVA-0003', 'The bare engine token does not imply a unified Spanish monarchy or automatic 1230 union.'),
    'dlva_timurid_empire': ('Timurid Empire, later slot', 'DLVA-0190', 'Separate from the legacy timurids token used for Georgia.'),
    'dlva_russia_formed': ('Later Russian formation slot', '', 'Formation and phase eligibility require historical and implementation review.'),
    'dlva_spain_formed': ('Later Spanish composite formation slot', 'DLVA-0019', 'Not the starting Castilian government simply because a slot exists.'),
}
alias_rows = [dict(editor_faction_id=k, represented_context=v[0], historical_reference_id=v[1], caution=v[2]) for k,v in aliases.items()]

actors = []
queue = []
for r in roster:
    actor = r['canonical_id']
    refs = refs_by_actor[actor]
    assigned = len(owned.get(actor, []))
    dated = [x['entity_id'] for x in refs if snapshot_by_id[x['entity_id']]['presence'] in {'present','provisional_present'}]
    unresolved = [x['entity_id'] for x in refs if snapshot_by_id[x['entity_id']]['presence'] in {'uncertain','reference_only'}]
    if actor == 'slave':
        status = 'technical_independent_actor_container'
        priority = 'not_applicable'
    elif not refs:
        status = 'placed_without_historical_record' if assigned else 'unplaced_without_historical_record'
        priority = 'P1' if assigned else 'P2'
    elif assigned and not dated:
        status = 'placed_with_only_uncertain_or_aggregate_references' if unresolved else 'placed_with_only_other_period_references'
        priority = 'P1'
    else:
        status = 'dated_reference_available_partial_review' if assigned else 'unplaced_with_reference_links'
        priority = 'P2' if assigned else 'P3'
    actors.append(dict(editor_faction_id=actor, v8_display_name=r['display_name'],
                       registered_culture=r['culture'], descriptor_origin_tag=r['descriptor_status'],
                       assigned_region_count=assigned, assigned_region_ids_as_supplied=owned.get(actor, []),
                       historical_entity_ids=[x['entity_id'] for x in refs],
                       january_1180_dated_reference_ids=dated, january_1180_uncertain_or_aggregate_ids=unresolved,
                       alignment_status=status, research_priority=priority,
                       current_ai_label=r['ai_label'],
                       alias_caution=aliases.get(actor, ('','',''))[2],
                       summer_1180_identity_certified=False, automatic_gameplay_changes=False))
    if status in {'placed_without_historical_record','unplaced_without_historical_record'}:
        queue.append(dict(research_task_id='V8-IDENTITY-' + actor, editor_faction_id=actor, priority=priority,
                          task='Research and register the represented political communities or historical actor; allocate stable historical IDs only after identification.',
                          reason='No historical registry ID exists in the supplied V8 crosswalk.',
                          assigned_region_count=assigned, target_workspace='Historical Registry',
                          caution='An editor label is not evidence of one sovereign state, an exact foundation date or fixed community boundaries.'))
    elif priority == 'P1':
        queue.append(dict(research_task_id='V8-PERIOD-' + actor, editor_faction_id=actor, priority=priority,
                          task='Research an actor-specific identity and period record for the installed fixture; preserve later title or aggregate links as separate references.',
                          reason=status, assigned_region_count=assigned, target_workspace='Historical Registry',
                          caution='This is a research gap, not an instruction to erase an existing placement. January 1 and an unspecified summer turn are different dates.'))

special = [
    ('milan','V8 calls this actor Lega Lombarda, while its only historical link is the later Duchy of Milan. Distinguish league, commune and ducal identities before proposing a mapping.'),
    ('zengids_aleppo','Research the Aleppo government as a distinct branch rather than using only the broad Zengid-states aggregate.'),
    ('zengids_mosul','Research the Mosul government as a distinct branch; summer 1180 succession timing needs an explicit scenario-date decision.'),
    ('mayans','The Maya umbrella has references to multiple states and periods. Its Petén reference is explicitly not an approved owner mapping; subdivide political identities using evidence.'),
    ('dlva_haudenosaunee','Iroquoian communities are not automatically identical to a confederacy with disputed foundation chronology.'),
]
for actor, finding in special:
    specific=dict(research_task_id='V8-SPECIFIC-' + actor, editor_faction_id=actor, priority='P1',
                  task=finding, reason='Specific identity or branch needs evidence beyond a broad reference link.',
                  assigned_region_count=len(owned.get(actor, [])), target_workspace='Historical Registry',
                  caution='Recommend any resulting owner or personality change to its responsible workspace; do not modify it here.')
    existing=next((q for q in queue if q['editor_faction_id']==actor),None)
    if existing:
        specific['research_task_id']=existing['research_task_id']
        existing.update(specific)
    else:
        queue.append(specific)
assert len({q['editor_faction_id'] for q in queue}) == len(queue)

unmapped = [a for a in actors if not a['historical_entity_ids'] and a['editor_faction_id'] != 'slave']
placed_unmapped = [a for a in unmapped if a['assigned_region_count']]
stats = dict(editor_entries=len(roster), technical_entries=1, nontechnical_entries=len(roster)-1,
             placed_editor_entries=sum(a['assigned_region_count']>0 for a in actors),
             unplaced_editor_entries=sum(a['assigned_region_count']==0 for a in actors),
             assigned_regions=len(all_regions), historical_records=len(master),
             historical_records_with_editor_links=sum(bool(json.loads(r['editor_faction_ids'])) for r in crosswalk),
             historical_records_without_editor_links=sum(not json.loads(r['editor_faction_ids']) for r in crosswalk),
             editor_entries_with_historical_links=sum(bool(a['historical_entity_ids']) for a in actors),
             unmapped_nontechnical_entries=len(unmapped), placed_unmapped_entries=len(placed_unmapped),
             regions_held_by_placed_unmapped_entries=sum(a['assigned_region_count'] for a in placed_unmapped),
             historical_editor_link_pairs=len(links), research_tasks=len(queue))

baseline = dict(schema_version=1, baseline_id='DLVA-V8-' + COMMIT[:12],
                designation='User-designated current V8 faction-registry baseline', pinned_on='2026-10-29',
                authoritative_download=DOWNLOAD, repository=REPOSITORY, repository_commit=COMMIT,
                archive=dict(path='downloads/ascendance-geography-factions-v8.zip',sha256=receipt['sha256'],
                             git_blob_sha1=evidence['archive_blob']['sha'],bytes=receipt['bytes'],
                             binary_downloaded_or_CRC_checked_in_this_run=False,
                             published_validation_status=published_validation['status'],
                             verification_scope='ZIP digest and prior validation are repository evidence. Registry input file bytes independently match their Git blobs and recorded package inventory.'),
                installed_fixture=dict(campaign='Ascendance_Editing',seasonal_start='1180 summer',
                                       purpose='Editor placement dataset; not a certified playable campaign'),
                historical_scope=['1000-01-01','1799-12-31'], registry_version='0.2.0',
                registry_workbook_sha256='ab0fa536914457df154d051403b0bdf29e1137b472480655bb902c19bfc616ee',
                research_snapshot_dates=policy['registry_research_snapshots'],
                research_snapshots_are_locked_campaign_starts=policy['research_snapshot_dates_are_locked_campaign_starts'],
                playable_bookmark_selection_status=policy['selection_status'],
                statistics=stats, automatic_ownership_changes=False, automatic_personality_changes=False,
                historical_claims_independently_reverified_by_alignment=False,
                scope_rule='V8 defines represented editor actors and placements. The worldwide historical registry remains broader and retains all stable IDs. Neither dataset automatically establishes sovereignty, borders or formation outcomes.')

datasets = {'editor_actor_registry':actors,'historical_editor_links':links,'unmapped_editor_actors':unmapped,
            'research_tasks':queue,'legacy_engine_aliases':alias_rows,'verified_input_hashes':hash_checks}
def csv_cell(v):
    if isinstance(v,(list,dict)):
        return json.dumps(v,ensure_ascii=False,separators=(',',':'))
    if isinstance(v,bool):
        return 'true' if v else 'false'
    return '' if v is None else v
for name,rows in datasets.items():
    (OUT/(name+'.json')).write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with (OUT/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields)
        writer.writeheader()
        writer.writerows({k:csv_cell(r.get(k)) for k in fields} for r in rows)
(OUT/'V8_BASELINE.json').write_text(json.dumps(baseline,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'VALIDATION.json').write_text(json.dumps(dict(status='PASS',checks=[
    'Input Git blob and package-inventory hashes agree.',
    'All 93 editor IDs equal the engine faction-definition IDs.',
    '547 unique assigned regions reconcile with the roster for every actor.',
    'All 351 historical records and snapshot IDs are retained.',
    'Two supplied crosswalk directions resolve to the same link pairs.',
    'Technical independent container is separated from historical research gaps.',
    'No automatic ownership or personality changes are proposed by the data.'
],statistics=stats,limits=['No independent ZIP-byte/CRC test in this run.','No new historical certification.','No runtime or map change.']),indent=2),encoding='utf-8')

summary=f'''DLVA V8 FACTION REGISTRY BASELINE — 2026-10-29

The user-designated standalone V8 package is the baseline for represented editor identities and placements. This supplement reconciles its matching committed inputs with historical registry 0.2.0. It does not replace the worldwide 1000–1799 historical catalogue.

Pinned repository commit: {COMMIT}
Standalone ZIP SHA-256: {receipt['sha256']}
Download: {DOWNLOAD}

The 93 editor entries contain 92 nontechnical entries and one technical independent-actor container. There are 65 entries with assigned regions and 28 without assigned regions. All 547 unique region assignments reconcile with the roster. All 351 research IDs are retained.

{stats['editor_entries_with_historical_links']} editor entries have supplied historical links. {len(unmapped)} nontechnical entries lack them; {len(placed_unmapped)} of those are placed and hold {stats['regions_held_by_placed_unmapped_entries']} regions. These missing links are research gaps, not evidence that an Indigenous community should be removed or replaced by an invented united state. The linked historical records number {stats['historical_records_with_editor_links']}; another {stats['historical_records_without_editor_links']} remain valid research-only references without current editor slots.

Immediate identity distinctions:
  timurids: Georgia in the current fixture; the later Timurid Empire has a separate slot.
  russia: Novgorod in the current fixture; later Russian formations are separate.
  spain: Castile in the current fixture; later union and title phases are separate.
  milan: displayed as Lega Lombarda but linked only to the later Duchy of Milan; distinguish alliance, commune and duchy before amending historical mappings.
  zengids_aleppo / zengids_mosul: separate editor governments currently linked to one broad Zengid-states aggregate.
  mayans / dlva_haudenosaunee: regional or community references do not prove that a particular later state or confederacy governed the existing placed regions.

The installed fixture starts in summer 1180. The January 1 snapshots of 1000, 1180, 1320 and 1548 remain historical research views; current repository policy leaves event-based playable bookmarks undecided. January 1 cannot certify the identity or ruler at an unspecified summer turn. Unknown history and later titles remain explicit.

Files:
  V8_BASELINE.json: immutable source identity, date roles, scope and counts.
  editor_actor_registry.csv/json: one row per V8 editor actor with source region assignments and historical reference IDs.
  historical_editor_links.csv/json: the supplied many-to-many mapping, preserving its interpretation limits.
  unmapped_editor_actors.csv/json: nontechnical editor entries needing historical records.
  research_tasks.csv/json: prioritized identity, branch and community research.
  legacy_engine_aliases.csv/json: important engine-token distinctions.
  verified_input_hashes.csv/json and VALIDATION.json: independently checked input integrity and structural results.

CSV arrays use JSON inside CSV cells; JSON exports retain arrays and booleans. Historical IDs are not allocated to unidentified communities. Actor labels and technical culture tags are source data, not proof of one sovereign nation or a founding date. Assigned regions are the editing fixture as supplied, not independently verified historical borders.

ZIP inspection limit: the connection cannot transfer the binary ZIP. Its digest, size and prior validation are repository evidence; the roster, crosswalk, snapshot, policy, faction definitions and campaign text were independently checked against Git blobs and recorded package hashes. No claim of a fresh archive CRC or game-runtime test is made.

The Historical Registry owns canonical identities, chronology and evidence. Map Development owns territorial placement. AI Personalities owns behavioral implementation. This supplement makes no ownership, terrain, AI or M2EX changes and is not automatically published to the repository or synchronized with other chats.
'''
(OUT/'README.txt').write_text(summary,encoding='utf-8')

archive=OUT/'DLVA_V8_Registry_Baseline_v0.1.0.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p in sorted(OUT.iterdir()):
        if p.is_file() and p.suffix!='.zip':
            z.write(p,p.name)
    for name in ['build_alignment.py','source-payload.json','package-evidence.json']:
        z.write(HERE/name,'reproduce/workspace/artifacts/v8-registry-baseline/'+name)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
print(json.dumps(dict(statistics=stats,archive=str(archive),archive_bytes=archive.stat().st_size),ensure_ascii=False,indent=2))
