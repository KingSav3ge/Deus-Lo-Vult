import json
import unittest
from pathlib import Path
from unittest.mock import patch

import replay as r


class ReplayTests(unittest.TestCase):
    def setUp(self):
        body=(r.HERE/"OUCHE-LEDGER.json").read_bytes()
        self.assertEqual(r.digest(body),r.LEDGER_SHA)
        self.ledger=json.loads(body)

    def test_forward_and_inverse(self):
        before=b"abcdefg"
        edits=[(1,b"bc",b"23"),(4,b"ef",b"56")]
        f=r.overlay(before,edits)
        self.assertEqual(r.update_digest(before,edits),r.digest(b"a23d56g"))
        self.assertEqual(r.update_digest(f,[(i,b,a) for i,a,b in edits]),r.digest(before))

    def test_stale_or_overlapping_edit(self):
        for edits in ([(0,b"z",b"x")],[(0,b"ab",b"xy"),(1,b"b",b"9")]):
            with self.subTest(edits=edits),self.assertRaisesRegex(ValueError,"preimage"):
                r.update_digest(b"abc",edits)

    def test_scope_and_explicit_inverse(self):
        rows=self.ledger["forward_rows"]
        self.assertEqual(len(r.operations(rows)),70)
        self.assertEqual(self.ledger["inverse_rows"],[[x,y,n,o] for x,y,o,n in rows])
        with self.assertRaisesRegex(ValueError,"coordinate"):
            r.operations([rows[0],*rows[:-1]])

    def test_released_ground_survives(self):
        accepted={18+3*(6801*y+x):bytes.fromhex(w)
                  for rows in self.ledger["preserved_woodland"].values() for x,y,w in rows}

        class View:
            def __getitem__(self,key):
                return accepted[key.start]

        v=View()
        self.assertEqual(r.protect_released(v,self.ledger,v,v),{"Brescia":61,"Comminges":46})
        accepted[min(accepted)]=bytes.fromhex("808000")
        with self.assertRaisesRegex(ValueError,"Released Comminges word differs"):
            r.protect_released(v,self.ledger,v,v)

    def test_stencils_and_quiet_overlap(self):
        p=self.ledger["archive_proof"]
        v=r.control_geometry({r.GROUND:bytes(61*43*3)},p["incident_logical_tiles"])
        self.assertEqual((v["route"]["min_logical_chebyshev_to_edit"],
                          v["quiet"]["min_logical_chebyshev_to_edit"]),(4,3))
        with patch.object(r,"QUIET",r.CAMERA),self.assertRaisesRegex(ValueError,"touches a control"):
            r.control_geometry({r.GROUND:bytes(61*43*3)},p["incident_logical_tiles"])

    def test_archive_provider_and_feature_refusal(self):
        b=Path("/workspace/Deus-Lo-Vult/profiles/1180-observed/payload")/r.BASE
        if not b.is_dir():
            self.skipTest("Exact retained 1180 profile unavailable")
        pins=self.ledger["archive_provider_pins"]["layers"]
        crops={}
        for n,fmt in r.LAYERS.items():
            box=r.RAW if fmt[0]==6801 else r.LOGICAL
            crops[n],_=r.stable(b/n,pins[n],lambda raw:r.cut(raw,fmt,box))
        rows=self.ledger["forward_rows"]
        proof=r.terrain_proof(crops,rows,occupied=[r.ROUTE[0]])
        self.assertEqual((proof["raw_nodes"],proof["odd_odd_centres"],proof["changed_bytes"]),
                         (70,22,118))
        result,_=r.stable(b/r.GROUND,pins[r.GROUND],
                          lambda raw:r.close_ground(raw,rows,pins[r.GROUND]))
        self.assertEqual(result,self.ledger["archive_ground_sha256"])
        x,y=r.CAMERA
        at=3*((y-r.LOGICAL[1])*30+x-r.LOGICAL[0])
        f=crops[r.FEATURES]
        crops[r.FEATURES]=f[:at]+bytes.fromhex("ffff00")+f[at+3:]
        with self.assertRaisesRegex(ValueError,"Feature/trade"):
            r.terrain_proof(crops,rows)


if __name__=="__main__":
    unittest.main()
