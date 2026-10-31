"""Independent Terrarium scalar replay: pixel centres, tile edges and pinned bytes."""
import hashlib
import io
from pathlib import Path
import sys
import tempfile
import unittest

from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from replay_terrain_point import decode_pixel, sample_point, fetch_tile


class TerrainPointReplayTests(unittest.TestCase):
    def test_signed_fractional_decoding(self):
        self.assertEqual(decode_pixel([127, 255, 128]), -.5)
        self.assertEqual(decode_pixel([142, 220, 0]), 3804)

    def test_four_tile_corner_interpolation(self):
        calls = []
        def pixel(x, y):
            calls.append((x, y))
            height = {(255,255): 0, (256,255): 100, (255,256): 200, (256,256): 300}[x,y]
            return ((height+32768)//256, (height+32768)%256, 0)
        r = sample_point(0, 0, 1, pixel)
        self.assertEqual(r['sample_float32'], 150)
        self.assertEqual([c['weight'] for c in r['corners']], [.25]*4)
        self.assertEqual([c['tile_xy'] for c in r['corners']], [[0,0],[1,0],[0,1],[1,1]])
        self.assertEqual(len(calls), 4)

    def test_pixel_centre_has_zero_horizontal_neighbour_weight(self):
        # At zoom0, world pixel centre127.5 is longitude -0.703125.
        r = sample_point(-.703125, 0, 0, lambda x,y: (128, 10, 0))
        self.assertEqual(r['sample_float32'], 10)
        self.assertEqual([c['weight'] for c in r['corners']], [.5, 0, .5, 0])

    def test_cached_tile_hash_and_unsafe_paths(self):
        with tempfile.TemporaryDirectory() as temporary:
            cache = Path(temporary);path = cache/'terrarium/0/0/0.png'
            path.parent.mkdir(parents=True)
            stream = io.BytesIO();Image.new('RGB', (256,256), (128,10,0)).save(stream,format='PNG')
            raw=stream.getvalue();path.write_bytes(raw)
            item={'path':'terrarium/0/0/0.png','url':'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/0/0/0.png',
                  'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
            self.assertEqual(fetch_tile(cache,item).shape,(256,256,3))
            with self.assertRaises(ValueError):fetch_tile(cache,dict(item,sha256='0'*64))
            with self.assertRaises(ValueError):fetch_tile(cache,dict(item,path='../escape.png'))
            with self.assertRaises(ValueError):fetch_tile(cache,dict(item,url='https://example.com/tile'))


if __name__=='__main__':unittest.main()
