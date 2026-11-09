"""Workbook memory buffers close even when parsing fails; no Windows file handle retained."""
import importlib.util
import io
import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(os.environ.get('DLVA_MATRIX_TEST_ROOT',Path(__file__).resolve().parents[1]))
VERIFIER=Path(os.environ.get('DLVA_MATRIX_VERIFIER',ROOT/'tools/verify_current_matrix.py'))
spec=importlib.util.spec_from_file_location('matrix_buffer_verifier',VERIFIER)
gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)

class MatrixBufferLifetime(unittest.TestCase):
 def capture(self):
  buffers=[]
  def new_buffer(raw):
   buffer=io.BytesIO(raw);buffers.append(buffer);return buffer
  return buffers,SimpleNamespace(BytesIO=new_buffer)
 def test_actual_verification_closes_workbook_buffer(self):
  buffers,fake_io=self.capture()
  with patch.object(gate,'io',fake_io):result=gate.verify(ROOT)
  self.assertEqual(result['status'],'PASS',result)
  self.assertEqual(len(buffers),1)
  self.assertTrue(buffers[0].closed)
 def test_loader_error_closes_workbook_buffer(self):
  buffers,fake_io=self.capture()
  with patch.object(gate,'io',fake_io),patch.object(gate,'load_workbook',side_effect=ValueError('invalid test workbook')):
   result=gate.verify(ROOT)
  self.assertEqual(result['status'],'FAIL')
  self.assertFalse(result['checks']['all_required_data_readable'])
  self.assertIn('invalid test workbook',result['details']['all_required_data_readable'])
  self.assertEqual(len(buffers),1)
  self.assertTrue(buffers[0].closed)

if __name__=='__main__':unittest.main()
