import copy
import unittest
import json
import tempfile
from pathlib import Path
from unittest.mock import patch
import england_fixture as f
from england_fixture import audit, section, unit_definition

SCENE = '''start_date 1180 summer
timescale 0.50
faction england, balanced smith
denari 10000
settlement
{
 level large_town
 region London_Province
 population 3800
 faction_creator france
}
settlement
{
 level village
 region Kent_Province
 population 400
 faction_creator england
}
character\tHenry of_Normandy, named character, male, leader, age 47, x 10, y 20
army
unit NE Bodyguard exp 1 armour 0 weapon_lvl 0
unit Peasants exp 0 armour 0 weapon_lvl 0
character\tHenry, general, male, age 30, x 11, y 21
army
unit Peasants exp 0 armour 0 weapon_lvl 0
faction france, balanced smith
denari 5000
'''
CHAR = 'type named character\nwage_base 200\ntype general\nwage_base 0\n'
EDU = '''type NE Bodyguard
category cavalry
class heavy
soldier NE_Bodyguard, 16, 0, 1
attributes general_unit
stat_mental 17, disciplined, highly_trained
stat_cost 1, 1665, 166, 60, 50, 555, 1, 100
ownership england, france
era 0 england
type Peasants
category infantry
class light
soldier Peasants, 80, 0, 0.4
attributes is_peasant
stat_mental 7, low, untrained
stat_cost 1, 590, 59, 75, 60, 180, 4, 30
ownership england, france
era 0 france
'''
CROSS = [{'active':True,'wasteland':False,'source_region':r,'index':i,
          'settlement':n,'owner':'england','city_game_xy':xy}
         for r,i,n,xy in [('London_Province',27,'London',[10,20]),('Kent_Province',25,'Canterbury',[11,21])]]


class FixtureTests(unittest.TestCase):
    def go(self,scene=SCENE,edu=EDU,cross=None):
        return audit(scene,edu,CHAR,CROSS if cross is None else cross)

    def test_positive_and_wages_separate(self):
        r=self.go()
        self.assertEqual(r['totals'],{'companies':3,'ordinary_infantry_companies':2,'bodyguard_companies':1,
            'nominal_men':176,'nominal_value':2845,'nominal_upkeep':284,
            'character_wage_base_exposure_separate':200,'actual_engine_charges':None})

    def test_same_given_name_not_an_identity_join(self):
        r=self.go(SCENE.replace('Henry of_Normandy','Henry'))
        self.assertEqual([a['holding_id'] for a in r['actors']],[27,25])

    def test_crosswalk_order_is_not_identity(self):
        self.assertEqual(self.go(),self.go(cross=list(reversed(CROSS))))

    def test_creator_is_not_current_owner(self):
        self.assertEqual(self.go()['holdings'][0]['owner'],'england')
        self.assertEqual(self.go()['holdings'][0]['creator'],'france')

    def test_explicit_era_gate_not_invented(self):
        d=self.go()['unit_definitions']['Peasants']
        self.assertTrue(d['england_owned']);self.assertFalse(d['era0_explicit_england'])
        self.assertEqual(d['recruitment_eligibility'],'UNRESOLVED_EDB_NOT_IN_SCOPE')

    def test_duplicate_core_refused(self):
        with self.assertRaises(ValueError): self.go(cross=CROSS+[copy.deepcopy(CROSS[0])])

    def test_missing_core_refused(self):
        with self.assertRaises(ValueError): self.go(cross=CROSS[:1])

    def test_wrong_owner_refused(self):
        rows=copy.deepcopy(CROSS);rows[0]['owner']='france'
        with self.assertRaises(ValueError): self.go(cross=rows)

    def test_duplicate_faction_refused(self):
        with self.assertRaises(ValueError): self.go(SCENE+'\nfaction england, balanced smith\n')

    def test_duplicate_unit_definition_refused(self):
        with self.assertRaises(ValueError): self.go(edu=EDU+EDU)

    def test_unowned_unit_refused(self):
        with self.assertRaises(ValueError): self.go(edu=EDU.replace('ownership england, france','ownership france'))

    def test_actor_off_owned_site_refused(self):
        with self.assertRaises(ValueError): self.go(SCENE.replace('x 11, y 21','x 99, y 99'))

    def test_duplicate_actor_coordinate_refused(self):
        with self.assertRaises(ValueError): self.go(SCENE.replace('x 11, y 21','x 10, y 20'))

    def test_missing_leader_refused(self):
        with self.assertRaises(ValueError): self.go(SCENE.replace(', leader,',','))

    def test_bodyguard_training_never_ordinary_foot(self):
        r=self.go();self.assertEqual(r['totals']['ordinary_infantry_companies'],2)
        self.assertTrue(r['unit_definitions']['NE Bodyguard']['general_unit'])

    def test_tampered_armour_changes_record_pin(self):
        before=self.go();after=self.go(SCENE.replace('armour 0','armour 1',1))
        self.assertNotEqual(before['actors'][0]['record_pin'],after['actors'][0]['record_pin'])

    def test_source_pin_refuses_tamper_and_missing_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);receipt=[]
            for p in (f.SCENE,f.EDU,f.CHAR,f.CROSSWALK,f.REF):
                q=root/p;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b'synthetic')
                receipt.append({'path':p,**f.pin(b'synthetic')})
            (root/'INTAKE-RECEIPT.json').write_text(json.dumps(receipt))
            with patch.object(f,'BASE',root):
                self.assertEqual(len(f.load_inputs(root)),5)
                (root/f.CHAR).write_bytes(b'Synthetic')
                with self.assertRaises(ValueError):f.load_inputs(root)
                (root/f.CHAR).unlink()
                with self.assertRaises(OSError):f.load_inputs(root)

    def test_chronology_refuses_opening_age_and_binding_changes(self):
        c=json.loads((f.BASE/'APRIL14-CHRONOLOGY.json').read_text())
        f.validate_chronology(c)
        for mutate in ('age','native','heir','date','death','duplicate'):
            bad=copy.deepcopy(c)
            if mutate=='age':bad['claims'][0]['age_on_proposed_day']=46
            if mutate=='native':bad['applied_to_native']=True
            if mutate=='heir':bad['claims'][1]['native_heir_binding']='Henry'
            if mutate=='date':bad['proposed_opening_reference']='1180-06-14'
            if mutate=='death':bad['claims'][1]['death']='1179-01-01'
            if mutate=='duplicate':bad['claims'].append(copy.deepcopy(bad['claims'][0]))
            with self.subTest(mutate=mutate),self.assertRaises(ValueError):f.validate_chronology(bad)


if __name__=='__main__': unittest.main()
