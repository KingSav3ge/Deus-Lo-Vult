"""Run current source cohorts with honest separate scopes and explicit skips."""
import argparse,json,os,subprocess,sys,tempfile
from pathlib import Path
import current_authoring
import turns_campaigning_localization
import verify_selected_gameplay_features

TURNS_CAMPAIGNING_BEFORE = {
    'bytes': 790510,
    'sha256': '69bf51d1db73b2aaaed7bf22ca8590a7f9f8ecf89fb893008ebeacc6c2744a79',
}
TURNS_CAMPAIGNING_AFTER = {
    'bytes': 790286,
    'sha256': '0231b87668ed387ef00d3b6ea0d2070b0d3bbf322f3bbea722ed9a95fa4e4f8c',
}


def selected_gameplay_proof_provider(fixture, view, destination):
    """Give the frozen Plan30 proof its exact two preimages in scratch."""
    retained = fixture / 'retained-provider'
    plan = fixture / 'plan30-readset'
    current = {}
    for relative in turns_campaigning_localization.MIRRORS:
        actual = current_authoring.path(view, relative.as_posix()).read_bytes()
        current_authoring.require(
            current_authoring.pin(actual) == TURNS_CAMPAIGNING_AFTER,
            f'Unexpected current TurnsCampaigning mirror: {relative}',
        )
        original = turns_campaigning_localization.transform(
            actual, reverse=True, include_descriptions=True,
        )
        current_authoring.require(
            current_authoring.pin(original) == TURNS_CAMPAIGNING_BEFORE
            and turns_campaigning_localization.transform(original, include_descriptions=True) == actual,
            f'TurnsCampaigning predecessor inverse differs: {relative}',
        )
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(original)
        current[relative.as_posix()] = actual

    for relative in current:
        current_authoring.require(
            not (retained / relative).exists(), f'Historical provider collision: {relative}',
        )
    ancillary = 'data/text/export_ancillaries.txt'
    target = destination / ancillary
    target.write_bytes(current_authoring.path(retained, ancillary).read_bytes())

    # The unchanged verifier still checks all frozen plan pins before the
    # successor mirrors are supplied to its independent literal-closure check.
    _, historical = verify_selected_gameplay_features.verify(plan, [destination, view])
    verify_selected_gameplay_features.audit_payload({**historical, **current})
    return destination

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);a=p.parse_args();root=a.root.resolve()
    current_authoring.verify(root)
    with tempfile.TemporaryDirectory(prefix='dlva-current-tests-') as temp:
        view=current_authoring.materialize_view(root,Path(temp)/'view')
        env=os.environ.copy();fixture=root/'tests/fixtures/current-source36'
        provider=selected_gameplay_proof_provider(fixture,view,Path(temp)/'plan30-provider')
        env.update({'DLVA_CURRENT_ROOT':str(root),'DLVA_GAMEPLAY_SOURCE':str(view),
            'PYTHONPATH':os.pathsep.join([str(root/'tools'),str(root)]),
            'DLVA_GAMEPLAY_PLAN':str(fixture/'plan30-readset'),'DLVA_GAMEPLAY_PROVIDER':str(provider),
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
