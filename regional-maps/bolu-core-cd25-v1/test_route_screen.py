"""Synthetic guard cases for the route blindspot; not real-map evidence."""
import unittest
import numpy as np
from audit_region_routes import crossing_owners,route_info,source_crossing_route


class RouteMaskGuards(unittest.TestCase):
    def test_connected_colors_do_not_override_terrain_blockage(self):
        region=np.ones((3,5),dtype=bool)
        terrain=region.copy();terrain[:,2]=False
        result=route_info(region,terrain,(1,0),(1,4))
        self.assertTrue(result['color_route'])
        self.assertFalse(result['dry_terrain_mask_route'])

    def test_blocked_endpoint_is_not_a_route(self):
        region=np.ones((3,3),dtype=bool)
        terrain=region.copy();terrain[1,1]=False
        self.assertFalse(route_info(region,terrain,(1,1),(1,2))['dry_terrain_mask_route'])

    def test_wet_bridge_needs_single_region_on_both_banks(self):
        labels=np.ones((3,5),dtype=np.uint16);labels[:,2]=0
        green=np.zeros((3,5),dtype=bool);green[1,2]=True
        allowed,ambiguous=crossing_owners(labels,green,green)
        self.assertEqual(set(allowed),{1});self.assertEqual(ambiguous,[])
        labels[:,3:]=2
        allowed,ambiguous=crossing_owners(labels,green,green)
        self.assertEqual(allowed,{})
        self.assertEqual(ambiguous[0]['touching_region_indices'],[1,2])

    def test_diagonal_touch_does_not_establish_a_bank(self):
        labels=np.zeros((3,3),dtype=np.uint16);labels[0,0]=1
        green=np.zeros((3,3),dtype=bool);green[1,1]=True
        allowed,ambiguous=crossing_owners(labels,green,green)
        self.assertEqual(allowed,{})
        self.assertEqual(ambiguous[0]['touching_region_indices'],[])

    def test_shared_wet_crossing_can_link_same_region_banks(self):
        region=np.zeros((3,5),dtype=bool);region[1,:2]=True;region[1,3:]=True
        dry=region.copy();wet=np.zeros_like(region);wet[1,2]=True
        self.assertFalse(route_info(region,dry,(1,0),(1,4))['dry_terrain_mask_route'])
        self.assertTrue(source_crossing_route(region,dry,wet,(1,0),(1,4)))

    def test_source_crossing_profile_cannot_cross_another_colored_region(self):
        region=np.zeros((3,6),dtype=bool);region[1,:2]=True;region[1,4:]=True
        dry=np.ones_like(region);wet=np.zeros_like(region);wet[1,2]=True
        # Column 3 is another region's dry colored land, never an allowed bridge.
        self.assertFalse(source_crossing_route(region,dry,wet,(1,0),(1,5)))


if __name__=='__main__':unittest.main(verbosity=2)
