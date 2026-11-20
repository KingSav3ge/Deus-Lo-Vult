"""Run current source cohorts with honest separate scopes and explicit skips."""
import argparse,json,os,subprocess,sys,tempfile
from pathlib import Path
import current_authoring

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);a=p.parse_args();root=a.root.resolve()
    current_authoring.verify(root)
    with tempfile.TemporaryDirectory(prefix='dlva-current-tests-') as temp:
        view=current_authoring.materialize_view(root,Path(temp)/'view')
        env=os.environ.copy();fixture=root/'tests/fixtures/current-source36'
        env.update({'DLVA_CURRENT_ROOT':str(root),'DLVA_GAMEPLAY_SOURCE':str(view),
            'PYTHONPATH':os.pathsep.join([str(root/'tools'),str(root)]),
            'DLVA_GAMEPLAY_PLAN':str(fixture/'plan30-readset'),'DLVA_GAMEPLAY_PROVIDER':str(fixture/'retained-provider'),
            'DLVA_PREVIOUS_BASE_BUILDER':str(fixture/'previous_build_base_mod_systems.py'),'PYTHONDONTWRITEBYTECODE':'1'})
        cohorts=['test_required_feature_publication.py','test_selected_gameplay_features.py','test_economy_calendar.py',
            'test_runtime_economy_math.py','test_1180_opening_reference.py','test_current_authoring_source.py']
        _,metadata,_=current_authoring.load(root)
        if current_authoring.owner_dispatch(metadata):cohorts.extend(['test_current_owner_context_entrypoint61.py','test_public_owner_proof.py'])
        if current_authoring.alpha06_dispatch(metadata):cohorts.extend(['test_selectable_factions.py','test_alpha06_iteration.py','test_registry_import_alpha06.py'])
        if current_authoring.review_iteration_dispatch(metadata):cohorts.append('test_alpha07_receiving_preflight.py')
        if metadata.get('review_iteration')==current_authoring.REVIEW08:cohorts.extend(['test_alpha08_receiving_handoff.py','test_preview_duplicate_port_receipt.py'])
        if metadata.get('review_iteration')==current_authoring.REVIEW09:cohorts.extend(['test_alpha09_review.py','test_preview_duplicate_port_receipt.py'])
        if metadata.get('review_iteration')==current_authoring.REVIEW10:cohorts.extend(['test_alpha10_review.py','test_preview_duplicate_port_receipt.py'])
        results=[];projection=current_authoring.reserved_dispatch(metadata)
        for pattern in cohorts:
            argv=[sys.executable,'-B','-m','unittest','discover','-s',str(root/'tests'),'-p',pattern,'-v']
            use_env=env;scope='CURRENT_SELECTED_SOURCE'
            if projection and pattern=='test_public_owner_proof.py':
                control=current_authoring.reserved_owner_canonical_control(root,view,Path(temp)/'public-owner-control')
                use_env=env.copy();use_env['DLVA_CURRENT_ROOT']=str(control)
                use_env['GIT_DIR']=subprocess.check_output(['git','-C',str(root),'rev-parse','--absolute-git-dir'],text=True).strip()
                use_env['GIT_WORK_TREE']=str(control);scope='EXACT_BEFORE_RESERVED_PROJECTION_CONTROL'
            run=subprocess.run(argv,env=use_env,capture_output=True,text=True)
            sys.stdout.write(run.stdout);sys.stderr.write(run.stderr)
            results.append({'cohort':pattern,'exit_code':run.returncode,'scope':scope})
        if current_authoring.owner_dispatch(metadata):
            fixtures=current_authoring.owner60_fixture(root,view,Path(temp)/'owner-test-proof')
            argv=[sys.executable,'-B',str(root/'tests/test_receiver_owner_context_public_v1.py'),
                '--fixtures',str(fixtures),'--owner-evidence',str(root/current_authoring.OWNER60['evidence_directory'])]
            run=subprocess.run(argv,env=env,capture_output=True,text=True)
            sys.stdout.write(run.stdout);sys.stderr.write(run.stderr)
            results.append({'cohort':'test_receiver_owner_context_public_v1.py','exit_code':run.returncode,'scope':'EXACT_BEFORE_RESERVED_PROJECTION_CONTROL'if projection else'CURRENT_SELECTED_SOURCE'})
    # Release the large gameplay view before independent projected-source diagnostics.
    if projection:
        run=subprocess.run([sys.executable,'-B','-m','unittest','discover','-s',str(root/'tests'),'-p','test_reserved_native_current_owner_v2.py','-v'],env=env,capture_output=True,text=True)
        sys.stdout.write(run.stdout);sys.stderr.write(run.stderr);results.append({'cohort':'test_reserved_native_current_owner_v2.py','exit_code':run.returncode,'scope':'CURRENT_SELECTED_SOURCE'})
    if current_authoring.alpha06_dispatch(metadata):
        actual_descriptor=root/current_authoring.PROFILE/'data/descr_sm_factions.txt'
        actual_scene=root/current_authoring.PROFILE/current_authoring.SCENE
        campaign=root/'validation/alpha06-england-opening-v1'
        commands=[('source70_registry_control',[sys.executable,'-B',str(root/'tests/test_registry_import_alpha06.py'),'--source70-control']),
            ('alpha06_england_synthetic',[sys.executable,'-B','-m','unittest','discover','-s',str(campaign),'-p','test_england_fixture.py','-v']),
            ('alpha06_england_unchanged_readset',[sys.executable,'-B',str(campaign/'england_fixture.py'),'--source-root',str(root)]),
            ('alpha06_actual_selectable_inputs',[sys.executable,'-B',str(root/'tools/verify_selectable_factions.py'),'--descriptor',str(actual_descriptor),'--scene',str(actual_scene)])]
        for name,argv in commands:
            run=subprocess.run(argv,env=env,capture_output=True,text=True)
            sys.stdout.write(run.stdout);sys.stderr.write(run.stderr)
            results.append({'cohort':name,'exit_code':run.returncode,'scope':'EXACT_SOURCE70_REGISTRY_CONTROL'if name=='source70_registry_control'else'ALPHA06_SOURCE_ONLY_UNCHANGED_SOURCE70_CORE_READSET'})
    if metadata.get('review_iteration') in (current_authoring.REVIEW08,current_authoring.REVIEW09,current_authoring.REVIEW10):
        preview_env=env.copy();preview_env['DLVA_ALPHA08_SOURCE_ROOT']=str(root)
        for name,folder,pattern in [
            ('alpha08_campaigns_preview','validation/alpha08-jerusalem-prose-preview-v1','test_guard.py'),
            ('alpha08_assets_synthetic','validation/assets-prebattle-provider-intake-v1','test_prebattle_intake.py'),
            ('alpha08_factions_held_preview','validation/alpha08-england-household-v1','test_household_preview.py'),
            ('alpha08_systems_inactive_calendar','preview/systems/fixed-quarter-calendar-v1','test_fixed_quarter_calendar.py')]:
            argv=[sys.executable,'-I','-S','-B','-m','unittest','discover','-s',str(root/folder),'-p',pattern,'-v']
            run=subprocess.run(argv,env=preview_env,capture_output=True,text=True)
            sys.stdout.write(run.stdout);sys.stderr.write(run.stderr)
            results.append({'cohort':name,'exit_code':run.returncode,'scope':'INACTIVE_OFFLINE_PREVIEW_NOT_NATIVE_ADMISSION'})
    if metadata.get('review_iteration') in (current_authoring.REVIEW09,current_authoring.REVIEW10):
        preview_env=env.copy();preview_env.update(DLVA_ALPHA09_SOURCE_ROOT=str(root),DLVA_REVIEW_ROOT=str(root))
        for name,folder,pattern in [
            ('alpha09_integration_two_table_proof','integration/alpha09-alpha10-candidate-v1','test_proof.py'),
            ('alpha09_campaigns_held_chronology','validation/alpha09-novgorod-chronology-v1','test_chronology.py'),
            ('alpha09_factions_held_succession','validation/alpha09-mosul-succession-v1','test_mosul_succession.py')]:
            run=subprocess.run([sys.executable,'-I','-S','-B','-m','unittest','discover','-s',str(root/folder),'-p',pattern,'-v'],env=preview_env,capture_output=True,text=True)
            sys.stdout.write(run.stdout);sys.stderr.write(run.stderr)
            results.append({'cohort':name,'exit_code':run.returncode,'scope':'ALPHA09_OFFLINE_ONLY_NATIVE_NOT_RUN'})
        run=subprocess.run([sys.executable,'-I','-S','-B',str(root/'validation/systems-alpha10-milestone-qa-v1/check_blank_template.py')],env=preview_env,capture_output=True,text=True)
        sys.stdout.write(run.stdout);sys.stderr.write(run.stderr)
        results.append({'cohort':'alpha09_systems_blank_template','exit_code':run.returncode,'scope':'BLANK_DATA_ONLY_NOT_NATIVE_ACCEPTANCE'})
    if metadata.get('review_iteration')==current_authoring.REVIEW10:
        ten_env=env.copy();ten_env.update(DLVA_ALPHA10_CAMPAIGNS_ROOT=str(root),DLVA_SYSTEMS_SOURCE_ROOT=str(root),DLVA_WASTELAND_QA_GIT_REPO=str(root))
        for name,folder,pattern in [
            ('alpha10_integration_synthetic','integration/alpha10-wasteland-update-v1','test_updater.py'),
            ('alpha10_map_source_qa','tests','test_wasteland_localization_qa.py'),
            ('alpha10_campaigns_witness','validation/alpha10-england-regression-v1','test_witness.py'),
            ('alpha10_systems_blank_card','validation/systems-alpha10-run-card-v1','test_check_card.py'),
            ('alpha10_factions_scope','validation/alpha10-factions-wasteland-scope-v1','test_audit_scope.py')]:
            run=subprocess.run([sys.executable,'-I','-S','-B','-m','unittest','discover','-s',str(root/folder),'-p',pattern,'-v'],env=ten_env,capture_output=True,text=True)
            sys.stdout.write(run.stdout);sys.stderr.write(run.stderr)
            results.append({'cohort':name,'exit_code':run.returncode,'scope':'ALPHA10_SOURCE_OR_SYNTHETIC_ONLY_WINDOWS_NATIVE_NOT_RUN'})
    _,_,manifest=current_authoring.load(root)
    if 'authoring/current-source36/opening-sovereign.json' in manifest['files']:
        pattern='test_opening_sovereign_build.py'
        argv=[sys.executable,'-B','-m','unittest','discover','-s',str(root/'tests'),'-p',pattern,'-v']
        run=subprocess.run(argv,env=env,capture_output=True,text=True)
        sys.stdout.write(run.stdout);sys.stderr.write(run.stderr)
        results.append({'cohort':pattern,'exit_code':run.returncode,'scope':'SELECTED_OPENING_SOVEREIGN_BUILD_ONLY'})
    print(json.dumps({'cohorts':results,'native_tests':'NOT_RUN','legacy_tests_not_relabelled_current':True}));return 0 if all(r['exit_code']==0 for r in results) else 1

if __name__=='__main__':raise SystemExit(main())
