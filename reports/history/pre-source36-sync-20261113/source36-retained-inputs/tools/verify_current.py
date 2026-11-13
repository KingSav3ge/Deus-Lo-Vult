"""Verify the consolidated checkout and its optional editor-ready archive."""
import argparse
import contextlib
import hashlib
import io
import json
import re
import runpy
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_DIRS = {'.git', 'downloads', '__pycache__', '.venv'}
REPORT = 'reports/current-build-validation.json'
RETAINED_OPTIONAL_ARCHIVE = 'optional-review/J04/DLVA-J04-conservative-old-world.zip'
RETAINED_REVIEW_ARCHIVES = {RETAINED_OPTIONAL_ARCHIVE,
    'regional-maps/old-world-conservative-v2/evidence/DLVA-J04-conservative-old-world.zip'}


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def payload_files(root=ROOT):
    build_path = root/'CURRENT-BUILD.json'
    source_only = (build_path.is_file() and json.loads(build_path.read_text(encoding='utf-8'))
                   .get('source_distribution', {}).get('kind') == 'hydrated_git_checkout')
    for p in sorted(root.rglob('*')):
        rel = p.relative_to(root)
        if any(part in EXCLUDED_DIRS for part in rel.parts) or p.name == '.git':
            continue
        if source_only and rel.as_posix() in RETAINED_REVIEW_ARCHIVES:
            continue
        if p.is_symlink():
            raise ValueError(f'Symlink in delivery: {rel}')
        if p.is_file() and p.suffix not in {'.pyc', '.pyo'}:
            yield p


def inventory(root=ROOT):
    return {p.relative_to(root).as_posix(): {'bytes':p.stat().st_size, 'sha256':sha(p)}
            for p in payload_files(root)
            if p.relative_to(root).as_posix() not in {'PACKAGE-CONTENTS.json', REPORT}}


def verify(root=ROOT, archive=False):
    build = json.loads((root/'CURRENT-BUILD.json').read_text(encoding='utf-8'))
    checks = {}
    details = {}
    def check(name, good, detail=None):
        checks[name] = bool(good)
        if detail is not None:
            details[name] = detail

    pointers = []
    for p in payload_files(root):
        with p.open('rb') as f:
            if f.read(64).startswith(b'version https://git-lfs.github.com/spec/v1'):
                pointers.append(p.relative_to(root).as_posix())
    check('all_delivery_bytes_materialized_no_LFS_pointers', not pointers, pointers)
    if pointers:
        return {'status':'FAIL','checks':checks,'details':details,
                'resolution':'Hydrate required Git LFS source assets; exclude historical archives. See OPEN-IN-EDITOR.txt.'}
    native = {p.relative_to(root/'data').as_posix(): {'bytes':p.stat().st_size, 'sha256':sha(p)}
              for p in (root/'data').rglob('*') if p.is_file()}
    check('all_391_native_files_match_current_declared_manifest', native == build['native_data'] and len(native) == 391)
    from verify_current_1180_source import verify_profile, builder as profile_builder
    try:
        current_1180 = verify_profile(root)
        check('current_1180_profile_repository_sources_and_exact_observed_binding',
              current_1180['status'] == 'PASS_REPOSITORY_SOURCE_GATE', current_1180)
    except (profile_builder.BuildError, OSError, ValueError, KeyError) as error:
        check('current_1180_profile_repository_sources_and_exact_observed_binding', False, str(error))
    if build.get('faction_display_names'):
        from verify_faction_display_names import verify as verify_names
        naming = verify_names(root)
        check('English_faction_values_keys_aliases_dates_and_display_views', naming['status'] == 'PASS', naming)
    source = json.loads((root/'manifest-standalone.json').read_text(encoding='utf-8'))
    check('current_native_manifest_agrees', source['active_data'] == native and source['counts'] == build['counts'])
    repo = json.loads((root/'repository-manifest.json').read_text(encoding='utf-8'))
    check('repository_metadata_describes_current_native_source', repo['checkpoint'] == build['checkpoint']
          and repo['native_source_commit'] == build['source_commit'] and repo['native_data_files'] == len(native))
    if build.get('edition'):
        coordination = json.loads((root/'config/dlva-coordination.json').read_text(encoding='utf-8'))
        check('combined_edition_and_primary_source_agree',
              build['edition'] == source['edition'] == repo['edition'] == coordination['edition']
              and build['checkpoint'] == source['checkpoint'] == repo['checkpoint']
              and build['branch'] == repo['branch'] == coordination['primary_branch'] == 'main'
              and build['qualification'] == source['qualification'] == repo['qualification']
              == coordination['qualification'] == 'source_editor_checkpoint'
              and build['combined_source']['reviewed_owner_commits'] ==
              {d['workstream']: d['commit'] for d in coordination['selected_deliveries']})
    expected = json.loads((root/'PACKAGE-CONTENTS.json').read_text(encoding='utf-8'))
    check('current_payload_inventory_exact', inventory(root) == expected['files'])
    distribution = build.get('source_distribution', {})
    if distribution.get('kind') == 'hydrated_git_checkout':
        check('single_authoritative_hydrated_source_policy',
              distribution == source.get('source_distribution') == repo.get('source_distribution')
              == coordination.get('source_distribution')
              and distribution.get('branch') == 'main'
              and distribution.get('archive_required') is False
              and distribution.get('requires_LFS_hydration') is True
              and distribution.get('retained_optional_archives') == [RETAINED_OPTIONAL_ARCHIVE,
                  'regional-maps/old-world-conservative-v2/evidence/DLVA-J04-conservative-old-world.zip']
              and 'current_download' not in build)
    else:
        check('single_current_download_policy', build['current_download'] == 'downloads/dlv-ascendance-current.zip'
              and not list((root/'downloads').glob('ascendance-*.zip')))

    # The inspected, published V3 checker validates native RGB, markers, access and HGT.
    capture = io.StringIO()
    try:
        with contextlib.redirect_stdout(capture):
            runpy.run_path(str(root/'verify_download.py'))['run'](root)
        portable = json.loads(capture.getvalue())
        check('portable_native_checks', portable['status'] == 'PASS' and len(portable['checks']) == 21, portable)
    except SystemExit:
        check('portable_native_checks', False, capture.getvalue())

    registry = json.loads((root/'historical-registry/faction-registry.json').read_text(encoding='utf-8'))
    profiles = json.loads((root/'Ascendance_AI/personalities.json').read_text(encoding='utf-8'))
    registry_ids = {r['id'] for r in registry['records']}
    registry_meta = repo['historical_registry']
    check('registry_declared_release_and_preserved_ids_agree',
          registry['registry_version'] == build['registry_version'] == registry_meta['version']
          and len(registry['records']) == len(registry_ids) == build['registry_records'] == registry_meta['records']
          and {f'DLVA-{n:04}' for n in range(1,352)} <= registry_ids
          and sha(root/'historical-registry'/registry['source_workbook']) == registry['source_workbook_sha256'] == registry_meta['source_workbook_sha256'])
    check('all_109_personality_profiles_and_active_database_agree', len(profiles) == 109
          and sha(root/'Ascendance_AI/data/descr_campaign_ai_db_ex.xml') == sha(root/'data/descr_campaign_ai_db_ex.xml'))
    if build.get('edition'):
        from verify_current_matrix import verify as verify_matrix
        matrix = verify_matrix(root)
        check('current_matrix_matches_combined_registry_and_native_inputs', matrix['status'] == 'PASS', matrix)
    faiths = (root/'data/descr_religions_lookup.txt').read_text().split()
    check('twelve_religions_preserve_original_six_indices', len(faiths) == len(set(faiths)) == 12
          and faiths[:6] == ['catholic','orthodox','islam','judaism','pagan','heretic'])
    vectors = re.findall(r'(?m)^\s*religions\s+([^\r\n;]+)', (root/'data/world/maps/base/descr_regions.txt').read_text())
    parsed = [dict((k,int(v)) for k,v in re.findall(r'(\w+)\s+(\d+)', line)) for line in vectors]
    check('all_1874_religion_vectors_cover_twelve_slots_and_total_100', len(parsed) == 1874
          and all(set(v) == set(faiths) and sum(v.values()) == 100 for v in parsed))
    guild_text = (root/'data/export_descr_guilds.txt').read_text()
    from integrate_reconciliation import sections
    guild_records = sections(guild_text, ['Guild', 'Trigger'])
    guild_ids = [r['id'] for r in guild_records if r['kind'] == 'guild']
    trigger_ids = [r['id'] for r in guild_records if r['kind'] == 'trigger']
    check('nineteen_guilds_and_310_accepted_triggers', len(guild_ids) == len(set(guild_ids)) == 19
          and len(trigger_ids) == len(set(trigger_ids)) == 310)
    target = json.loads((root/'config/runtime-target.json').read_text(encoding='utf-8'))
    if build.get('map_refinement'):
        previous = build['previous_runtime_validation']
        check('runtime_observations_scoped_to_exact_predecessor', build['runtime_tested'] is False
              and not any(build['runtime_validation'].values())
              and previous['baseline_commit'] == 'e47832befd58fa5f21b938829d6bb6ac248d935d'
              and previous['results']['map_cache_compiled'] is True
              and previous['results']['campaign_start_stable'] is False
              and previous['map_features_sha256'] == target['tested_map_features_sha256']
              and previous['map_features_sha256'] != native['world/maps/base/map_features.tga']['sha256'])
        from audit_physical_refinement import audit as audit_physical
        physical = audit_physical(root)
        check('current_physical_refinement_checks', physical['status'] == 'PASS', physical)
    else:
        check('M2EX_runtime_attempts_and_unpassed_campaign_start_reported', build['runtime_tested'] is True
              and build['runtime_validation']['map_cache_compiled'] is True
              and build['runtime_validation']['campaign_start_stable'] is False)
    check('runtime_target_and_unverified_playability_preserved',
          build['runtime_verified_playable'] is False and build['requires_expanded_M2EX_support'] is True
          and target['template_received'] is True and target['runtime_verified_playable'] is False)
    from verify_runtime_map import verify as verify_map_amendments
    amendments=verify_map_amendments(root)
    check('exact_runtime_map_amendments_and_sealed_source_reconstruction',amendments['status']=='PASS',amendments)
    from prepare_runtime_overlay import validate_overlay
    try:
        overlay=validate_overlay(root)
        check('runtime_overlay_bytes_match_manifest',overlay['historical_bookmark_certified'] is False
              and overlay['status']=='PROVISIONAL_SANDBOX_CAMPAIGN_START_CRASH')
    except (ValueError,OSError) as error:
        check('runtime_overlay_bytes_match_manifest',False,str(error))
    if build.get('runtime_source_preflight'):
        from verify_runtime_source import verify as verify_runtime_source
        runtime_source = verify_runtime_source(root)
        check('runtime_source_bindings_and_provisional_ownership_resolve',
              runtime_source['status'] == 'PASS'
              and runtime_source['native_tested'] is False
              and runtime_source['runtime_verified'] is False, runtime_source)
    if build.get('ai_lifecycle_audit'):
        from verify_ai_lifecycle import verify as verify_lifecycle
        lifecycle = verify_lifecycle(root)
        check('current_leader_lifecycle_evidence_matches_source_and_csv',
              lifecycle['status'] == 'PASS', lifecycle)
    if build.get('research_evidence_packets'):
        from verify_research_packets import verify as verify_research
        research = verify_research(root)
        check('research_packets_preserve_baselines_and_resolve_structural_joins',
              research['status'] == 'PASS', research)
    if (root/'integration/coordinator/UNIFIED-SOURCE-MANIFEST.json').exists():
        from verify_unified_source import verify as verify_unified
        unified = verify_unified(root)
        check('unified_inclusion_hydration_and_held_boundaries', unified['status'] == 'PASS', unified)
    audit = json.loads((root/'reports/consolidation/branch-audit.json').read_text(encoding='utf-8'))
    check('eight_source_branches_dispositioned', len(audit['branches']) == 8
          and all(row['commit'] and row['disposition'] for row in audit['branches']))
    if archive and distribution.get('archive_required') is False:
        check('no_active_archive_in_hydrated_source_workflow', False,
              'Use source verification without --archive; existing archives are historical only.')
    elif archive:
        p = root/build['current_download']
        receipt = json.loads(p.with_suffix('.zip.receipt.json').read_text(encoding='utf-8'))
        check('archive_checksum_and_size', sha(p) == receipt['sha256'] and p.stat().st_size == receipt['bytes'])
        files = {p.relative_to(root).as_posix():p for p in payload_files(root)}
        with zipfile.ZipFile(p) as z:
            prefix = build['download_root']+'/'
            names = z.namelist()
            check('archive_single_safe_root_and_unique_paths', all(n.startswith(prefix) and '..' not in Path(n).parts for n in names)
                  and len(names) == len(set(n.casefold() for n in names)))
            received = {n.removeprefix(prefix):hashlib.sha256(z.read(n)).hexdigest() for n in names}
            check('every_archive_member_matches_current_checkout', received == {n:sha(p) for n,p in files.items()})
            check('archive_CRC_and_member_receipt', z.testzip() is None and received == {n:v['sha256'] for n,v in receipt['files'].items()})
    return {'status':'PASS' if all(checks.values()) else 'FAIL', 'checks':checks, 'details':details,
            'branch':build['branch'], 'source_commit':build['source_commit'], 'native_files':len(native),
            'edition':build.get('edition'), 'qualification':build.get('qualification'),
            'runtime_tested':build['runtime_tested'],'runtime_verified_playable':False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=ROOT)
    p.add_argument('--archive',action='store_true')
    p.add_argument('--output',type=Path)
    a = p.parse_args()
    result = verify(a.root.resolve(), a.archive)
    text = json.dumps(result,indent=2)+'\n'
    if a.output:
        a.output.parent.mkdir(parents=True,exist_ok=True)
        a.output.write_text(text, encoding='utf-8', newline='\n')
    print(text,end='')
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
