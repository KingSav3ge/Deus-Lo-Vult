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
        results=[]
        for pattern in cohorts:
            argv=[sys.executable,'-B','-m','unittest','discover','-s',str(root/'tests'),'-p',pattern,'-v']
            run=subprocess.run(argv,env=env,capture_output=True,text=True)
            sys.stdout.write(run.stdout);sys.stderr.write(run.stderr)
            results.append({'cohort':pattern,'exit_code':run.returncode})
        if current_authoring.owner_dispatch(metadata):
            fixtures=current_authoring.owner60_fixture(root,view,Path(temp)/'owner-test-proof')
            argv=[sys.executable,'-B',str(root/'tests/test_receiver_owner_context_public_v1.py'),
                '--fixtures',str(fixtures),'--owner-evidence',str(root/current_authoring.OWNER60['evidence_directory'])]
            run=subprocess.run(argv,env=env,capture_output=True,text=True)
            sys.stdout.write(run.stdout);sys.stderr.write(run.stderr)
            results.append({'cohort':'test_receiver_owner_context_public_v1.py','exit_code':run.returncode})
        print(json.dumps({'cohorts':results,'native_tests':'NOT_RUN','legacy_tests_not_relabelled_current':True}));return 0 if all(r['exit_code']==0 for r in results) else 1

if __name__=='__main__':raise SystemExit(main())
