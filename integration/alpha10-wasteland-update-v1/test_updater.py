"""Original harmless fixture tests. No filesystem target or Windows API calls."""
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

S = importlib.util.spec_from_file_location('held_updater', Path(__file__).with_name('updater.py'))
u = importlib.util.module_from_spec(S); S.loader.exec_module(u)
PREFIXES = [b'\xff\xfe' + '{North}one\n'.encode('utf-16-le'), b'\xff\xfe' + '{South}two\n'.encode('utf-16-le')]


class File:
    fixture_only = True
    def __init__(self, i):
        self.body = PREFIXES[i]; self.calls = []; self.short = None; self.interrupt = False
        self.hook = None; self.fail_flush = False
        self.meta = dict(attributes=32, birthtime_ns=12345678901234567890, bytes=len(self.body),
                         dev=2**70+1, ino=i+1, links=1, mtime_ns=42,
                         path='C:\\Fixture\\Mod\\' + u.TARGETS[i]['path'].replace('/', '\\'),
                         acl=hashlib.sha256(b'synthetic owner group DACL').hexdigest(),
                         streams={':fixture:$DATA': u.pin(b'synthetic ADS')})
    def read(self):
        return self.body
    def observe(self):
        return copy.deepcopy(self.meta)
    def append_once(self, atom):
        self.calls.append('append')
        n = len(atom) if self.short is None else self.short
        self.body += atom[:n]; self.meta['bytes'] = len(self.body); self.meta['mtime_ns'] += 1
        if self.hook:
            self.hook(self)
        if self.interrupt:
            raise KeyboardInterrupt('simulated process interruption after append')
        return n
    def truncate_once(self, size):
        self.calls.append('truncate'); self.body = self.body[:size]
        self.meta['bytes'] = len(self.body); self.meta['mtime_ns'] += 1
    def flush(self):
        self.calls.append('flush')
        if self.fail_flush:
            raise OSError('synthetic flush failure')


def fixture():
    hs = [File(0), File(1)]; rows = copy.deepcopy(list(u.TARGETS))
    for h, r in zip(hs, rows):
        r.update(before=u.pin(h.body), after=u.pin(h.body+u.ATOM))
    return hs, rows, u.FixtureJournal()


def inverse_auth(j, touched):
    return {'action': 'SEPARATE_EXACT_INVERSE', 'journal_sha256': hashlib.sha256(u.canon(j.events)).hexdigest(), 'touched': touched}


class Transaction(unittest.TestCase):
    def test_dry_run_no_journal_or_write(self):
        h,r,j=fixture(); before=copy.deepcopy([x.meta for x in h]); q=u.dry_run(h,r)
        self.assertEqual(q['writes'],0); self.assertEqual(j.events,[])
        self.assertEqual([x.calls for x in h],[[],[]]);self.assertEqual([x.meta for x in h],before)
    def test_exact_pair_append_inverse_preserves_identity_acl_ads(self):
        h,r,j=fixture(); before=[x.observe() for x in h]
        self.assertEqual(u.apply(h,j,r)['status'],'PAIR_AFTER_PENDING_INDEPENDENT_READBACK')
        self.assertEqual(u.pair_state(r,[x.read() for x in h]),['AFTER','AFTER'])
        self.assertEqual([e['event'] for e in j.events],['PREPARED','STARTED','COMPLETED','STARTED','COMPLETED','PAIR_AFTER_PENDING_INDEPENDENT_READBACK'])
        for i,x in enumerate(h):self.assertEqual(x.body,PREFIXES[i]+u.ATOM);u.preserved(before[i],x.observe())
        u.rollback(h,j,inverse_auth(j,[0,1]),r)
        self.assertEqual([x.body for x in h],PREFIXES)
        for a,b in zip(before,[x.observe() for x in h]):u.preserved(a,b);self.assertNotEqual(a['mtime_ns'],b['mtime_ns'])
    def test_both_preimages_checked_before_any_write(self):
        h,r,j=fixture();h[1].body+=b'bad'
        with self.assertRaises(u.Refusal):u.apply(h,j,r)
        self.assertEqual(h[0].calls,[]);self.assertEqual(j.events,[])
    def test_mixed_pair_forward_refused(self):
        h,r,j=fixture();h[0].append_once(u.ATOM);h[0].calls=[]
        with self.assertRaisesRegex(u.Refusal,'BEFORE'):u.apply(h,j,r)
        self.assertEqual([x.calls for x in h],[[],[]]);self.assertEqual(j.events,[])
    def test_already_after_pair_refused(self):
        h,r,j=fixture()
        for x in h:x.append_once(u.ATOM);x.calls=[]
        with self.assertRaises(u.Refusal):u.apply(h,j,r)
        self.assertEqual([x.calls for x in h],[[],[]])
    def test_each_short_write_stops_and_never_retries(self):
        for index in (0,1):
            with self.subTest(index=index):
                h,r,j=fixture();h[index].short=17
                with self.assertRaises(u.Partial):u.apply(h,j,r)
                self.assertEqual(h[index].calls.count('append'),1)
                self.assertEqual(u.pair_state(r,[x.body for x in h])[index],'DRIFT')
                if index==0:self.assertEqual(h[1].calls,[])
                before=[x.body for x in h]
                with self.assertRaisesRegex(u.Refusal,'DRIFT'):u.rollback(h,j,inverse_auth(j,[i for i in range(index+1)]),r)
                self.assertEqual([x.body for x in h],before)
    def test_zero_write_is_not_retried(self):
        h,r,j=fixture();h[0].short=0
        with self.assertRaises(u.Partial):u.apply(h,j,r)
        self.assertEqual(h[0].calls,['append']);self.assertEqual(h[1].calls,[])
    def test_interrupt_after_first_complete_append_is_mixed(self):
        h,r,j=fixture();h[0].interrupt=True
        with self.assertRaises(KeyboardInterrupt):u.apply(h,j,r)
        self.assertEqual(u.pair_state(r,[x.body for x in h]),['AFTER','BEFORE'])
        self.assertEqual(j.events[-1]['event'],'STARTED')
        with self.assertRaises(u.Refusal):u.apply(h,u.FixtureJournal(),r)
        h[0].interrupt=False;u.rollback(h,j,inverse_auth(j,[0]),r)
        self.assertEqual([x.body for x in h],PREFIXES)
    def test_interrupt_after_second_append_requires_separate_resolution(self):
        h,r,j=fixture();h[1].interrupt=True
        with self.assertRaises(KeyboardInterrupt):u.apply(h,j,r)
        self.assertEqual(u.pair_state(r,[x.body for x in h]),['AFTER','AFTER'])
        self.assertNotEqual(j.events[-1]['event'],'PAIR_AFTER_PENDING_INDEPENDENT_READBACK')
    def test_failed_prepare_never_appends(self):
        h,r,j=fixture()
        with patch.object(j,'prepare',side_effect=OSError('disk full')):
            with self.assertRaises(OSError):u.apply(h,j,r)
        self.assertEqual([x.calls for x in h],[[],[]])
    def test_failed_started_journal_never_appends(self):
        h,r,j=fixture(); real=j.event
        def event(k,v):
            if k=='STARTED':raise OSError('durability failure')
            real(k,v)
        with patch.object(j,'event',side_effect=event):
            with self.assertRaises(u.Partial):u.apply(h,j,r)
        self.assertEqual([x.calls for x in h],[[],[]])
    def test_failed_second_journal_keeps_first_change(self):
        h,r,j=fixture(); real=j.event
        def event(k,v):
            if k=='STARTED' and v['index']==1:raise OSError('durability failure')
            real(k,v)
        with patch.object(j,'event',side_effect=event):
            with self.assertRaises(u.Partial):u.apply(h,j,r)
        self.assertEqual(u.pair_state(r,[x.body for x in h]),['AFTER','BEFORE']);self.assertEqual(h[1].calls,[])
    def test_flush_failure_keeps_changed_body_no_retry(self):
        h,r,j=fixture();h[0].fail_flush=True
        with self.assertRaises(u.Partial):u.apply(h,j,r)
        self.assertEqual(h[0].calls,['append','flush']);self.assertEqual(h[1].calls,[])
    def test_journal_failure_after_append_does_not_erase_it(self):
        h,r,j=fixture();real=j.event
        def event(k,v):
            if k=='COMPLETED':raise OSError('full')
            real(k,v)
        with patch.object(j,'event',side_effect=event):
            with self.assertRaises(u.Partial):u.apply(h,j,r)
        self.assertEqual(u.pair_state(r,[x.body for x in h]),['AFTER','BEFORE'])
    def test_prepare_side_effect_rechecks_both_before_write(self):
        h,r,j=fixture();real=j.prepare
        def prepare(q,b):real(q,b);h[1].body+=b'drift'
        with patch.object(j,'prepare',side_effect=prepare):
            with self.assertRaises(u.Partial):u.apply(h,j,r)
        self.assertEqual([x.calls for x in h],[[],[]])
    def test_identity_ads_acl_and_attributes_drift_stop_second_write(self):
        for field,value in [('ino',900),('dev',999),('acl','a'*64),('streams',{}),('attributes',128),('birthtime_ns',1)]:
            with self.subTest(field=field):
                h,r,j=fixture();h[0].hook=lambda x:x.meta.update({field:value})
                with self.assertRaises(u.Partial):u.apply(h,j,r)
                self.assertEqual(h[1].calls,[])
    def test_no_paired_inverse_for_wrong_touched_set(self):
        h,r,j=fixture();h[0].interrupt=True
        with self.assertRaises(KeyboardInterrupt):u.apply(h,j,r)
        with self.assertRaisesRegex(u.Refusal,'TOUCHED'):u.rollback(h,j,inverse_auth(j,[0,1]),r)
    def test_inverse_requires_explicit_new_authorization(self):
        h,r,j=fixture();u.apply(h,j,r)
        for bad in [{},{'action':'retry','journal_sha256':'0'*64,'touched':[0,1]}]:
            with self.assertRaises(u.Refusal):u.rollback(h,j,bad,r)
    def test_inverse_journal_hash_detects_tampering(self):
        h,r,j=fixture();u.apply(h,j,r);a=inverse_auth(j,[0,1]);j.events[0]['value']['writes']=4
        with self.assertRaises(u.Refusal):u.rollback(h,j,a,r)
    def test_inverse_preimage_drift_refused_before_either_truncate(self):
        h,r,j=fixture();u.apply(h,j,r);j.preimages[1]+=b'drift'
        with self.assertRaisesRegex(u.Refusal,'PREIMAGE'):u.rollback(h,j,inverse_auth(j,[0,1]),r)
        self.assertEqual([x.calls.count('truncate') for x in h],[0,0])
    def test_inverse_checks_unchanged_partner_metadata(self):
        h,r,j=fixture();h[0].interrupt=True
        with self.assertRaises(KeyboardInterrupt):u.apply(h,j,r)
        h[1].meta['streams']={}
        with self.assertRaises(u.Refusal):u.rollback(h,j,inverse_auth(j,[0]),r)
    def test_unknown_nonfixture_handles_refused(self):
        h,r,j=fixture();h[1].fixture_only=False
        with self.assertRaisesRegex(u.Refusal,'HELD'):u.apply(h,j,r)
        self.assertEqual(j.events,[])
    def test_new_job_not_implicit_retry(self):
        h,r,j=fixture();u.apply(h,j,r)
        with self.assertRaises(u.Refusal):u.apply(h,u.FixtureJournal(),r)
    def test_duplicate_file_identity_refused(self):
        h,r,j=fixture();h[1].meta['ino']=h[0].meta['ino']
        with self.assertRaisesRegex(u.Refusal,'CROSSED'):u.apply(h,j,r)
    def test_target_path_association_and_root_refused(self):
        for value in ['C:\\Fixture\\Mod\\data\\other.txt','C:\\Other\\'+u.TARGETS[1]['path'].replace('/','\\')]:
            h,r,j=fixture();h[1].meta['path']=value
            with self.assertRaises(u.Refusal):u.apply(h,j,r)
    def test_changed_atom_extra_target_and_wrong_after_refused(self):
        h,r,j=fixture()
        with self.assertRaises(u.Refusal):u.apply(h,j,r,u.ATOM+b'\0\0')
        with self.assertRaises(u.Refusal):u.apply(h,j,r+[r[0]])
        r[1]['after']['sha256']='0'*64
        with self.assertRaisesRegex(u.Refusal,'DERIVATION'):u.apply(h,j,r)


class Boundaries(unittest.TestCase):
    def test_real_modes_refuse_before_input_io(self):
        for mode in ('dry-run','apply','rollback'):
            with (patch('builtins.open',side_effect=AssertionError('must not open')),
                  patch('sys.stdout',new_callable=io.StringIO) as output):
                self.assertEqual(u.main([mode]),2)
                self.assertEqual(json.loads(output.getvalue())['status'],'REFUSED_BEFORE_INPUT_IO')
    def test_windows_constructor_and_primitive_held_before_decoding(self):
        class Bad:
            def __str__(self):raise AssertionError('decoded')
        with self.assertRaises(u.Refusal):u.WindowsDefaultStream(Bad(),Bad(),Bad(),Bad())
        with self.assertRaises(u.Refusal):u.WindowsJournal(Bad(),Bad())
    def test_describe_names_qualification_honestly(self):
        with patch('sys.stdout',new_callable=io.StringIO) as output:self.assertEqual(u.main(['describe']),0)
        q=json.loads(output.getvalue());self.assertFalse(q['physical_enabled']);self.assertFalse(q['windows_qualified']);self.assertEqual(q['native_result'],'NOT_RUN')
    def test_exact_actual_target_pins_and_atom(self):
        self.assertEqual(u.BASE,'2d20676e20f20d507ce82625e42cc7b79613b60a');self.assertEqual(len(u.ATOM),42)
        self.assertEqual(u.pin(u.ATOM)['sha256'],'00229ce3144ff97cc14548185aaaf6d87ba528ec94e0987c8914583c4c61f9b0')
        u.checked_plan(u.TARGETS,u.ATOM)
    def test_json_duplicate_nonfinite_bound_refused(self):
        for b in [b'{"a":1,"a":2}',b'{"a":NaN}',b' '*1048577]:
            with self.assertRaises(ValueError):u.parse(b)
    def test_big_integer_metadata_roundtrips_exactly(self):
        s=File(0).observe();self.assertEqual(u.parse(u.canon(s))['dev'],2**70+1);self.assertEqual(u.observation(s),s)
    def test_negative_bool_float_metadata_refused(self):
        for field in u.RAW:
            for value in (-1,True,1.0):
                s=File(0).observe();s[field]=value
                with self.subTest(field=field,value=value),self.assertRaises(u.Refusal):u.observation(s)
    def test_attributes_link_reparse_directory_and_out_of_range_refused(self):
        for value in (1,16,32|0x400,32|0x800,2**32,128):
            s=File(0).observe();s['attributes']=value
            with self.assertRaises(u.Refusal):u.observation(s)
        for n in (0,2):
            s=File(0).observe();s['links']=n
            with self.assertRaises(u.Refusal):u.observation(s)
    def test_missing_streams_or_malformed_stream_pin_refused(self):
        s=File(0).observe();s.pop('streams')
        with self.assertRaises(u.Refusal):u.observation(s)
        for streams in ({'::$DATA':u.pin(b'')},{':x:$DATA':{'bytes':True,'sha256':'0'*64}}, {':x:$DATA':u.pin(b''),':X:$DATA':u.pin(b'')}):
            s=File(0).observe();s['streams']=streams
            with self.assertRaises(u.Refusal):u.observation(s)
    def test_empty_named_stream_map_explicit_positive(self):
        s=File(0).observe();s['streams']={};self.assertEqual(u.observation(s)['streams'],{})
    def test_reserved_names_normalized_base_and_short_names_refused(self):
        for part in ('CONIN$','CONOUT$.txt','NUL .txt','nul...txt','LPT1.txt','COM¹.txt','long~1.txt','a.','a ','..'):
            with self.subTest(part=part),self.assertRaises(u.Refusal):u.win_path('C:\\Fixture\\'+part)
    def test_device_unc_other_volume_traversal_and_ads_paths_refused(self):
        for path in ('\\\\server\\share\\file','\\\\?\\C:\\file','D:\\file','C:\\foo\\..\\bar','C:\\file:ads','C:/file','C:\\foo\\\\bar'):
            with self.subTest(path=path),self.assertRaises(u.Refusal):u.win_path(path)
    def test_case_insensitive_disjoint_job(self):
        roles={x:['C:\\'+x+'\\Protected'] for x in ('steam','installed_beta','saves','cache','current_game')}
        self.assertEqual(u.job_scope('C:\\Jobs\\Fresh','C:\\Mods\\Test',roles,['C:\\Inputs']), 'c:\\jobs\\fresh')
        for p in ('c:\\STEAM\\protected\\job','C:\\Mods','c:\\inputs\\job','C:\\Saves\\Protected'):
            with self.assertRaises(u.Refusal):u.job_scope(p,'C:\\Mods\\Test',roles,['C:\\Inputs'])
    def test_no_missing_protection_role_or_input_closure(self):
        with self.assertRaises(u.Refusal):u.job_scope('C:\\Job','C:\\Mod',{},['C:\\Input'])
        roles={x:['C:\\'+x] for x in ('steam','installed_beta','saves','cache','current_game')}
        with self.assertRaises(u.Refusal):u.job_scope('C:\\Job','C:\\Mod',roles,[])


if __name__=='__main__':unittest.main()
