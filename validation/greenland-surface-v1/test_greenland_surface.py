"""Portable numerical and real candidate guards; no symlinks or downloads.

Optional DLVA_GREENLAND_BASELINE selects a separately qualified accepted copy.
Otherwise reconstruct one from the exact three-file rollback ledger. Mutated
native files and JSON are always independent copies; immutable inputs may use
hardlinks with copy2 fallback. Failed fixtures remain in the printed temp path.
"""
import ast
import hashlib
import os
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import greenland_surface as g
import build_greenland_surface as producer
import verify_greenland_surface as consumer

PACKET=ROOT/g.FOLDER
EVIDENCE=PACKET/'evidence'


class Numerical(unittest.TestCase):
    def test_pixel_area_half_cell_and_analytic_plane(self):
        lon=np.array([-44.99791666666667,-42.125]);lat=np.array([74.99791666666667,72.125])
        z=g.bilinear(lon,lat,lambda x,y: x+10*y,float64=True)
        expected=(lon+180)*240-.5+10*((90-lat)*240-.5)
        np.testing.assert_allclose(z,expected,rtol=0,atol=1e-9)

    def test_actual_tile_boundary_uses_four_distinct_neighbours(self):
        touched=[]
        def pixel(x,y):
            touched.extend(zip(x.tolist(),y.tolist()))
            return x+100*y
        z=g.bilinear(np.array([-45.]),np.array([75.]),pixel,float64=True)
        self.assertEqual(set(touched),{(32399,3599),(32400,3599),(32399,3600),(32400,3600)})
        self.assertEqual(float(z[0]),32399.5+100*3599.5)

    def test_nodata_is_rejected_but_valid_negative_is_not(self):
        with self.assertRaisesRegex(ValueError,'NoData'):
            g.bilinear(np.array([-42.]),np.array([72.]),lambda x,y: np.full(x.shape,-99999))
        self.assertEqual(float(g.bilinear(np.array([-42.]),np.array([72.]),lambda x,y: np.full(x.shape,-800))[0]),-800.)

    def test_majority_boundary_and_no_positive_support(self):
        values=np.full((4,64),-100.)
        values[0,:31]=200;values[1,:32]=300;values[2,:]=400
        mean,count=g.positive_support(values)
        np.testing.assert_array_equal(count,[31,32,64,0]);np.testing.assert_array_equal(mean,[200,300,400,0])
        old=np.array([700,800,900,1000],dtype='float32')
        np.testing.assert_array_equal(np.where(count>=32,mean,old),[700,300,400,1000])

    def test_global_quantizer_roundtrip_and_land_clamp(self):
        grey=np.arange(1,256,dtype='u1');metres=(grey.astype(float)*(9511.272/255)).astype('float32')
        np.testing.assert_array_equal(g.quantize(metres),grey)
        np.testing.assert_array_equal(g.quantize([-800,0,10000]),[1,1,255])

    def test_hgt_header_offset_and_north_south_rows_against_raw_bytes(self):
        p=ROOT/g.NATIVE/'map_heights.hgt';a=g.hgt(p)
        with p.open('rb') as f:
            self.assertEqual(struct.unpack('<II',f.read(8)),(8161,4081))
            for x,y in [(0,0),(100,4080),(4221,408),(4560,406)]:
                f.seek(8+4*((4080-y)*8161+x));self.assertEqual(struct.unpack('<I',f.read(4))[0],int(a[y,x].view('<u4')))

    def test_roughness_context_three_cells_is_sufficient(self):
        rng=np.random.default_rng(651);land=rng.random((25,27))>.2;z=rng.uniform(0,2000,land.shape).astype('float32')
        full=g.roughness(land,np.ones(land.shape,bool),z.ravel())
        # The eight-cell crop leaves three complete support cells around the
        # one-cell target. No replacement by HGT or region-colour noise.
        local=g.roughness(land[8:17,9:18],np.ones((9,9),bool),z[8:17,9:18].ravel())
        np.testing.assert_array_equal(full[24:26,26:28],local[8:10,8:10])

    def test_owned_text_reads_and_writes_declare_utf8(self):
        for name in ['greenland_surface.py','build_greenland_surface.py','verify_greenland_surface.py']:
            tree=ast.parse((ROOT/'tools'/name).read_text(encoding='utf-8'))
            for node in ast.walk(tree):
                if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr in {'read_text','write_text'}:
                    self.assertTrue(any(k.arg=='encoding' for k in node.keywords),(name,node.lineno))
        directory=Path(tempfile.mkdtemp(prefix='dlva-greenland-utf8-'));p=directory/'unicode.json'
        g.write(p,{'label':'Grønland'});original=Path.read_text
        def cp1252_default(path,*args,**kwargs):
            kwargs.setdefault('encoding','cp1252')
            return original(path,*args,**kwargs)
        with patch.object(Path,'read_text',cp1252_default):
            self.assertEqual(g.read(p),{'label':'Grønland'})

    def test_output_collision_rejected_before_any_source_write(self):
        with self.assertRaisesRegex(ValueError,'NEW'):
            producer.build(ROOT,PACKET,ROOT)


def immutable_copy(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    try:os.link(src,dst)
    except OSError:shutil.copy2(src,dst)


class Candidate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work=Path(tempfile.mkdtemp(prefix='dlva-greenland-regression-'))
        print('Preserved regression workspace:',cls.work,flush=True)
        cls.arrays={n:np.load(EVIDENCE/(n+'.npy'),allow_pickle=False) for n in consumer.ARRAYS}
        cls.mask=g.scope(ROOT)
        selected=os.environ.get('DLVA_GREENLAND_BASELINE')
        cls.baseline=Path(selected) if selected else cls.work/'accepted-baseline'
        bindings=g.read(PACKET/'RECIPE.json')['bindings']
        if not selected:
            for rel in g.read(PACKET/'BASELINE-CURRENT-BUILD.json')['native_data']:
                dst=cls.baseline/'data'/rel;dst.parent.mkdir(parents=True,exist_ok=True)
                if rel in {'world/maps/base/'+n for n in g.NAMES}:
                    dst.write_bytes(consumer.restored_bytes(ROOT,Path(rel).name,cls.arrays,cls.mask))
                else:immutable_copy(ROOT/'data'/rel,dst)
            for rel in bindings:
                dst=cls.baseline/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/rel,dst)
        g.baseline(cls.baseline,PACKET)
        cls.fixture=cls.work/'candidate'
        for rel in g.read(PACKET/'BASELINE-CURRENT-BUILD.json')['native_data']:
            dst=cls.fixture/'data'/rel;dst.parent.mkdir(parents=True,exist_ok=True)
            if rel in {'world/maps/base/'+n for n in g.NAMES}:shutil.copy2(ROOT/'data'/rel,dst)
            else:immutable_copy(cls.baseline/'data'/rel,dst)
        for rel in bindings:
            dst=cls.fixture/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/rel,dst)
        cls.ev=cls.work/'evidence';shutil.copytree(EVIDENCE,cls.ev)
        cls.original_native={n:g.identity(ROOT/g.NATIVE/n) for n in g.NAMES}

    @classmethod
    def tearDownClass(cls):
        # Tests never mutate a hardlinked file or the supplied source.
        g.baseline(cls.baseline,PACKET)
        for n,v in cls.original_native.items():
            if g.identity(ROOT/g.NATIVE/n)!=v:raise AssertionError('Original source bytes modified: '+n)

    def setUp(self):
        for n in g.NAMES:shutil.copy2(ROOT/g.NATIVE/n,self.fixture/g.NATIVE/n)
        for name in ['BUILD-REPORT.json','PLATFORMS.json']:
            shutil.copy2(EVIDENCE/name,self.ev/name)

    def reseal_output_hash(self,name):
        report=g.read(self.ev/'BUILD-REPORT.json');report['outputs'][name]=g.identity(self.fixture/g.NATIVE/name)
        g.write(self.ev/'BUILD-REPORT.json',report)

    def test_mainland_and_readonly_context_are_distinct(self):
        self.assertEqual(int(self.mask['region'].sum()),131917)
        self.assertEqual(int(self.mask['nodes'].sum()),523818)
        self.assertEqual(int(self.mask['support'].sum()),132074)
        np.testing.assert_array_equal(self.arrays['mainland-mask'],self.mask['region'])

    def test_land_normalized_shared_nodes_do_not_mix_sea_zero(self):
        values=np.full(int(self.mask['support'].sum()),100,dtype='float32')
        np.testing.assert_array_equal(g.node_field(self.mask,values),100)

    def test_town_fallback_only_existing_positive_stencils(self):
        values=np.full(523818,-100,dtype='float32')
        after,report=g.platforms(self.baseline,PACKET,self.mask,values)
        changed=after!=values
        self.assertEqual(int(changed.sum()),262);self.assertEqual(len(report['towns']),31)
        np.testing.assert_array_equal(after[changed],np.float32(9511.272/255))

    def test_outside_height_mask_rejected_even_with_resealed_hash(self):
        p=self.fixture/g.NATIVE/'map_heights.tga';a=g.tga(p,mode='r+');a[1300,6000]=[80,80,80];a.flush();del a
        h=g.hgt(self.fixture/g.NATIVE/'map_heights.hgt',mode='r+');h[1300,6000]=np.float32(80*9511.272/255);h.flush();del h
        self.reseal_output_hash('map_heights.tga');self.reseal_output_hash('map_heights.hgt')
        with self.assertRaisesRegex(ValueError,'full_frame_outside_height_mask_zero'):
            consumer.verify(self.baseline,self.fixture,PACKET,self.ev,raw_reference=False)

    def test_context_island_roughness_write_rejected_with_resealed_hash(self):
        cb=self.mask['context_box'];s=self.mask['support'];main=self.mask['mainland'][cb[1]:cb[3],cb[0]:cb[2]]
        y,x=np.argwhere(s&~main)[0];x=2*(x+cb[0]);y=2*(y+cb[1])
        a=g.tga(self.fixture/g.NATIVE/'map_roughness.tga',mode='r+');value=(int(a[y,x,0])+1)%48;a[y,x]=value;a.flush();del a
        self.reseal_output_hash('map_roughness.tga')
        with self.assertRaisesRegex(ValueError,'full_frame_outside_roughness_mask_zero'):
            consumer.verify(self.baseline,self.fixture,PACKET,self.ev,raw_reference=False)

    def test_resealed_report_scalar_is_recomputed(self):
        report=g.read(self.ev/'BUILD-REPORT.json');report['after_height_metres']['median']+=50;g.write(self.ev/'BUILD-REPORT.json',report)
        with self.assertRaisesRegex(ValueError,'reported_statistics_recomputed_after_height_metres'):
            consumer.verify(self.baseline,self.fixture,PACKET,self.ev,raw_reference=False)

    def test_platform_report_cannot_waive_median_rule(self):
        report=g.read(self.ev/'PLATFORMS.json');report['groups'][0]['height_metres']+=37.299;g.write(self.ev/'PLATFORMS.json',report)
        with self.assertRaisesRegex(ValueError,'every_platform_report_field_recomputed'):
            consumer.verify(self.baseline,self.fixture,PACKET,self.ev,raw_reference=False)

    def test_cold_build_native_byte_identity_and_numeric_evidence(self):
        output=self.work/'cold';report=producer.build(self.baseline,PACKET,output)
        self.assertEqual(report['outputs'],g.read(EVIDENCE/'BUILD-REPORT.json')['outputs'])
        for name in consumer.ARRAYS:
            before=np.load(EVIDENCE/(name+'.npy'),allow_pickle=False);after=np.load(output/'evidence'/(name+'.npy'),allow_pickle=False)
            if np.issubdtype(before.dtype,np.floating):np.testing.assert_allclose(after,before,rtol=0,atol=1e-5)
            else:np.testing.assert_array_equal(after,before)


if __name__=='__main__':unittest.main()
