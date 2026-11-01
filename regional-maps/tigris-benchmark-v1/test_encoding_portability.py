"""Default-cp1252 fault injection stays in tests; production declares UTF-8."""
import ast
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
from benchmark import lake_data
from verify_evidence import verify

HERE=Path(__file__).resolve().parent


class EncodingPortabilityTests(unittest.TestCase):
    def test_owned_text_io_declares_utf8(self):
        for file in HERE.glob('*.py'):
            if file.name==Path(__file__).name:continue  # contains intentional failing-codec control below
            for node in ast.walk(ast.parse(file.read_text(encoding='utf-8'))):
                if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr in ('read_text','write_text'):
                    enc=next((v.value for v in node.keywords if v.arg=='encoding'),None)
                    self.assertIsInstance(enc,ast.Constant,f'{file.name}:{node.lineno}')
                    self.assertIn(enc.value,('utf-8','utf-8-sig'),f'{file.name}:{node.lineno}')

    def test_actual_geojson_rejects_cp1252_but_declared_utf8_survives_default(self):
        source=HERE/'inputs/ne50-lakes.geojson'
        with self.assertRaises(UnicodeDecodeError):source.read_bytes().decode('cp1252')
        real=Path.read_text;declared=[]
        def cp1252_default(path,encoding=None,errors=None):
            declared.append(encoding)
            return real(path,encoding=encoding or 'cp1252',errors=errors)
        with patch.object(Path,'read_text',cp1252_default):
            result=lake_data(source,np.array([[44.,37.]]))
        self.assertEqual(len(result),4)
        self.assertEqual(declared,['utf-8'])

    def test_supplied_core_replay_under_cp1252_default_preserves_hashes_and_counts(self):
        real=Path.read_text;calls=[]
        def cp1252_default(path,encoding=None,errors=None):
            calls.append((str(path),encoding))
            return real(path,encoding=encoding or 'cp1252',errors=errors)
        with patch.object(Path,'read_text',cp1252_default):
            result=verify(HERE.parents[1],HERE/'evidence/measured')
        self.assertEqual(result['status'],'PASS')
        self.assertEqual(result['supplied_output_inventory_files'],12)
        self.assertEqual(result['fresh_raw_source_checks'],13)
        self.assertEqual(result['arrays_replayed'],8)
        self.assertTrue(calls)
        self.assertTrue(all(enc in ('utf-8','utf-8-sig') for _,enc in calls),calls)


if __name__=='__main__':unittest.main()
