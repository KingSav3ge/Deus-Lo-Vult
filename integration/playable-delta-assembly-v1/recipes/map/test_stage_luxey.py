from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

import stage_luxey as tool


class LuxeyTest(unittest.TestCase):
    def setUp(self):
        self.p=tool.load_guard()
        self.before=b"A"+bytes.fromhex(tool.SPAN["before_hex"])+b"Z"
        self.after=b"A"+bytes.fromhex(tool.SPAN["after_hex"])+b"Z"
        self.pre=sha256(self.before).hexdigest()
        self.post=sha256(self.after).hexdigest()
        self.span={**tool.SPAN,"offset":1}

    def test_coordinate_and_forward_inverse_words(self):
        self.assertEqual(self.p["offset"]("hgt",*tool.TARGET),tool.SPAN["offset"])
        self.assertEqual(self.p["TABLE"][3].hex(),tool.SPAN["before_hex"])
        self.assertEqual(self.p["TABLE"][4].hex(),tool.SPAN["after_hex"])
        result=tool.proved_image(self.p,self.before,self.span,self.pre,self.post)
        self.assertEqual(result,self.after)
        self.assertEqual(self.p["replay"](result,[self.span],reverse=True),self.before)

    def test_refuse_wrong_file_and_wrong_postimage(self):
        with self.assertRaisesRegex(ValueError,"preimage digest"):
            tool.proved_image(self.p,self.after,self.span,self.pre,self.post)
        with self.assertRaisesRegex(ValueError,"candidate HGT digest"):
            tool.proved_image(self.p,self.before,self.span,self.pre,self.pre)

    def test_refuse_wrong_before_span(self):
        wrong={**self.span,"before_hex":"11111111"}
        with self.assertRaisesRegex(ValueError,"Stale"):
            tool.proved_image(self.p,self.before,wrong,self.pre,self.post)

    def test_collision_and_source_overlap_refused(self):
        with TemporaryDirectory() as temp, patch.object(tool,"POST",self.post):
            root=Path(temp).resolve()
            source=root/"source"
            stage=root/"stage"
            source.mkdir()
            stage.mkdir()
            with self.assertRaisesRegex(ValueError,"separate directory"):
                tool.write_one_stage(source,source,self.after)
            with self.assertRaisesRegex(ValueError,"separate directory"):
                tool.write_one_stage(source,root,self.after)
            self.assertEqual(list(source.iterdir()),[])
            result=tool.write_one_stage(source,stage,self.after)
            self.assertEqual(result.read_bytes(),self.after)
            with self.assertRaises(FileExistsError):
                tool.write_one_stage(source,stage,self.after)

    def test_link_is_refused(self):
        with TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            target=root/"trusted"
            target.mkdir()
            link=root/"link"
            try:
                link.symlink_to(target,target_is_directory=True)
            except OSError as exc:
                self.skipTest(str(exc))
            with self.assertRaisesRegex(ValueError,"indirection"):
                tool.plain_directory(link)


    def verify_reviewed_row(self, retained=0.5, changed_after=1.0):
        # Exercise the production row gate with a compact byte fixture.
        # The scanner result is mocked, but the forward and inverse proof is real.
        preserved=bytes.fromhex(tool.PRESERVED_WORD)
        before=bytes.fromhex(tool.SPAN["before_hex"])+preserved
        after=bytes.fromhex(tool.SPAN["after_hex"])+preserved
        span={**tool.SPAN,"offset":0}
        payloads={"map_heights.hgt":before,"map_heights.tga":bytes.fromhex("040404"),
                  "map_regions.tga":bytes(3),"map_features.tga":bytes(3),
                  "map_ground_types.tga":bytes(3)}
        fixture={**self.p,"read_input":lambda _,entry:payloads[entry[0]],
                 "offset":lambda layer,x,y:4 if layer=="hgt" and (x,y)==tool.PRESERVED_YONNE else 0}
        row={"layer":"hgt","edit":span,"original_codes_hgt_tga":[3,4],
             "retained_layer_relief_margin_codes":retained,
             "changed_layer_relief_margin_after_codes":changed_after,
             "old_edge_steps":[0]*8,"new_edge_steps":[1]*8,
             "masks":{"host_bgr_hex":"6492a6"},"signed_change_codes":1,"logical_tile_centre":False}
        with patch.object(tool,"load_guard",return_value=fixture), \
             patch.object(tool,"scan_candidate",return_value=("eligible",[row])), \
             patch.multiple(tool,SPAN=span,PRE=sha256(before).hexdigest(),POST=sha256(after).hexdigest()):
            return tool.validate_maps(Path("fixture"))

    def test_measured_margins_pass_the_production_row_gate(self):
        image,record=self.verify_reviewed_row()
        self.assertEqual(image,bytes.fromhex("49321543")+bytes.fromhex(tool.PRESERVED_WORD))
        self.assertEqual(record["candidate"]["retained_layer_relief_margin_codes"],0.5)
        self.assertEqual(record["candidate"]["changed_layer_relief_margin_after_codes"],1.0)

    def test_each_wrong_relief_margin_refused(self):
        for retained,changed_after in ((1.0,1.0),(0.5,0.5)):
            with self.subTest(retained=retained,changed_after=changed_after):
                with self.assertRaisesRegex(ValueError,"Candidate row differs"):
                    self.verify_reviewed_row(retained,changed_after)



if __name__=="__main__":
    unittest.main()
