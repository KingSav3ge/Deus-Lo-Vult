import importlib.util
from pathlib import Path
import unittest
P=Path(__file__).resolve().parents[1]/'tools/validate_settlement_cores.py'
S=importlib.util.spec_from_file_location('cores',P);m=importlib.util.module_from_spec(S);S.loader.exec_module(m)
def scene(kind,level,cores):
 return ("faction england, balanced smith\nsettlement"+(" castle" if kind=="castle" else "")+"\n{\n level "+level+"\n region Test_Province\n population 2000\n"+"".join(" building\n {\n type "+c+" "+v+"\n }\n" for c,v in cores)+"}\n").encode()
class CoreTests(unittest.TestCase):
 def test_city_table(self):
  for level,core in m.CITY_CORES.items():self.assertTrue(m.validate_all_cores(scene('city',level,[('core_building',core)]))['compatible'])
 def test_castle_separate_table(self):
  for level,core in m.CASTLE_CORES.items():self.assertTrue(m.validate_all_cores(scene('castle',level,[('core_castle_building',core)]))['compatible'])
 def test_exact_town_wall_regression(self):
  with self.assertRaises(ValueError):m.validate_all_cores(scene('city','town',[('core_building','wooden_wall')]))
 def test_village_none_special_case(self):
  self.assertTrue(m.validate_all_cores(scene('city','village',[]))['compatible'])
 def test_cross_chain_rejected(self):
  for kind,chain,core in [('city','core_castle_building','wooden_castle'),('castle','core_building','wooden_pallisade')]:
   with self.assertRaises(ValueError):m.validate_all_cores(scene(kind,'town',[(chain,core)]))
 def test_duplicate_core_rejected(self):
  with self.assertRaises(ValueError):m.validate_all_cores(scene('city','town',[('core_building','wooden_pallisade')]*2))
 def test_missing_core_above_village_rejected(self):
  with self.assertRaises(ValueError):m.validate_all_cores(scene('city','town',[]))
 def test_castle_huge_city_rejected(self):
  with self.assertRaises(ValueError):m.validate_all_cores(scene('castle','huge_city',[('core_castle_building','citadel')]))
if __name__=='__main__':unittest.main(verbosity=2)
