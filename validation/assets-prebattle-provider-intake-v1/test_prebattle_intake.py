"""Synthetic bytes only: no donor, engine, audio or existing gameplay data."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('assets_prebattle_intake',HERE/'prebattle_intake.py')
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

def encoded(value):
    return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()

def reseal(bundle,contract):
    run = json.loads(bundle['run.json'])
    run.update(full_log=tool.pin(bundle['closed.log']),resolution=tool.pin(bundle['resolution.json']),trace=tool.pin(bundle['resolution.trace']))
    bundle['run.json'] = encoded(run)
    contract['files'] = {name:tool.pin(raw) for name,raw in bundle.items()}

def synthetic(packed=False):
    identity = {'id':'synthetic_run_one','source_commit':tool.BASE['commit'],
                'source_tree':tool.BASE['tree'],'runtime_binding':'1'*64,'engine_sha256':'2'*64}
    descriptor = b'faction milan\n; synthetic only, no actual engine syntax proof\n'
    excerpt = b'Invalid faction selector milan in export_descr_sounds_prebattle.txt\n'
    prefix = b'SYNTHETIC RUN HEADER\n'
    locator = 'C:/synthetic/voices.pack' if packed else 'C:/synthetic/data/export_descr_sounds_prebattle.txt'
    trace = ('SYNTHETIC READ '+locator+(' member='+tool.LOGICAL if packed else '')+'\n').encode()
    resolution = {'schema':'dlva.prebattle.resolution/1','run':copy.deepcopy(identity),
                  'logical_path':tool.LOGICAL,'effective_read':True,'evidence_mode':'ROOT_REVIEWED_READ_TRACE',
                  'trace_span':{'start':0,'end':len(trace)},
                  'provider':{'kind':'packed_member' if packed else 'loose','locator':locator,
                              'member':tool.LOGICAL if packed else None,'body_pin':tool.pin(descriptor)}}
    bundle = {'descriptor.txt':descriptor,'closed.log':prefix+excerpt+b'SYNTHETIC CLOSED\n','excerpt.log':excerpt,
              'resolution.json':encoded(resolution),'resolution.trace':trace,
              'run.json':encoded({'schema':'dlva.prebattle.closed-run/1','run':copy.deepcopy(identity),
                                 'closed':True,'full_log':{},'resolution':{},'trace':{}})}
    start = descriptor.index(b'milan');fault = excerpt.index(b'milan')
    contract = {'schema':'dlva.prebattle.intake-contract/1','review_base':copy.deepcopy(tool.BASE),
                'native_binding':tool.NATIVE_BINDING,'evidence_kind':'SYNTHETIC_CONTROL','run':identity,
                'logical_path':tool.LOGICAL,'files':{},
                'selector':{'role':'faction_selector','review_basis':'ROOT_REVIEWED_ACTUAL_GRAMMAR','span':{'start':start,'end':start+5}},
                'excerpt':{'full_log_offset':len(prefix),'first_line':2,'fault_token_span':{'start':fault,'end':fault+5}},
                'trace_span':{'start':0,'end':len(trace)}}
    reseal(bundle,contract)
    return bundle,contract

def call(bundle,contract):
    raw = encoded(contract)
    return tool.intake(bundle,raw,hashlib.sha256(raw).hexdigest())

class ProofIntake(unittest.TestCase):
    def setUp(self):
        self.b,self.c = synthetic()

    def refuses(self,pattern):
        with self.assertRaisesRegex(tool.Refused,pattern):
            call(self.b,self.c)

    def change_resolution(self,change):
        value = json.loads(self.b['resolution.json']);change(value)
        self.b['resolution.json'] = encoded(value);reseal(self.b,self.c)

    def test_synthetic_loose_positive_never_claims_attribution(self):
        r = call(self.b,self.c)
        self.assertEqual(r['status'],'SYNTHETIC_CONTROL_PASS_NOT_ATTRIBUTION')
        self.assertEqual(r['run_source_scope'],'SYNTHETIC_ONLY')
        for key in ('native_qualified','runtime_consumption_independently_verified','producer_trust_established_by_fixture','replacement_selected','engine_grammar_validated_by_fixture'):
            self.assertFalse(r[key])

    def test_synthetic_packed_positive_remains_synthetic(self):
        b,c = synthetic(True);r = call(b,c)
        self.assertEqual(r['provider_kind'],'packed_member')
        self.assertEqual(r['status'],'SYNTHETIC_CONTROL_PASS_NOT_ATTRIBUTION')

    def test_retag_synthetic_as_real_refused(self):
        self.c['evidence_kind'] = 'CLOSED_RUN';self.refuses('unreviewed descriptor')

    def test_stale_base_refused(self):
        self.c['review_base']['commit'] = 'a'*40;self.refuses('stale/mixed')

    def test_mixed_native_epoch_refused(self):
        self.c['native_binding'] = 'b'*64;self.refuses('stale/mixed')

    def test_contract_hash_is_external_input(self):
        raw = encoded(self.c)
        with self.assertRaisesRegex(tool.Refused,'hash/size'):
            tool.intake(self.b,raw,'0'*64)

    def test_missing_body_refused(self):
        del self.b['descriptor.txt'];self.refuses('membership')

    def test_extra_body_refused(self):
        self.b['unrelated_audio.bin'] = b'not audio';self.refuses('membership')

    def test_descriptor_byte_drift_refused(self):
        self.b['descriptor.txt'] += b' ';self.refuses('body pin')

    def test_wrong_selector_role_refused_even_resealed(self):
        self.c['selector']['role'] = 'sound_bank';self.refuses('selector role')

    def test_unreviewed_grammar_role_refused(self):
        self.c['selector']['review_basis'] = 'FILENAME_GUESS';self.refuses('selector role')

    def test_comment_token_refused_even_resealed(self):
        self.b['descriptor.txt'] = b'; faction milan\n'
        start = self.b['descriptor.txt'].index(b'milan')
        self.c['selector']['span'] = {'start':start,'end':start+5}
        self.change_resolution(lambda v:v['provider'].update(body_pin=tool.pin(self.b['descriptor.txt'])))
        self.refuses('comment selector')

    def test_partial_token_refused_even_resealed(self):
        self.b['descriptor.txt'] = b'faction milanese\n';self.c['selector']['span']={'start':8,'end':13}
        self.change_resolution(lambda v:v['provider'].update(body_pin=tool.pin(self.b['descriptor.txt'])))
        self.refuses('partial selector')

    def test_open_log_refused_even_resealed(self):
        run = json.loads(self.b['run.json']);run['closed'] = False
        self.b['run.json'] = encoded(run);reseal(self.b,self.c);self.refuses('not closed')

    def test_mixed_run_id_refused_even_resealed(self):
        self.change_resolution(lambda v:v['run'].update(id='different_run'))
        self.refuses('mixed resolution')

    def test_mixed_source_build_refused_even_resealed(self):
        self.change_resolution(lambda v:v['run'].update(source_commit='c'*40))
        self.refuses('mixed resolution')

    def test_mixed_engine_refused_even_resealed(self):
        self.change_resolution(lambda v:v['run'].update(engine_sha256='d'*64))
        self.refuses('mixed resolution')

    def test_run_receipt_identity_mismatch_refused(self):
        run = json.loads(self.b['run.json']);run['run']['runtime_binding'] = '3'*64
        self.b['run.json'] = encoded(run);reseal(self.b,self.c);self.refuses('mixed run')

    def test_declaration_only_is_not_read_proof(self):
        self.change_resolution(lambda v:v.update(evidence_mode='EXPECTED_PROVIDER'))
        self.refuses('not read evidence')

    def test_effective_read_false_refused(self):
        self.change_resolution(lambda v:v.update(effective_read=False))
        self.refuses('unselected/unobserved')

    def test_selected_body_resolution_mismatch_refused(self):
        self.change_resolution(lambda v:v['provider'].update(body_pin={'bytes':1,'sha256':'0'*64}))
        self.refuses('body pin differs')

    def test_wrong_logical_consumer_refused(self):
        self.change_resolution(lambda v:v.update(logical_path='data/other.txt'))
        self.refuses('unselected/unobserved')

    def test_shifted_excerpt_refused(self):
        self.c['excerpt']['full_log_offset'] += 1;self.refuses('not exact full-log range')

    def test_wrong_excerpt_line_number_refused(self):
        self.c['excerpt']['first_line'] = 1;self.refuses('line number')

    def test_excerpt_cannot_be_unbound_to_full_log(self):
        self.b['excerpt.log'] = self.b['excerpt.log'].replace(b'Invalid',b'INVALID')
        reseal(self.b,self.c);self.refuses('not exact full-log range')

    def test_packed_member_mismatch_refused(self):
        self.b,self.c = synthetic(True)
        self.change_resolution(lambda v:v['provider'].update(member='data/other.txt'))
        self.refuses('packed member identity')

    def test_trace_must_contain_exact_resolved_locator(self):
        self.change_resolution(lambda v:v['provider'].update(locator='C:/different/source.txt'))
        self.refuses('locator not present')

    def test_unknown_contract_fields_refused(self):
        self.c['replacement'] = 'guessed';self.refuses('contract: field set')

    def test_bool_offset_is_not_integer_offset(self):
        self.c['excerpt']['full_log_offset'] = True;self.refuses('excerpt offset')

    def test_duplicate_json_and_nonfinite_refused(self):
        for raw in (b'{"a":1,"a":2}',b'{"a":NaN}'):
            with self.subTest(raw=raw),self.assertRaises(tool.Refused):tool.decode(raw)

    def test_cli_read_only_and_refusals(self):
        with tempfile.TemporaryDirectory(prefix='dlva-synthetic-prebattle-') as directory:
            root = Path(directory);evidence=root/'evidence';evidence.mkdir()
            for n,b in self.b.items():(evidence/n).write_bytes(b)
            contract=root/'contract.json';raw=encoded(self.c);contract.write_bytes(raw)
            before={p.relative_to(root).as_posix():(tool.pin(p.read_bytes()),p.stat().st_mtime_ns) for p in root.rglob('*') if p.is_file()}
            argv=[sys.executable,'-I','-S','-B',str(HERE/'prebattle_intake.py'),'--evidence',str(evidence),'--contract',str(contract),'--contract-sha256',hashlib.sha256(raw).hexdigest()]
            run=subprocess.run(argv,capture_output=True,text=True,timeout=10)
            self.assertEqual(run.returncode,0,run.stderr)
            self.assertEqual(json.loads(run.stdout)['status'],'SYNTHETIC_CONTROL_PASS_NOT_ATTRIBUTION')
            after={p.relative_to(root).as_posix():(tool.pin(p.read_bytes()),p.stat().st_mtime_ns) for p in root.rglob('*') if p.is_file()}
            self.assertEqual(before,after)
            run=subprocess.run(argv[:-1]+['0'*64],capture_output=True,text=True,timeout=10)
            self.assertEqual(run.returncode,2)
            self.assertEqual(json.loads(run.stdout)['status'],'REFUSED')
            alias=root/'alias';alias.symlink_to(evidence,target_is_directory=True)
            run=subprocess.run([a if a!=str(evidence) else str(alias) for a in argv],capture_output=True,text=True,timeout=10)
            self.assertEqual(run.returncode,2)

if __name__ == '__main__':
    unittest.main()
