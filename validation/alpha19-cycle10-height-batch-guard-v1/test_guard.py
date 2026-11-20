from copy import deepcopy
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import guard


LAYOUT = json.loads(Path(__file__).with_name('FIXTURES.json').read_text(encoding='utf-8'))
W, H = LAYOUT['logical_dimensions']
NW, NH = 2*W+1, 2*H+1
ORDINARY = bytes((100,48,102))


def tile_image(color):
    header = bytes([0,0,2])+bytes(9)+struct.pack('<HHBB',W,H,24,0)
    return bytearray(header + color*(W*H))


def pixel_put(body, x, y, color):
    start = 18 + 3*(W*y+x)
    body[start:start+3] = color


def build(fixture):
    x, y = fixture['raw_bottom_xy']
    i = NW*y+x
    off = 8+4*i
    a = bytearray(struct.pack('<II',NW,NH) + bytes.fromhex(fixture['surrounding_a_and_candidate_hex'])*(NW*NH))
    a[off:off+4] = bytes.fromhex(fixture['before_hex'])
    c = bytearray(a)
    c[off:off+4] = bytes.fromhex(fixture['after_hex'])
    regions, features = tile_image(ORDINARY), tile_image(bytes(3))
    for tx,ty in fixture['sea_tiles_raw_bottom_xy']:
        pixel_put(regions,tx,ty,guard.SEA)
    edits = {}
    if a != c:
        edits[i] = (bytes(a[off:off+4]),bytes(c[off:off+4]),False)
    return a,c,regions,features,edits


def review(parts, watch=None):
    a,c,regions,features,edits=parts
    return guard.evaluate(a,c,regions,features,(W,H),edits,watch=watch)


def named(index):
    return deepcopy(LAYOUT['fixtures'][index])


class GuardTests(unittest.TestCase):
    def test_fixture_status_and_msi_signatures(self):
        for fixture in LAYOUT['fixtures']:
            with self.subTest(fixture=fixture['id']):
                result = review(build(fixture), {'sample':tuple(fixture['raw_bottom_xy'])})
                self.assertEqual(result['status'],fixture['expected_status'])
                self.assertEqual(result['native'],'NOT_RUN')
                self.assertTrue(set(fixture['required_reasons']) <= set(result['reason_counts']))
                if 'msi_observed' not in fixture:
                    continue
                measured=fixture['msi_observed']
                x,y=measured['raw_bottom_xy']
                self.assertEqual(8+4*(6801*y+x),measured['hgt_byte_offset'])
                self.assertEqual(fixture['before_hex'],measured['A_word_le_hex'])
                self.assertEqual(fixture['after_hex'],measured['full_R_word_le_hex'])
                self.assertEqual((x%2,y%2),tuple(n%2 for n in fixture['raw_bottom_xy']))
                actual=result['watch']['sample']['authored_support']
                self.assertEqual(actual['land_count'],measured['incident_land_tiles'])
                self.assertEqual(actual['sea_count'],measured['incident_sea_tiles'])

    def test_exact_inland_sign_exception_and_coast_veto(self):
        fixture=named(1)
        fixture.update(before_hex=struct.pack('<f',-2).hex(), after_hex=struct.pack('<f',5).hex(),
                       surrounding_a_and_candidate_hex=struct.pack('<f',10).hex())
        parts=build(fixture)
        self.assertIn('UNAPPROVED_SIGN_FLIP',review(parts)['reason_counts'])
        edits=parts[-1]
        index=next(iter(edits))
        edits[index]=(*edits[index][:2],True)
        self.assertEqual(review(parts)['status'],'PASS')

        coast=build(named(2))
        edits=coast[-1]
        index=next(iter(edits))
        edits[index]=(*edits[index][:2],True)
        reasons=review(coast)['reason_counts']
        self.assertIn('COAST_BRIDGE_RISK',reasons)
        self.assertNotIn('UNAPPROVED_SIGN_FLIP',reasons)

    def test_protected_markers_features_and_region_boundary(self):
        for color in (guard.TOWN,guard.PORT,bytes((10,12,14))):
            with self.subTest(color=color):
                fixture=named(1)
                fixture['raw_bottom_xy']=[4,4]
                a,c,regions,features,edits=build(fixture)
                pixel_put(regions,2,2,color)
                reasons=review((a,c,regions,features,edits))['reason_counts']
                self.assertIn('REGION_BOUNDARY_OR_MARKER_SUPPORT',reasons)
                self.assertEqual('PROTECTED_AUTHORED_SUPPORT' in reasons,color in (guard.TOWN,guard.PORT))
        a,c,regions,features,edits=build(named(1))
        pixel_put(features,2,2,b'\x00\x00\xff')
        self.assertIn('PROTECTED_AUTHORED_SUPPORT',review((a,c,regions,features,edits))['reason_counts'])

    def test_adjacent_batch_uses_candidate_values_at_both_endpoints(self):
        a,c,regions,features,edits=build(named(1))
        x,y=6,5
        index=NW*y+x
        offset=8+4*index
        a[offset:offset+4]=struct.pack('<f',30)
        c[offset:offset+4]=struct.pack('<f',25)
        edits[index]=(bytes(a[offset:offset+4]),bytes(c[offset:offset+4]),False)
        result=review((a,c,regions,features,edits))
        self.assertEqual(result['changed_words'],2)
        self.assertIn('EDGE_STEP_INCREASE',result['reason_counts'])

    def test_uniform_area_drop_caught_without_new_edge_steps(self):
        a,c,regions,features,_=build(named(0))
        edits={}
        for y in (4,5,6):
            for x in (4,5,6):
                index=NW*y+x
                off=8+4*index
                c[off:off+4]=struct.pack('<f',19)
                edits[index]=(bytes(a[off:off+4]),bytes(c[off:off+4]),False)
        result=review((a,c,regions,features,edits),{'middle':(5,5)})
        self.assertEqual(result['watch']['middle']['max_edge_step_increase_exact'],'0')
        self.assertIn('BELOW_BASELINE_STENCIL_MIN',result['watch']['middle']['reasons'])
        self.assertEqual(result['status'],'REJECT')

    def test_undeclared_stale_and_bitwise_changes(self):
        a,c,regions,features,edits=build(named(2))
        result=review((a,c,regions,features,{}))
        self.assertEqual(result['reason_counts'],{'UNDECLARED_WORD_CHANGE':1,'UNAPPROVED_SIGN_FLIP':1})
        index=next(iter(edits))
        edits[index]=(bytes(4),edits[index][1],False)
        self.assertIn('DECLARED_WORD_MISMATCH',review((a,c,regions,features,edits))['reason_counts'])
        a,c,regions,features,_=build(named(0))
        a[8:12]=bytes(4)
        c[8:12]=b'\0\0\0\x80'
        self.assertEqual(review((a,c,regions,features,{}))['reason_counts'],{'UNDECLARED_WORD_CHANGE':1})

    def test_nonfinite_frame_and_edge_refusals(self):
        a,c,regions,features,_=build(named(0))
        idx=5*NW+5
        off=8+4*idx
        c[off:off+4]=struct.pack('<f',float('nan'))
        self.assertIn('NONFINITE_HEIGHT',review((a,c,regions,features,{}))['reason_counts'])
        edits={idx:(bytes(a[off:off+4]),bytes(c[off:off+4]),False)}
        self.assertIn('NONFINITE_HEIGHT',review((a,c,regions,features,edits))['reason_counts'])
        with self.assertRaisesRegex(ValueError,'invalid HGT frame'):
            review((a,c[:-1],regions,features,{}))
        with self.assertRaisesRegex(ValueError,'invalid raw BGR24'):
            review((a,c,regions,features[:17],{}))
        fixture=named(1)
        fixture['raw_bottom_xy']=[0,1]
        self.assertIn('INCOMPLETE_EIGHT_NEIGHBORHOOD',review(build(fixture))['reason_counts'])

    def test_plan_rejects_duplicate_and_no_op_rows(self):
        plan=guard.known_plan('C')
        self.assertEqual(guard.parse_plan(plan,(6801,3081))[0],guard.C_PIN)
        plan['edits']*=2
        with self.assertRaisesRegex(ValueError,'duplicate edit'):
            guard.parse_plan(plan,(6801,3081))
        plan['edits']=plan['edits'][:1]
        plan['edits'][0]['after_hex']=plan['edits'][0]['before_hex']
        with self.assertRaisesRegex(ValueError,'byte-identical'):
            guard.parse_plan(plan,(6801,3081))
        with self.assertRaisesRegex(ValueError,'duplicate JSON'):
            guard.reject_duplicate_keys([('a',0),('a',1)])

    def test_local_cli_stdout_status_and_input_conservation(self):
        from contextlib import redirect_stdout
        from io import StringIO

        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            a,c,r,f,_=build(named(1))
            blobs={'a-hgt':a,'candidate-hgt':c,'regions':r,'features':f}
            argv=['guard.py']
            for name,body in blobs.items():
                path=folder/name
                path.write_bytes(body)
                argv.extend(('--'+name,str(path)))
            hashes={name:hashlib.sha256(body).hexdigest() for name,body in blobs.items()}
            plan={'schema':'dlva-height-batch-plan/1','candidate_sha256':hashes['candidate-hgt'],
                  'edits':[{'raw_bottom_xy':[5,5],'before_hex':'0000f041','after_hex':'0000a041',
                            'allow_sign_change':False}]}
            plan_path=folder/'plan.json'
            plan_path.write_text(json.dumps(plan),encoding='utf-8')
            plan_sha=hashlib.sha256(plan_path.read_bytes()).hexdigest()
            argv.extend(('--plan',str(plan_path),'--plan-sha256',plan_sha))
            fields={'WORLD_TILES':(W,H),'A_PIN':hashes['a-hgt'],'REGIONS_PIN':hashes['regions'],
                    'FEATURES_PIN':hashes['features'],'WATCH':{}}
            with patch.multiple(guard,**fields), patch('sys.argv',argv):
                first,second=StringIO(),StringIO()
                for capture in (first,second):
                    with redirect_stdout(capture):
                        self.assertEqual(guard.main(),0)
                self.assertEqual(first.getvalue(),second.getvalue())
                self.assertEqual(json.loads(first.getvalue())['status'],'PASS')
            with patch('sys.argv',argv[:-1]+['0'*64]), redirect_stdout(StringIO()) as stdout:
                self.assertEqual(guard.main(),2)
                self.assertEqual(json.loads(stdout.getvalue())['status'],'HOLD')
            for name,body in blobs.items():
                self.assertEqual((folder/name).read_bytes(),body)


if __name__ == '__main__':
    unittest.main()
