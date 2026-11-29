import json
import unittest
from unittest.mock import patch
from pathlib import Path

import replay as r


class ReplayTests(unittest.TestCase):
    def test_virtual_full_forward_and_inverse(self):
        old = b"abcdefghijk"
        exact = [(1,b"bc",b"24"),(6,b"ghi",b"987")]
        expected = b"a24def987jk"
        self.assertEqual(r.update_digest(old,exact),r.digest(expected))
        self.assertEqual(r.overlay(old,exact)[:],expected)
        rev = [(offset,new,before) for offset,before,new in exact]
        self.assertEqual(r.update_digest(r.overlay(old,exact),rev),r.digest(old))

    def test_bad_preimages_duplicate_and_bounds_refused(self):
        for changes in (
            [(0,b"xx",b"bb")],
            [(0,b"ab",b"zz"),(1,b"b",b"x")],
            [(-1,b"a",b"x")],
            [(3,b"b",b"x")],
        ):
            with self.subTest(changes=changes),self.assertRaisesRegex(ValueError,"preimage"):
                r.update_digest(b"abc",changes)

    def test_direct_sw_crop_and_layout(self):
        header = r.raster_header(2,2,3)
        words = bytes.fromhex("010203111213212223313233")
        self.assertEqual(r.cut(header+words,(2,2,3),(1,0,1,1)),bytes.fromhex("111213313233"))
        with self.assertRaisesRegex(ValueError,"layout"):
            r.cut(header[:-1]+b"\x20"+words,(2,2,3),(1,0,1,1))

    def test_frozen_coordinates_and_inverse(self):
        packet = (r.HERE/"COMMINGES-LEDGER.json").read_bytes()
        self.assertEqual(r.digest(packet),r.LEDGER_SHA)
        ledger=json.loads(packet)
        rows=ledger["forward_rows"]
        self.assertEqual(len(r.operations(rows)),46)
        self.assertEqual(ledger["inverse_rows"],[[x,y,new,old] for x,y,old,new in rows])
        with self.assertRaisesRegex(ValueError,"coordinate"):
            r.operations([rows[0],*rows[:-1]])

    def test_opening_ownership_and_actor(self):
        scene = b"""campaign imperial_campaign
playable
toulouse
end
start_date 1180 summer
faction toulouse, balanced smith
region Toulouse_Province
character Alain, named character, male, leader, x 2394, y 991
"""
        self.assertEqual(r.scene_info(scene,r.SCENES[0]),([(2394,991)],"Alain"))
        for wrong in (scene.replace(b"faction toulouse",b"faction france"),
                      scene.replace(b"x 2394",b"x 2393"),
                      scene.replace(b"region Toulouse",b"region Cahors")):
            with self.assertRaisesRegex(ValueError,"witness"):
                r.scene_info(wrong,r.SCENES[0])

    def test_preserve_published_brescia_as_part_of_receiver(self):
        ledger=json.loads((r.HERE/"COMMINGES-LEDGER.json").read_bytes())
        sparse=ledger["brescia_protection"]["expected_postimage_xy_bgr"]
        words={
            18+3*(6801*y+x):bytes.fromhex(code) for x,y,code in sparse
        }

        class SparseGround:
            def __getitem__(self,key):
                return words.get(key.start, bytes(3))

        good=SparseGround()
        self.assertEqual(r.protected_brescia(good,ledger,good,good),61)
        bad=SparseGround()
        # A mistaken rollback of one Brescia word has the pre-release value.
        class BadRollback:
            def __getitem__(self,key):
                if key.start==min(words):
                    return bytes.fromhex("808000")
                return bad[key]
        with self.assertRaisesRegex(ValueError,"Released Brescia word differs"):
            r.protected_brescia(good,ledger,good,BadRollback())
        sparse[0]=[*r.pixels()[0],"008000"]
        with self.assertRaisesRegex(ValueError,"overlaps released Brescia"):
            r.protected_brescia(good,ledger,good,good)

    def test_route_quiet_aprons_and_intentional_target_overlap(self):
        ledger=json.loads((r.HERE/"COMMINGES-LEDGER.json").read_bytes())
        n=(r.RAW[2]-r.RAW[0]+1)*(r.RAW[3]-r.RAW[1]+1)*3
        crops={r.GROUND:bytes(n)}
        tiles=ledger["proof"]["incident_logical_tiles"]
        result=r.control_geometry(crops,tiles)
        self.assertEqual(result["route"]["tile_count"],12)
        self.assertEqual(result["quiet"]["tile_count"],9)
        self.assertEqual(result["route"]["min_logical_chebyshev_to_edit"],5)
        self.assertEqual(result["quiet"]["min_logical_chebyshev_to_edit"],3)
        self.assertEqual(result["target_static_tiles"],76)
        with patch.object(r,"QUIET",r.CAMERA),self.assertRaisesRegex(ValueError,"touches a control"):
            r.control_geometry(crops,tiles)

    def test_custom_battle_overlap_is_a_hard_stop(self):
        def catalogue(first=(100,100)):
            a,b=first
            terms=[f"custom_location first\n{{\n location {a} {b}\n}}\n"]
            terms.extend(f"custom_location site {i}\n{{\n location {i+200} 100\n}}\n"
                         for i in range(19))
            return "".join(terms).encode()
        self.assertEqual(r.battle_disjoint(catalogue())["count"],20)
        with self.assertRaisesRegex(ValueError,"overlaps Comminges"):
            r.battle_disjoint(catalogue(r.CAMERA))

    def test_exact_archive_replay_and_deliberate_bad_guard(self):
        base=Path("/workspace/Deus-Lo-Vult/profiles/1180-observed/payload")/r.BASE
        if not base.is_dir():
            self.skipTest("Exact retained 1180 profile unavailable")
        ledger=json.loads((r.HERE/"COMMINGES-LEDGER.json").read_bytes())
        pins=ledger["archive_input_pins"]["layers"]
        crops={}
        for leaf,layout in r.LAYERS.items():
            bounds=r.RAW if layout[0]==6801 else r.LOGICAL
            crops[leaf],_=r.stable(base/leaf,pins[leaf],lambda raw:r.cut(raw,layout,bounds))
        args=crops,ledger["forward_rows"]
        proof=r.terrain_proof(*args,occupied=[r.ROUTE[0]])
        self.assertEqual(proof["raw_nodes"],46)
        self.assertEqual(proof["changed_bytes"],70)
        self.assertEqual(proof["odd_odd_centres"],11)
        result,_=r.stable(base/r.GROUND,pins[r.GROUND],
                          lambda data:r.close_ground(data,args[1],pins[r.GROUND]))
        self.assertEqual(result,ledger["archive_ground_virtual_sha256"])
        with self.assertRaisesRegex(ValueError,"Overlap with hold"):
            r.terrain_proof(*args,reservations={"Gredos":[4770,1966,4771,1967]})
        with self.assertRaisesRegex(ValueError,"three-tile apron"):
            r.terrain_proof(*args,occupied=[(2387,984)])
        for layer,bounds,q,word,error in (
            (r.FEATURES,r.LOGICAL,(2387,984),bytes.fromhex("ffff00"),"Feature/trade"),
            (r.REGIONS,r.LOGICAL,(2387,984),bytes.fromhex("298ce9"),"Province/shore"),
            (r.TGA,r.RAW,(4774,1967),bytes.fromhex("f60000"),"paired dry"),
            (r.GROUND,r.RAW,(4774,1967),bytes.fromhex("008000"),"Stale candidate ground"),
            (r.TRADE,r.LOGICAL,r.ROUTE[1],bytes.fromhex("ff0000"),"Ordinary control"),
        ):
            x,y=q
            offset=3*((y-bounds[1])*(bounds[2]-bounds[0]+1)+x-bounds[0])
            changed=crops[layer][:offset]+word+crops[layer][offset+3:]
            with self.subTest(layer=layer),self.assertRaisesRegex(ValueError,error):
                r.terrain_proof({**crops,layer:changed},args[1])


if __name__=="__main__":
    unittest.main()
