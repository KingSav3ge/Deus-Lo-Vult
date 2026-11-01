"""Source arithmetic/provenance guard cases; no native/game qualification."""
import copy
import json
from pathlib import Path
import struct
import unittest

import numpy as np
from PIL import Image
from pyproj import Proj

from diagnose import TerrainTiles,bilinear,decode_terrarium,distances,geometry_path,reference_samples,validate_official

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


class DiagnosticGuards(unittest.TestCase):
    def test_terrarium_carry_is_decoded_before_interpolation(self):
        pixels=np.array([[[128,255,255],[129,0,0]],[[128,255,255],[129,0,0]]],dtype=np.uint8)
        heights=decode_terrarium(pixels)
        exact=float(bilinear(heights,np.array([.5]),np.array([.5]))[0])
        self.assertEqual(exact,255.998046875)
        rounded_rgb=np.rint(pixels.mean(axis=(0,1))).astype(np.uint8)
        self.assertNotEqual(float(decode_terrarium(rounded_rgb)),exact)

    def test_XYZ_shared_tile_pixel_centres_have_no_half_pixel_shift(self):
        terrain=TerrainTiles.__new__(TerrainTiles);terrain.tiles={}
        for tx in [0,1]:
            for ty in [0,1]:terrain.tiles[(1,tx,ty)]=np.tile(np.arange(256)+256*tx+.5,(256,1))
        self.assertEqual(float(terrain.sample(np.array([0.]),np.array([0.]),1)[0]),256.0)

    def test_real_pinned_raw_tiles_reproduce_the_higher_node_cache(self):
        spec=json.loads((ROOT/'regional-maps/old-world-physical-v1/inputs/sources.json').read_text(encoding='utf-8'))
        tiles=TerrainTiles(ROOT,spec)
        c=json.loads((ROOT/'regional-maps/old-world-physical-v1/inputs/projection.json').read_text(encoding='utf-8'))
        x,y=c['projected_top_left_edge'];step=c['metres_per_projected_pixel']
        lon,lat=Proj(c['proj_string'])(x+5949*step/2,y-1387*step/2,inverse=True)
        with np.load(ROOT/'regional-maps/old-world-physical-v1/inputs/alps-dem.npz',allow_pickle=False) as z:
            x0,y0,_,_=map(int,z['box'])
            for zoom in [5,7,8]:self.assertAlmostEqual(float(tiles.sample(np.array([lon]),np.array([lat]),zoom)[0]),
                                                     float(z['z'+str(zoom)][1387-y0,5949-x0]),delta=.001)

    def test_profile_shortcut_cannot_hide_two_reference_coverage_losses(self):
        a=np.array(Image.open(ROOT/'data/world/maps/base/map_features.tga').convert('RGB'))
        before=geometry_path(a);a[693,2974]=0;a[694,2975]=[0,0,255];after=geometry_path(a)
        for name,path,wanted in [('Swiss','increments/F03-two-reference-rhone/inputs/projected-reference.npz',8),
                                 ('NaturalEarth','inputs/projected-reference.npz',22)]:
            with np.load(ROOT/'regional-maps/old-world-feature-v1'/path,allow_pickle=False) as z:ref=z['region_centre_microtiles']
            if ref.ndim==2:ref=np.stack([ref[:-1],ref[1:]],axis=1)
            points=reference_samples(ref);old=distances(points,before);new=distances(points,after)
            self.assertEqual(sum(b>a for a,b in zip(old,new)),wanted,name)

    def test_official_height_claim_must_match_raw_response(self):
        original=json.loads((HERE/'inputs/official-height-samples.json').read_text(encoding='utf-8'))
        validate_official(original)
        bad=copy.deepcopy(original);bad['measurements'][1]['height_m']=783.28125
        with self.assertRaisesRegex(ValueError,'Official response receipt mismatch'):validate_official(bad)


if __name__=='__main__':unittest.main(verbosity=2)
