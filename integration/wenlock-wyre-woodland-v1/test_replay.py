import json
import os
from pathlib import Path
import unittest
import replay as r


class ReceiverTests(unittest.TestCase):
    def setUp(self):
        self.body=(r.HERE/"WENLOCK-LEDGER.json").read_bytes()
        self.ledger=json.loads(self.body)

    def test_frozen_pins_and_scope(self):
        self.assertEqual(r.digest(self.body),r.LEDGER_SHA)
        self.assertEqual(len(r.operations(self.ledger["forward_rows"])),30)
        self.assertEqual(len(r.control_geometry(
            {r.GROUND:bytes(49*43*3)},self.ledger["archive_proof"]["incident_logical_tiles"]
        )["route"]),4)
        self.assertEqual(self.ledger["accepted_parent_ground"],r.GROUND_A)
        self.assertEqual(self.ledger["receiver_ground_sha256"]["A_prime"],r.GROUND_A)

    def test_compact_inverse_and_stale_preimage(self):
        a=b"abcdefgh"
        changes=[(1,b"bc",b"XY"),(5,b"f",b"Z")]
        self.assertEqual(r.update_digest(a,changes),r.digest(b"aXYdeZgh"))
        b=r.overlay(a,changes)
        self.assertEqual(r.update_digest(b,[(i,q,p) for i,p,q in changes]),r.digest(a))
        with self.assertRaisesRegex(ValueError,"preimage"):
            r.update_digest(a,[(1,b"lower",b"WENLO")])

    def test_accepted_woodland_word_protection(self):
        words={18+3*(6801*y+x):bytes.fromhex(w)
               for xy in self.ledger["preserved_woodland"].values() for x,y,w in xy}
        class View:
            def __getitem__(_, key):
                return words[key.start]
        expected={"Brescia":61,"Comminges":46,"Pays d’Ouche":70}
        self.assertEqual(r.protect_released(View(),self.ledger,View(),View()),expected)
        x,y,_=self.ledger["preserved_woodland"]["Pays d’Ouche"][0]
        words[18+3*(6801*y+x)]=b"bad"
        with self.assertRaisesRegex(ValueError,"word differs"):
            r.protect_released(View(),self.ledger,View(),View())

    def test_post_norwich_receiver_pin_and_shrewsbury_control(self):
        review=json.loads((r.HERE/"SOURCE-REVIEW.json").read_bytes())
        scene=review["norwich"]
        self.assertEqual(self.ledger["source_main"],review["main"])
        self.assertEqual(self.ledger["receiver_provider_sha256"][scene["path"]],scene["after"]["sha256"])
        self.assertNotEqual(scene["before"]["sha256"],scene["after"]["sha256"])
        opening=b"""campaign imperial_campaign
playable
england
end
start_date 1180 summer
faction england, balanced smith
region Shropshire_Province
character Roger, named character, male, leader, x 2288, y 1147
army
unit Peasants exp 0 armour 0 weapon_lvl 0
region Norfolk_Province
character Henry, named character, male, x 2342, y 1146
army
unit Town Militia exp 0 armour 0 weapon_lvl 0
"""
        self.assertEqual(r.scene_info(opening,r.SCENES[0]),([r.ROUTE[0]],"Roger"))
        with self.assertRaisesRegex(ValueError,"Shrewsbury opening army differs"):
            r.scene_info(opening.replace(b"unit Peasants",b"unit Town Militia"),r.SCENES[0])

    def test_exact_retained_archive_is_read_only_and_inverts(self):
        location=os.environ.get("DLVA_WENLOCK_ARCHIVE_ROOT")
        if not location:
            self.skipTest("Set DLVA_WENLOCK_ARCHIVE_ROOT to the existing retained payload")
        base=Path(location).resolve()/r.BASE
        pins=self.ledger["archive_provider_pins"]["layers"]
        crops={}
        for leaf,layout in r.LAYERS.items():
            bbox=r.RAW if layout[0]==6801 else r.LOGICAL
            crops[leaf],_=r.stable(base/leaf,pins[leaf],lambda data:r.cut(data,layout,bbox))
        self.assertEqual({name:r.digest(body) for name,body in crops.items()},
                         self.ledger["archive_crops_sha256"])
        proof=r.terrain_proof(crops,self.ledger["forward_rows"])
        self.assertEqual((proof["raw_nodes"],proof["odd_odd_centres"],proof["changed_bytes"]),(30,6,30))
        result,_=r.stable(base/r.GROUND,pins[r.GROUND],lambda data:r.close_ground(
            data,self.ledger["forward_rows"],pins[r.GROUND]))
        self.assertEqual(result,self.ledger["archive_ground_sha256"])
        with self.assertRaisesRegex(ValueError,"Wrong file SHA-256"):
            r.stable(base/r.GROUND,r.GROUND_A,lambda data:None)


if __name__=="__main__":
    unittest.main()
