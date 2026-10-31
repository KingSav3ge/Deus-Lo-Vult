import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from audit_native_trait_closure import audit

TRAITS = '''Trait Apprentice
 Description apprentice_desc
 AntiTraits Veteran
Trait Veteran
 Description veteran_desc
Trigger Learn
 WhenToTest CharacterTurnEnd
 Condition Trait Apprentice > 0
 and SettlementBuildingExists >= school
 Affects Veteran 1 Chance 100
'''
TEXT = '{apprentice_desc}Apprentice\n{veteran_desc}Veteran\n'
BUILDINGS = 'building academy\n levels school university\n'
SELECTION = {"triggers": ["Learn"], "traits": ["Apprentice"]}


class NativeTraitFeatureTests(unittest.TestCase):
    def run_audit(self, traits=TRAITS, text=TEXT, buildings=BUILDINGS, selection=None):
        return audit(traits, text, buildings, SELECTION if selection is None else selection)

    def test_complete_reference_scope_never_authorizes_activation(self):
        r=self.run_audit(); self.assertTrue(r['source_reference_closure_verified'])
        self.assertFalse(r['native_activation_allowed']);self.assertFalse(r['runtime_tested'])

    def test_missing_trait_and_antitrait_are_distinct_required_references(self):
        r=self.run_audit(traits=TRAITS.replace('AntiTraits Veteran','AntiTraits Absent').replace('Affects Veteran','Affects Lost'))
        self.assertEqual(r['missing']['traits'],['Absent','Lost'])

    def test_missing_localization_and_school_are_reported(self):
        r=self.run_audit(text='',buildings='levels university')
        self.assertEqual(r['missing']['localization'],['apprentice_desc','veteran_desc'])
        self.assertEqual(r['missing']['building_levels'],['school'])

    def test_case_sensitive_names_are_not_aliases(self):
        self.assertEqual(self.run_audit(selection={'triggers':['learn'],'traits':[]})['missing']['triggers'],['learn'])

    def test_comments_do_not_create_dependencies(self):
        self.assertTrue(self.run_audit(traits=TRAITS+'; Affects Missing 1 Chance 100\n')['source_reference_closure_verified'])

    def test_duplicate_definitions_and_selectors_are_rejected(self):
        for t,s in [(TRAITS+'Trait Apprentice\n',SELECTION),(TRAITS,{'triggers':['Learn','Learn'],'traits':[]})]:
            with self.assertRaises(ValueError):self.run_audit(traits=t,selection=s)

    def test_antitrait_cycles_terminate_without_missing_definitions(self):
        self.assertTrue(self.run_audit(traits=TRAITS.replace('Trait Veteran\n','Trait Veteran\n AntiTraits Apprentice\n'))['source_reference_closure_verified'])

    def test_selection_shape_and_empty_scope_rejected(self):
        for s in [[],{'triggers':[],'traits':[]},{'triggers':'Learn','traits':[]},{'triggers':['Learn'],'traits':[3]}]:
            with self.assertRaises(ValueError):self.run_audit(selection=s)

    def test_building_declarations_accept_tab_whitespace(self):
        self.assertTrue(self.run_audit(buildings='levels\tschool university')['source_reference_closure_verified'])

    def test_plus_level_is_not_silently_truncated_to_base_level(self):
        r=self.run_audit(traits=TRAITS.replace('>= school','>= school+1'))
        self.assertEqual(r['missing']['building_levels'],['school+1'])
        self.assertFalse(r['source_reference_closure_verified'])

    def test_plus_level_resolves_only_its_exact_declaration(self):
        r=self.run_audit(traits=TRAITS.replace('>= school','>= school+1'),buildings='levels school+1')
        self.assertTrue(r['source_reference_closure_verified'])
        self.assertEqual(r['building_levels'],['school+1'])

    def test_missing_spouse_trait_is_a_required_reference(self):
        r=self.run_audit(traits=TRAITS.replace('Condition Trait Apprentice > 0','Condition SpouseTrait Unprovided > 0'))
        self.assertEqual(r['missing']['traits'],['Unprovided'])
        self.assertFalse(r['source_reference_closure_verified'])

    def test_spouse_trait_resolves_by_exact_trait_identity(self):
        r=self.run_audit(traits=TRAITS.replace('Condition Trait Apprentice > 0','Condition SpouseTrait Veteran > 0'))
        self.assertTrue(r['source_reference_closure_verified'])

    def test_antitrait_space_tab_separators_preserve_missing_reference(self):
        for separator in (' ', '\t', ' \t'):
            with self.subTest(separator=repr(separator)):
                traits=TRAITS.replace('AntiTraits Veteran', 'AntiTraits'+separator+'Absent')
                r=self.run_audit(traits=traits)
                self.assertEqual(r['missing']['traits'], ['Absent'])
                self.assertFalse(r['source_reference_closure_verified'])

    def test_tab_separated_trait_trigger_and_antitrait_symbols_resolve(self):
        traits=TRAITS.replace('Trait ', 'Trait\t').replace('Trigger Learn', 'Trigger\tLearn')
        traits=traits.replace('AntiTraits Veteran', 'AntiTraits\tVeteran')
        r=self.run_audit(traits=traits)
        self.assertTrue(r['source_reference_closure_verified'])
        self.assertEqual(sorted(r['trait_definitions']), ['Apprentice', 'Veteran'])

    def test_cli_tab_antitrait_missing_and_resolved_reference(self):
        tool=Path(__file__).resolve().parents[1]/'tools/audit_native_trait_closure.py'
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for target,expected in [('Absent',1),('Veteran',0)]:
                values={'traits':TRAITS.replace('AntiTraits Veteran','AntiTraits\t'+target),
                        'localization':TEXT,'buildings':BUILDINGS,'selection':json.dumps(SELECTION)}
                args=[sys.executable,'-B',str(tool)]
                for name,text in values.items():
                    p=root/name;p.write_text(text);args += ['--'+name,str(p)]
                out=root/(target+'.json');args += ['--output',str(out)]
                result=subprocess.run(args,capture_output=True)
                self.assertEqual(result.returncode,expected,result.stderr.decode())
                report=json.loads(out.read_text())
                self.assertEqual(report['missing']['traits'],['Absent'] if expected else [])
                self.assertEqual(report['source_reference_closure_verified'],expected==0)
                self.assertFalse(report['native_activation_allowed'])
                self.assertFalse(report['runtime_tested'])

    def test_cli_missing_references_exit_one_invalid_or_existing_output_exit_two(self):
        tool=Path(__file__).resolve().parents[1]/'tools/audit_native_trait_closure.py'
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);values={'traits':TRAITS,'localization':'','buildings':BUILDINGS,'selection':json.dumps(SELECTION)}
            args=[sys.executable,str(tool)]
            for name,text in values.items():
                p=root/name;p.write_text(text);args += ['--'+name,str(p)]
            out=root/'report.json';args += ['--output',str(out)]
            self.assertEqual(subprocess.run(args,capture_output=True).returncode,1)
            self.assertFalse(json.loads(out.read_text())['source_reference_closure_verified'])
            self.assertEqual(subprocess.run(args,capture_output=True).returncode,2)
            out.unlink();(root/'localization').write_text(TEXT)
            self.assertEqual(subprocess.run(args,capture_output=True).returncode,0)
            self.assertFalse(json.loads(out.read_text())['native_activation_allowed'])
            out.unlink();(root/'selection').write_text('{}')
            self.assertEqual(subprocess.run(args,capture_output=True).returncode,2);self.assertFalse(out.exists())


if __name__=='__main__':unittest.main()
