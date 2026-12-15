import unittest
from stage_navarre import transform, opening, pools, TO

EDB = b'''building core_building
{
    levels wooden_pallisade stone_wall
    {
        wooden_pallisade city requires factions { southern_european, }
        {
            capability
            {
                recruit_pool "Peasant Crossbowmen" 1 0.7 6 0 requires factions { leon, navarre, } and event_counter governor_present 1
                recruit_pool "Peasant Crossbowmen" 1 0.7 6 0 requires factions { aragon, }
                recruit_pool "Spear Militia" 1 0.5 4 0 requires factions { leon, navarre, }
            }
        }
        stone_wall city requires factions { southern_european, }
        {
            capability
            {
                recruit_pool "Peasant Crossbowmen" 1 0.7 6 0 requires factions { leon, navarre, }
            }
        }
    }
}
'''
EDU=b'''type             DLVA navarre Javelinmen
category         infantry
class            skirmish
stat_pri         3, 2, javelin, 45, 4
ownership        navarre
'''
SCENE=b'''faction navarre, balanced
settlement
{
    region Pamplona_Province
    building
    {
        type core_building wooden_pallisade
    }
}
; >>>> start of regions section
'''
SITE=[('core_building','wooden_pallisade')]
class Patch(unittest.TestCase):
    def test_scope(self):
        b,loc=transform(EDB,EDU,SCENE,SITE)
        self.assertIn(b'requires factions { navarre, } and event_counter governor_present 1',b)
        self.assertEqual(loc,{'core_building/wooden_pallisade':['Pamplona_Province']})
        self.assertEqual(len(pools(b)-pools(EDB)),1)
        self.assertEqual(len(pools(EDB)-pools(b)),1)
        self.assertIn(b'recruit_pool "Peasant Crossbowmen" 1 0.7 6 0 requires factions { aragon, }',b)
    def test_wrong_owner_refused(self):
        with self.assertRaises(ValueError):transform(EDB,EDU.replace(b'ownership        navarre',b'ownership        leon'),SCENE,SITE)
    def test_wrong_weapon_refused(self):
        with self.assertRaises(ValueError):transform(EDB,EDU.replace(b', javelin,',b', arrow,'),SCENE,SITE)
    def test_later_level_refused(self):
        with self.assertRaises(ValueError):transform(EDB,EDU,SCENE,[('core_building','stone_wall')])
    def test_no_double_application(self):
        b,_=transform(EDB,EDU,SCENE,SITE)
        with self.assertRaises(ValueError):transform(b,EDU,SCENE,SITE)
    def test_crlf_preserved(self):
        a=EDB.replace(b'\n',b'\r\n')
        b,_=transform(a,EDU,SCENE,SITE)
        self.assertNotIn(b'\n',b.replace(b'\r\n',b''))
    def test_single_owner_unchanged_neighbors(self):
        a=EDB.replace(b'{ leon, navarre, } and',b'{ navarre, } and')
        b,_=transform(a,EDU,SCENE,SITE)
        self.assertEqual(len(a.splitlines()),len(b.splitlines()))
        self.assertEqual(len(pools(b)-pools(a)),1)
    def test_existing_duplicate_refused(self):
        a=EDB.replace(b'                recruit_pool "Spear Militia"',b'                recruit_pool "'+TO.encode()+b'" 1 0.5 3 0 requires factions { navarre, }\n                recruit_pool "Spear Militia"')
        with self.assertRaises(ValueError):transform(a,EDU,SCENE,SITE)
if __name__=='__main__':unittest.main()
