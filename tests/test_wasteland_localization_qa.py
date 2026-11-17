from pathlib import Path
import importlib.util
import copy
import os
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('wasteland_qa',ROOT/'tools/check_wasteland_localization_qa.py')
q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
REPO=Path(os.environ['DLVA_WASTELAND_QA_GIT_REPO'])
def enc(text):return b'\xff\xfe'+text.encode('utf-16-le')
EXPECTED={'wasteland':'wasteland','Wasteland':'Wasteland'}

class LookupChecks(unittest.TestCase):
 def test_distinct_key_values(self):self.assertEqual(q.lookups(enc('{wasteland}wasteland\n{Wasteland}Wasteland\n'),EXPECTED),EXPECTED)
 def test_lowercase_is_not_region_alias(self):
  with self.assertRaises(q.Refusal):q.lookups(enc('{wasteland}wasteland\n'),EXPECTED)
 def test_wrong_display_body_refused(self):
  with self.assertRaises(q.Refusal):q.lookups(enc('{wasteland}wasteland\n{Wasteland}wasteland\n'),EXPECTED)
 def test_duplicate_key_refused(self):
  with self.assertRaises(q.Refusal):q.lookups(enc('{wasteland}wasteland\n{Wasteland}Wasteland\n{Wasteland}Wasteland\n'),EXPECTED)
 def test_third_case_variant_refused(self):
  with self.assertRaises(q.Refusal):q.lookups(enc('{wasteland}wasteland\n{Wasteland}Wasteland\n{WASTELAND}Wasteland\n'),EXPECTED)
 def test_unchanged_unrelated_unicode(self):self.assertEqual(q.lookups(enc('¬\n{Other}Árvíz 😀\n{wasteland}wasteland\n{Wasteland}Wasteland\n'),EXPECTED),EXPECTED)
 def test_missing_or_wrong_BOM_refused(self):
  for raw in ('{wasteland}wasteland\n'.encode('utf-16-le'),b'\xfe\xff'+'{wasteland}wasteland\n'.encode('utf-16-be')):
   with self.subTest(raw=raw[:4]),self.assertRaises(q.Refusal):q.lookups(raw,EXPECTED)
 def test_malformed_utf16_refused(self):
  with self.assertRaises(q.Refusal):q.lookups(enc('{wasteland}wasteland\n')+b'\0',EXPECTED)
 def test_CRLF_or_missing_LF_refused(self):
  for text in ('{wasteland}wasteland\r\n{Wasteland}Wasteland\r\n','{wasteland}wasteland\n{Wasteland}Wasteland'):
   with self.subTest(text=text),self.assertRaises(q.Refusal):q.lookups(enc(text),EXPECTED)

class ExactSourceChecks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.result=q.inspect(REPO)
  cls.tables=[]
  for spec in q.SPECS:
   read=lambda path:q.git(REPO,'show',q.BASE+':'+path)
   cls.tables.append((read('authoring/current-source36/'+spec['target']),read(spec['witness']),spec))
 def test_two_actual_distinct_providers(self):
  self.assertNotEqual(q.pin(self.tables[0][0]),q.pin(self.tables[1][0]))
  for after,before,spec in self.tables:self.assertEqual(q.check_table(after,before,spec)['source_case_sensitive_values'],EXPECTED)
 def test_prefixes_exact_and_total84_bytes(self):
  self.assertEqual(sum(len(a)-len(b) for a,b,s in self.tables),84)
  for a,b,s in self.tables:self.assertEqual(a[:-42],b)
 def test_swapped_after_tables_refused(self):
  with self.assertRaises(q.Refusal):q.check_table(self.tables[1][0],self.tables[0][1],q.SPECS[0])
 def test_swapped_before_witness_refused(self):
  with self.assertRaises(q.Refusal):q.check_table(self.tables[0][0],self.tables[1][1],q.SPECS[0])
 def test_missing_suffix_refused(self):
  a,b,s=self.tables[0]
  with self.assertRaises(q.Refusal):q.check_table(a[:-42],b,s)
 def test_original_byte_drift_refused(self):
  a,b,s=self.tables[0]
  with self.assertRaises(q.Refusal):q.check_table(a[:100]+bytes([a[100]^1])+a[101:],b,s)
 def test_unknown_provider_spec_refused(self):
  a,b,s=self.tables[0];s=copy.deepcopy(s);s['target']='data/text/unknown.txt'
  with self.assertRaises(q.Refusal):q.check_table(a,b,s)
 def test_native_geometry_and_routing_source_identities(self):
  self.assertEqual(self.result['native_tree'],q.NATIVE_TREE);self.assertEqual(self.result['provider_routing_pin'],q.ROUTING_PIN)
 def test_no_native_or_runtime_key_claim(self):
  self.assertFalse(self.result['runtime_lookup_observed']);self.assertFalse(self.result['native_qualified']);self.assertEqual((self.result['logs_read'],self.result['native_operations'],self.result['table_or_runtime_writes']),(0,0,0))
 def test_native_epoch_drift_refused(self):
  real=q.git
  def altered(repo,*args):return b'changed\n' if any(':authoring/current-source36/data'==str(x)[40:] for x in args) else real(repo,*args)
  with patch.object(q,'git',side_effect=altered),self.assertRaises(q.Refusal):q.inspect(REPO)
 def test_provider_route_drift_refused(self):
  real=q.git
  def altered(repo,*args):
   raw=real(repo,*args)
   return raw+b' ' if any(str(x).endswith(':'+q.ROUTING) for x in args) else raw
  with patch.object(q,'git',side_effect=altered),self.assertRaises(q.Refusal):q.inspect(REPO)

if __name__=='__main__':unittest.main(verbosity=2)
