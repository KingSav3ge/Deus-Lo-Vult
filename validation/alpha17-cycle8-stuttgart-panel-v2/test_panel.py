from fractions import Fraction
import hashlib
from pathlib import Path
import struct
import tempfile
import unittest

from panel import choose, read_pinned, replay, require_one_word, stats, verify_reported


def words(values):
    return tuple(struct.pack('<f', val) for val in values)


class PanelTests(unittest.TestCase):
    def test_exact_stuttgart_probe_predictions(self):
        neighbour, = struct.unpack('<f', bytes.fromhex('b671f243'))
        a = stats(words([neighbour]*4+[522.1875]+[neighbour]*4))
        c = stats(words([neighbour]*9))
        self.assertEqual(tuple(v_a-v_c for v_a,v_c in zip(a,c)),
                         (Fraction('37.29913330078125'), Fraction('4.14434814453125'), 0))

    def test_lower_nonuniform_cancelling_fit_keeps_original_ranking(self):
        stencil = tuple(bytes.fromhex(word) for word in (
            'db7eba43', '92d8a743', '92d8a743',
            '92d8a743', '92d8a743', '92d8a743',
            '49329543', '92d8a743', '92d8a743',
        ))
        self.assertEqual(len(set(stencil)), 3)
        self.assertEqual(stats(stencil), (Fraction(5499977, 16384),) * 3)
        pool = [
            (2496, 1088, stats(words([372.991058349609375] * 9))),
            (2494, 1090, stats(stencil)),
            (2487, 1080, stats(words([596.78570556640625] * 9))),
            (2501, 1083, (447, 476, 484)),
            (2493, 1082, (559, 526, 531)),
        ]
        chosen = choose(pool, Fraction('522.1875'), Fraction('484.88836669921875'))
        self.assertEqual(chosen['flat_low'][:2], (2494, 1090))
        self.assertEqual(chosen['held_low'][:2], (2501, 1083))
        self.assertEqual(chosen['held_high'][:2], (2493, 1082))

    def test_corners_and_mean_ignore_or_dilute_centre(self):
        s = stats(words((1,30,1,30,100,30,1,30,1)))
        self.assertEqual(s, (100,Fraction(224,9),1))
        for invalid in (0, -1, float('nan'), float('inf')):
            self.assertIsNone(stats(words([1]*8+[invalid])))

    def test_site_ranking_uses_raw_open_brackets_and_y_then_x(self):
        def row(x,y,c,m=None):
            return x,y,(c,c if m is None else m,c if m is None else c+1)

        pool = [row(2,5,100), row(4,4,100), row(3,4,100),
                row(12,6,900), row(13,4,900),
                row(4,5,300,320), row(5,4,310,340), row(2,4,320,350),
                row(14,5,700,660), row(15,4,710,670), row(12,4,720,680),
                row(9,9,400,600), row(8,9,500,600),
                row(9,8,100,400), row(8,8,900,400)]
        result = choose(pool,500,400)
        self.assertEqual({role:row[:2] for role,row in result.items()}, {
            'flat_low':(3,4), 'flat_high':(13,4), 'held_low':(2,4), 'held_high':(12,4)})
        # A physical pool has unique coordinates. Reordering must never change ranking.
        self.assertEqual(choose(list(reversed(pool)),500,400), result)

    def test_empty_bracket_and_nondiscriminating_holdout_holds(self):
        fits = [(1,1,(10,10,10)), (9,9,(90,90,90))]
        with self.assertRaisesRegex(ValueError,'empty open'):
            choose(fits+[(2,2,(40,41,39)),(5,5,(60,70,60))],60,40)
        with self.assertRaisesRegex(ValueError,'does not discriminate'):
            choose(fits+[(2,2,(30,30,30)),(5,5,(70,71,72))],60,40)

    def test_missing_flat_or_bracket_hold(self):
        with self.assertRaisesRegex(ValueError,'no estimator-invariant'):
            choose([(0,0,(10,11,12))],60,40)
        with self.assertRaisesRegex(ValueError,'do not bracket'):
            choose([(0,0,(40,40,40)),(1,1,(90,90,90))],60,40)

    def test_exact_word_transition_and_extraneous_deltas(self):
        a = b'abcAAAAfed'
        c = b'abcBBBBfed'
        op = {'offset':3,'before_hex':'41414141','after_hex':'42424242'}
        require_one_word(a,c,op)
        for invalid in (a, b'xbcBBBBfed', b'abcBBBBfex', c+b'x'):
            with self.assertRaisesRegex(ValueError,'outside the exact probe word'):
                require_one_word(a,invalid,op)

    def test_reported_rounding_is_secondary_and_deterministic(self):
        self.assertTrue(verify_reported(Fraction(372.991058349609375),'372.9910583496094'))
        self.assertTrue(verify_reported(Fraction(596.78570556640625),'596.7857055664062'))
        self.assertFalse(verify_reported(Fraction(596.75),'596.7857055664062'))

    def test_synthetic_full_replay_reports_source_only(self):
        tile_width = 13
        high_width = 27
        height = bytearray(struct.pack('<II', high_width, high_width)
                           + struct.pack('<f', 450) * (high_width ** 2))

        def offset(u, v):
            return 8 + 4 * (high_width * v + u)

        def stamp(x, y, centre, neighbours):
            u, v = 2*x+1, 2*y+1
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    value = neighbours if dx or dy else centre
                    struct.pack_into('<f', height, offset(u+dx, v+dy), value)

        stamp(6, 6, 520, 480)
        stamp(7, 6, 480, 480)
        stamp(3, 4, 300, 300)
        stamp(9, 8, 700, 700)
        stamp(3, 8, 360, 600)
        stamp(9, 4, 660, 330)
        variant = height.copy()
        probe_offset = offset(13, 13)
        struct.pack_into('<f', variant, probe_offset, 480)

        def report(x, y, centre, mean9, corners):
            u, v = 2*x+1, 2*y+1
            return {'tile_bottom_xy':[x,y], 'hgt_bottom_xy':[u,v],
                    'hgt_center_offset':offset(u,v),
                    'reported_A_stats_decimal':dict(centre=centre,mean9=mean9,corners=corners)}

        tga_header = bytes([0,0,2])+bytes(9)+struct.pack('<HHBB',tile_width,tile_width,24,0)
        manifest = {
            'selection': {
                'logical_grid':[tile_width]*2,'high_grid':[high_width]*2, 'centre_tile':[6,6],
                'radius_inclusive':4,'excluded_chebyshev_distance_lt':2,
                'feature_rgb':[0,0,0],'regional_rgb':[102,48,116],
                'reported_eligible':72,'adjacent_negative_tile':[7,6],
            },
            'local_readback':{'empty_feature_halos_outside_exclusion':72},
            'probe': {
                'offset':probe_offset,'before_hex':struct.pack('<f',520).hex(),
                'after_hex':struct.pack('<f',480).hex(),
                'expected_source_drop_A_minus_C':{'centre':'40','mean9':'40/9','corners':'0'},
            },
            'reported_points': {
                'flat_low':report(3,4,'300','300','300'),
                'flat_high':report(9,8,'700','700','700'),
                'held_low':report(3,8,'360','573.3333333333','600'),
                'held_high':report(9,4,'660','366.6666666667','330'),
                'adjacent_negative':report(7,6,'480','480','480'),
            }
        }
        bodies = {'A_hgt':bytes(height),'C_hgt':bytes(variant),
                  'common_regions_tga':tga_header+bytes([116,48,102])*tile_width**2,
                  'common_features_tga':tga_header+bytes(3*tile_width**2)}
        result = replay(manifest,bodies)
        self.assertEqual(result['eligible'],72)
        self.assertEqual(result['probe_drops_in_encoded_units']['mean9'],'40/9')
        self.assertEqual((result['registration'],result['native']),('HELD','NOT_RUN'))

    def test_input_reader_refuses_length_or_hash_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'test.hgt'
            data = b'synthetic'
            p.write_bytes(data)
            pin = {'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
            self.assertEqual(read_pinned(p,pin),data)
            for tampered in (data+b'.', b'x'+data[1:]):
                p.write_bytes(tampered)
                with self.assertRaisesRegex(ValueError,'size or SHA-256'):
                    read_pinned(p,pin)


if __name__ == '__main__':
    unittest.main()
