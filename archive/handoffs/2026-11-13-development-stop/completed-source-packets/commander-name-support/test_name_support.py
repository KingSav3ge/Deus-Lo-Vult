from pathlib import Path
import copy
import importlib.util
import json
import re
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('names',ROOT/'build_name_support.py')
m=importlib.util.module_from_spec(s);s.loader.exec_module(m)

def categories(raw):
    a,z=m.english_bounds(raw);text=raw[a:z].decode('latin1');out={};heading=None
    for line in text.splitlines():
        value=line.strip()
        if value in ('characters','surnames','women'):heading=value;out[heading]=[]
        elif heading and value and not value.startswith(';'):out[heading].append(value)
    return out

def localized(raw):return re.findall(r'^\{([^}\r\n]+)\}([^\r\n]*)',raw[2:].decode('utf-16le'),re.M)

class NameSupportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.names,cls.loc,cls.plan=m.load();cls.component,cls.before,cls.after=m.make_component(cls.names,cls.loc,cls.plan)
    def test_exact_three_paths_no_actor_target(self):
        self.assertEqual({t['path'] for t in self.component['targets']},set(m.PATHS))
        self.assertTrue(all('descr_strat' not in p for p in self.after))
    def test_english_categories_and_original_weighted_entries(self):
        old=categories(self.names);new=categories(self.after[m.PATHS[0]])
        self.assertEqual(new['characters'].count('Ranulf'),1)
        self.assertEqual([x for x in new['characters'] if x!='Ranulf'],old['characters'])
        self.assertEqual([x for x in new['surnames'] if x not in ['de Glanvill','fitz Ralph']],old['surnames'])
        self.assertEqual(new['women'],old['women'])
    def test_other_faction_bytes_and_keys_unchanged(self):
        a,z=m.english_bounds(self.names);aa,zz=m.english_bounds(self.after[m.PATHS[0]])
        self.assertEqual(self.names[:a],self.after[m.PATHS[0]][:aa]);self.assertEqual(self.names[z:],self.after[m.PATHS[0]][zz:])
        self.assertEqual(re.findall(rb'^faction:[^\n]*',self.names,re.M),re.findall(rb'^faction:[^\n]*',self.after[m.PATHS[0]],re.M))
    def test_localization_original_bytes_bom_duplicates_and_order(self):
        for path in m.PATHS[1:]:
            after=self.after[path];self.assertTrue(after.startswith(self.loc));self.assertTrue(after.startswith(b'\xff\xfe'))
            old=localized(self.loc);rows=localized(after);self.assertEqual(rows[:len(old)],old)
            self.assertEqual(rows[len(old):],list(m.TOKENS.items()))
    def test_both_localization_postimages_exact(self):
        self.assertEqual(self.after[m.PATHS[1]],self.after[m.PATHS[2]])
    def test_forward_inverse_and_complete_noop(self):
        after,status=m.compose(self.before,self.component);self.assertEqual(after,self.after)
        no_op,status=m.compose(after,self.component);self.assertEqual(status,'ALREADY_COMPLETE');self.assertEqual(no_op,after)
        before,status=m.compose(after,self.component,reverse=True);self.assertEqual(before,self.before)
        self.assertEqual(m.compose(before,self.component,reverse=True)[1],'ALREADY_COMPLETE')
    def test_partial_application_rejected(self):
        for path in m.PATHS:
            partial=dict(self.before);partial[path]=self.after[path]
            with self.assertRaises(ValueError):m.compose(partial,self.component)
            with self.assertRaises(ValueError):m.compose(partial,self.component,reverse=True)
    def test_changed_provider_rejected(self):
        changed=dict(self.before);changed[m.PATHS[0]]+=b'\n'
        with self.assertRaises(ValueError):m.compose(changed,self.component)
    def test_missing_extra_or_duplicate_target_rejected(self):
        missing=dict(self.before);missing.pop(m.PATHS[0])
        with self.assertRaises(ValueError):m.compose(missing,self.component)
        extra=dict(self.before);extra['data/other.txt']=b'x'
        with self.assertRaises(ValueError):m.compose(extra,self.component)
        duplicate=copy.deepcopy(self.component);duplicate['targets'].append(copy.deepcopy(duplicate['targets'][0]))
        with self.assertRaises(ValueError):m.compose(self.before,duplicate)
    def test_existing_key_or_name_not_appended_twice(self):
        with self.assertRaises(ValueError):m.name_spans(self.after[m.PATHS[0]])
        with self.assertRaises(ValueError):m.localization_span(self.after[m.PATHS[1]])
    def test_bad_encoding_category_or_span_rejected(self):
        with self.assertRaises(ValueError):m.localization_span(b'plain ascii')
        with self.assertRaises(ValueError):m.name_spans(self.names.replace(b'\tsurnames',b'\tunknown',1))
        with self.assertRaises(ValueError):m.forward(b'abc',[dict(offset=-1,old_hex='',new_hex='78')])
    def test_wrong_declared_source_pin_rejected(self):
        plan=copy.deepcopy(self.plan);plan['expected_manifest'][m.PATHS[1]]['sha256']='0'*64
        with self.assertRaises(ValueError):m.make_component(self.names,self.loc,plan)
    def test_span_tampering_cannot_be_admitted(self):
        component=copy.deepcopy(self.component);component['targets'][0]['spans'][0]['offset']+=1
        with self.assertRaises(ValueError):m.compose(self.before,component)
    def test_age_estimates_cannot_be_read_as_birth_facts(self):
        choices=json.loads((ROOT/'INITIALIZATION-CHOICES.json').read_bytes())
        for row in choices['person_choices'][1:]:
            self.assertIsNone(row['source_birth_date']);self.assertIsNone(row['historical_exact_age'])
            self.assertFalse(row['source_support_for_exact_choice_value']);self.assertFalse(row['native_actor_serialized'])
            self.assertEqual(row['age_kind'],'EXPLICIT_GAME_DESIGN_ESTIMATE_NOT_BIOGRAPHICAL_FACT')
    def test_no_native_observation_or_implicit_title_claim(self):
        r=json.loads((ROOT/'LATER-OBSERVATION-REQUEST.json').read_bytes())
        self.assertEqual(r['status'],'NOT_AUTHORIZED_TO_RUN_NOW_TESTS_DEFERRED')
        self.assertEqual(r['native_commands_console_retries_or_payload_apply_prepared'],[])
    def test_replay_exact_refuses_existing_output(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'new';m.build(out)
            for path in ['COMPONENT.json','RECEIPT.json',*['native/'+p for p in m.PATHS]]:
                self.assertEqual((out/path).read_bytes(),(ROOT/'proposal'/path).read_bytes())
            with self.assertRaises(ValueError):m.build(out)

if __name__=='__main__':unittest.main(verbosity=2)
