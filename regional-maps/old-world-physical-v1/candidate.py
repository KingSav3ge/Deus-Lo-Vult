"""Build and audit an isolated Alpine physical-map candidate; never install it.

The published data tree, combined manifests and chained map proofs stay intact.
Only height TGA/HGT and land roughness differ in the external candidate.
"""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import re
import shutil
import struct
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = Path('data/world/maps/base')
CHANGED = ('map_heights.tga', 'map_heights.hgt', 'map_roughness.tga')
MEASUREMENT_ABSOLUTE_TOLERANCE_METRES = 1e-9
MEASUREMENT_RELATIVE_TOLERANCE = 1e-12


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def dump(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n')


def rgb(path):
    with Image.open(path) as image:
        if image.mode != 'RGB':
            raise ValueError(f'Expected RGB: {path}')
        return np.array(image)


def tga_bytes(array):
    output = io.BytesIO()
    Image.fromarray(array).save(output, format='TGA', compression=None)
    return output.getvalue()


def metadata(source):
    receipt = json.loads((HERE / 'inputs/sources.json').read_text())
    if sha(source / 'CURRENT-BUILD.json') != receipt['baseline_build_sha256']:
        raise ValueError('Source is not the pinned 6142260 edition; use an isolated exact baseline')
    build = json.loads((source / 'CURRENT-BUILD.json').read_text())
    for name, expected in build['native_data'].items():
        path = source / 'data' / name
        if not path.is_file() or path.stat().st_size != expected['bytes'] or sha(path) != expected['sha256']:
            raise ValueError(f'Baseline native file changed or is an LFS pointer: {name}')
    if sha(HERE / 'inputs/alps-dem.npz') != receipt['sample_array_sha256']:
        raise ValueError('Reference arrays differ from the pinned acquisition')
    if sha(HERE / 'inputs/projection.json') != receipt['projection_sha256']:
        raise ValueError('Projection changed')
    return receipt, build


def coordinates(config, box):
    from pyproj import Proj
    x0, y0 = config['projected_top_left_edge']
    resolution = config['metres_per_projected_pixel']
    x1, y1, x2, y2 = box
    xx, yy = np.meshgrid(np.arange(x1, x2), np.arange(y1, y2))
    return Proj(config['proj_string'])(x0 + xx * resolution / 2,
                                      y0 - yy * resolution / 2, inverse=True)


def decode(rgb_array, minimum, maximum):
    land = (rgb_array[..., 0] > 0) & np.all(rgb_array == rgb_array[..., :1], axis=2)
    result = np.empty(land.shape, dtype='float32')
    result[land] = (rgb_array[..., 0][land].astype('float64') * (maximum / 255)).astype('float32')
    result[~land] = (minimum * (255 - rgb_array[..., 2][~land].astype('float64')) / 255).astype('float32')
    return result, land


def protection(regions, land, box):
    """Protect the same 3x3 physical-node platforms as the original builder."""
    x1, y1, x2, y2 = box
    protected = np.zeros(land.shape, dtype=bool)
    markers = np.all(regions == 0, axis=2) | np.all(regions == 255, axis=2)
    yy, xx = np.where(markers)
    for y, x in zip(yy, xx):
        left, top = max(0, 2*x-x1), max(0, 2*y-y1)
        right, bottom = min(x2-x1, 2*x+3-x1), min(y2-y1, 2*y+3-y1)
        if left < right and top < bottom:
            protected[top:bottom, left:right] = True
    return protected


def weights(lon, lat, land, protected, scope, apron):
    west, south, east, north = scope
    geographic = np.clip(np.minimum.reduce([
        (lon-west)/apron, (east-lon)/apron,
        (lat-south)/apron, (north-lat)/apron]), 0, 1)
    # Two existing land-node bands beside every coast/lake stay exact; two
    # more form a transition. Marker platforms stay exact with a 2-node apron.
    coast = np.clip((ndi.distance_transform_edt(land)-2)/2, 0, 1)
    marker = np.clip(ndi.distance_transform_edt(~protected)/2, 0, 1)
    return (geographic * np.minimum(coast, marker)).astype('float32')


def roughness(raw, land):
    z = np.maximum(raw, 0)
    high = ndi.maximum_filter(np.where(land, z, -np.inf), size=5, mode='nearest')
    low = ndi.minimum_filter(np.where(land, z, np.inf), size=5, mode='nearest')
    relief = np.where(land, np.maximum(0, high-low), 0).astype('float32')
    relief[~np.isfinite(relief)] = 0
    small = np.clip(relief/40, 0, 47).astype('float32')
    expanded = np.asarray(Image.fromarray(small).resize(
        (2*small.shape[1], 2*small.shape[0]), Image.Resampling.BILINEAR))
    result = np.clip(np.rint(expanded), 0, 47).astype('uint8')
    result[~np.repeat(np.repeat(land, 2, axis=0), 2, axis=1)] = 0
    return result


def metrics(before, after, reference, mask):
    def measure(values):
        difference = values[mask].astype('float64') - reference[mask]
        return {'mean_absolute_metres': float(np.mean(np.abs(difference))),
                'RMS_metres': float(np.sqrt(np.mean(difference**2))),
                'maximum_absolute_metres': float(np.max(np.abs(difference)))}
    return {'samples': int(mask.sum()), 'before': measure(before), 'after': measure(after)}


def measurements_agree(observed, recorded):
    """Compare scalar reports across numerical libraries; all raster tests stay exact.

    Reduction order can change the last floating-point bits of RMS/means. One
    nanometre absolute plus 1e-12 relative is far below float32 terrain precision
    and the 37.30 m game height quantum. Counts and report structure stay exact.
    """
    keys={'mean_absolute_metres','RMS_metres','maximum_absolute_metres'}
    if set(observed)!=set(recorded) or set(observed)!={'samples','before','after'}:
        return False
    if (type(observed['samples']) is not int or type(recorded['samples']) is not int
            or observed['samples']!=recorded['samples']):
        return False
    for phase in ('before','after'):
        if set(observed[phase])!=keys or set(recorded[phase])!=keys:
            return False
        for name in keys:
            a,b=observed[phase][name],recorded[phase][name]
            if (isinstance(a,bool) or isinstance(b,bool)
                    or not isinstance(a,(int,float)) or not isinstance(b,(int,float))
                    or not math.isfinite(a) or not math.isfinite(b)
                    or abs(a-b)>MEASUREMENT_ABSOLUTE_TOLERANCE_METRES
                        +MEASUREMENT_RELATIVE_TOLERANCE*max(abs(a),abs(b))):
                return False
    return True


def recipe(source):
    receipt, build = metadata(source)
    config = json.loads((HERE / 'inputs/projection.json').read_text())
    with np.load(HERE / 'inputs/alps-dem.npz', allow_pickle=False) as arrays:
        box = arrays['box'].tolist()
        coarse, fine, check = (arrays[key] for key in ('z5', 'z7', 'z8'))
    x1, y1, x2, y2 = box
    if (any(v % 2 for v in box) or coarse.shape != (y2-y1, x2-x1)
            or any(a.shape != coarse.shape or not np.isfinite(a).all() for a in (fine, check))):
        raise ValueError('Invalid sampling grid')
    full = rgb(source / BASE / 'map_heights.tga')
    before = full[y1:y2, x1:x2].copy()
    text = (source / BASE / 'descr_terrain.txt').read_text(encoding='utf-8-sig')
    minimum = float(re.search(r'min_sea_height\s+(-?[\d.]+)', text)[1])
    maximum = float(re.search(r'max_land_height\s+(-?[\d.]+)', text)[1])
    heights, land = decode(before, minimum, maximum)
    regions = rgb(source / BASE / 'map_regions.tga')
    protected = protection(regions, land, box)
    lon, lat = coordinates(config, box)
    weight = weights(lon, lat, land, protected,
                     receipt['geographic_scope_degrees'], receipt['geographic_apron_degrees'])
    if any(np.any(edge > 0) for edge in (weight[:8], weight[-8:], weight[:, :8], weight[:, -8:])):
        raise ValueError('Sampling window needs a larger zero-weight guard')
    raw = (coarse + weight * (fine-coarse)).astype('float32')
    grey = np.clip(np.rint(raw.astype('float64') * 255/maximum), 1, 255).astype('uint8')
    after = before.copy()
    selected = weight > 0
    after[selected] = grey[selected, None]
    encoded, new_land = decode(after, minimum, maximum)
    assert np.array_equal(land, new_land)
    assert np.array_equal(before[protected | ~land], after[protected | ~land])
    full[y1:y2, x1:x2] = after
    old_rough = rgb(source / BASE / 'map_roughness.tga')
    rough_before = old_rough[y1:y2, x1:x2].copy()
    model_before = roughness(coarse[1::2, 1::2], land[1::2, 1::2])
    model_after = roughness(raw[1::2, 1::2], land[1::2, 1::2])
    # Match the retained builder before applying the same rule to finer relief.
    if not np.array_equal(model_before[selected], rough_before[..., 0][selected]):
        raise ValueError('Baseline roughness does not match the pinned source/rule')
    rough_after = rough_before.copy()
    rough_after[selected] = model_after[selected, None]
    old_rough[y1:y2, x1:x2] = rough_after
    interior = (weight == 1) & land
    quality = metrics(heights, encoded, check, interior)
    if not quality['samples'] or quality['after']['mean_absolute_metres'] >= quality['before']['mean_absolute_metres'] * .5:
        raise ValueError('Finer source fails the held-out zoom-8 improvement gate')
    return dict(receipt=receipt, build=build, box=box, minimum=minimum, maximum=maximum,
                heights=full, roughness=old_rough, before=before, after=after,
                rough_before=rough_before, rough_after=rough_after, quality=quality,
                land=land, protected=protected, weight=weight, coarse=coarse, fine=fine,
                check=check, lon=lon, lat=lat)


def write_hgt_patch(source, target, rgb_patch, box, minimum, maximum):
    """Copy unchanged bytes, then patch south-to-north float32 row segments."""
    shutil.copyfile(source, target)
    values, _ = decode(rgb_patch, minimum, maximum)
    with target.open('r+b') as stream:
        width, height = struct.unpack('<II', stream.read(8))
        x1, y1, x2, y2 = box
        if not (width == 8161 and height == 4081 and x2-x1 == values.shape[1]):
            raise ValueError('HGT container or patch grid differs')
        for index, row in enumerate(values):
            stream.seek(8 + 4*((height-1-y1-index)*width+x1))
            stream.write(row.astype('<f4').tobytes())


def build_candidate(source, output, evidence):
    source, output, evidence = source.resolve(), output.resolve(), evidence.resolve()
    if output.exists() or output == source or source in output.parents:
        raise ValueError('Use a new external output directory; existing data is never overwritten')
    result = recipe(source)
    output.mkdir(parents=True)
    shutil.copytree(source / 'data', output / 'data')
    shutil.copytree(source / 'validation', output / 'validation')
    for name in ('CURRENT-BUILD.json', 'CURRENT-REGION-CROSSWALK.json',
                 'REGION-COUNT-CONTRACT.json', 'PHYSICAL-ACCESS-CONTRACT.json', 'map_regions.native.png'):
        shutil.copyfile(source / name, output / name)
    (output / BASE / 'map_heights.tga').write_bytes(tga_bytes(result['heights']))
    (output / BASE / 'map_roughness.tga').write_bytes(tga_bytes(result['roughness']))
    write_hgt_patch(source / BASE / 'map_heights.hgt', output / BASE / 'map_heights.hgt',
                    result['after'], result['box'], result['minimum'], result['maximum'])
    evidence.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(evidence / 'native-delta.npz', box=np.array(result['box']),
                        height_before=result['before'], height_after=result['after'],
                        roughness_before=result['rough_before'], roughness_after=result['rough_after'])
    maps = {}
    for name in CHANGED:
        maps[name] = {'before_sha256': sha(source / BASE / name),
                      'after_sha256': sha(output / BASE / name),
                      'bytes': (output / BASE / name).stat().st_size}
    manifest = {'status': 'UNPROMOTED_NATIVE_SOURCE_CANDIDATE',
                'baseline_commit': result['receipt']['baseline_commit'],
                'baseline_edition': result['receipt']['baseline_edition'],
                'baseline_build_sha256': result['receipt']['baseline_build_sha256'],
                'scope': 'Europe: Alpine elevation and land roughness only',
                'physical_node_box_half_open': result['box'], 'maps': maps,
                'native_delta_sha256': sha(evidence / 'native-delta.npz'),
                'source_receipt_sha256': sha(HERE / 'inputs/sources.json'),
                'height_RGB_pixels_changed': int(np.any(result['before'] != result['after'], axis=2).sum()),
                'roughness_RGB_pixels_changed': int(np.any(result['rough_before'] != result['rough_after'], axis=2).sum()),
                'held_out_zoom8': result['quality'],
                'published_tree_unchanged': True, 'native_runtime_tested': False,
                'combined_metadata': 'Baseline manifests are retained for identity, not rewritten to qualify this unintegrated candidate. Use candidate.py verify, not verify_current.py, on this candidate.',
                'cache_plan': 'After coordinated integration into a separately identified edition, use a separate test installation, preserve the control cache, rebuild from all matching layers, capture installed identity, and test editor/map compilation, movement/ports/crossings, campaign start, end turn and save/reload. No cache or installed file changed here.'}
    dump(evidence / 'CANDIDATE.json', manifest)
    dump(output / 'CANDIDATE.json', manifest)
    render(result, evidence)
    return manifest


def render(result, evidence):
    minimum, maximum = result['minimum'], result['maximum']
    before, land = decode(result['before'], minimum, maximum)
    after, _ = decode(result['after'], minimum, maximum)
    colours = np.array([[143,181,122], [180,197,134], [202,187,145],
                        [174,149,126], [174,169,160], [245,245,243]])
    stops = [0, 400, 1000, 2200, 3300, 4800]
    panels = []
    for title, heights in [('BEFORE - published source', before), ('AFTER - Alpine candidate', after)]:
        dy, dx = np.gradient(heights / (5146.083829366276/2))
        normals = np.stack([-dx*2, -dy*2, np.ones_like(dx)], axis=-1)
        normals /= np.linalg.norm(normals, axis=-1, keepdims=True)
        light = .65 + .4*np.clip(normals @ np.array([-.5, -.5, .70710678]), 0, 1)
        colour = np.stack([np.interp(heights, stops, colours[:, i]) for i in range(3)], axis=-1)
        colour *= light[..., None]
        colour[~land] = (44,95,139)
        im = Image.fromarray(np.clip(colour, 0, 255).astype('uint8')).resize((1260,560))
        canvas = Image.new('RGB', (1260,610), (244,243,238)); canvas.paste(im,(0,50))
        ImageDraw.Draw(canvas).text((18,15), title+' | same elevation colours and 2x hillshade', fill=(30,35,40))
        panels.append(canvas)
    panels[0].save(evidence / 'alps-before.png')
    panels[1].save(evidence / 'alps-after.png')
    comparison = Image.new('RGB',(1260,1220)); comparison.paste(panels[0]); comparison.paste(panels[1],(0,610))
    comparison.save(evidence / 'alps-comparison.png')
    delta = after-before
    scale = np.clip(np.abs(delta)/800,0,1)
    picture = np.full((*delta.shape,3),240.,dtype='float64')
    for sign, colour in [(delta>0,[191,55,46]),(delta<0,[41,102,181])]:
        picture[sign] = picture[sign]*(1-scale[sign,None]) + np.array(colour)*scale[sign,None]
    picture[~land] = (44,95,139)
    Image.fromarray(picture.astype('uint8')).resize((1260,560)).save(evidence/'alps-height-delta.png')


def verify(source, candidate, evidence):
    receipt, build = metadata(source)
    manifest = json.loads((evidence / 'CANDIDATE.json').read_text())
    checks = {}
    checks['baseline_and_input_receipts_pinned'] = (manifest['baseline_commit'] == receipt['baseline_commit']
        and manifest['baseline_build_sha256'] == receipt['baseline_build_sha256']
        and manifest['source_receipt_sha256'] == sha(HERE / 'inputs/sources.json'))
    checks['native_delta_hash_matches'] = sha(evidence / 'native-delta.npz') == manifest['native_delta_sha256']
    checks['declared_predecessor_hashes_match_published_manifest'] = all(
        row['before_sha256'] == build['native_data']['world/maps/base/'+name]['sha256']
        for name, row in manifest['maps'].items())
    actual = {p.relative_to(candidate/'data').as_posix(): {'bytes':p.stat().st_size,'sha256':sha(p)}
              for p in (candidate/'data').rglob('*') if p.is_file()}
    expected = dict(build['native_data'])
    for name, row in manifest['maps'].items():
        expected['world/maps/base/'+name] = {'bytes':row['bytes'],'sha256':row['after_sha256']}
    checks['exactly_three_declared_native_files_changed'] = (
        actual == expected and set(manifest['maps']) == set(CHANGED)
        and {name for name in actual if actual[name] != build['native_data'].get(name)}
        == {'world/maps/base/'+name for name in CHANGED})
    checks['all_other_388_native_files_exact'] = len(actual) == 391 and all(
        row == build['native_data'][name] for name, row in actual.items()
        if name not in {'world/maps/base/'+name for name in CHANGED})
    checks['all_original_map_receipts_exact'] = all(
        sha(p) == sha(candidate/p.relative_to(source)) for p in (source/'validation').rglob('*') if p.is_file())
    checks['crosswalk_regions_contracts_and_547_owners_exact'] = all(
        sha(source/name) == sha(candidate/name) for name in (
            'CURRENT-BUILD.json', 'CURRENT-REGION-CROSSWALK.json', 'REGION-COUNT-CONTRACT.json',
            'PHYSICAL-ACCESS-CONTRACT.json','map_regions.native.png'))
    with np.load(evidence/'native-delta.npz', allow_pickle=False) as patch:
        box = patch['box'].tolist(); x1,y1,x2,y2 = box
        reversible = True
        for name, key in [('map_heights.tga','height'),('map_roughness.tga','roughness')]:
            array = rgb(candidate/BASE/name)
            reversible &= np.array_equal(array[y1:y2,x1:x2], patch[key+'_after'])
            array[y1:y2,x1:x2] = patch[key+'_before']
            reversible &= hashlib.sha256(tga_bytes(array)).hexdigest() == manifest['maps'][name]['before_sha256']
        reference = recipe(source)
        checks['recipe_reproduces_exact_full_rasters'] = (
            hashlib.sha256(tga_bytes(reference['heights'])).hexdigest() == sha(candidate/BASE/'map_heights.tga')
            and hashlib.sha256(tga_bytes(reference['roughness'])).hexdigest() == sha(candidate/BASE/'map_roughness.tga'))
        import tempfile
        with tempfile.TemporaryDirectory(prefix='dlva-alpine-reverse-') as temporary:
            restored = Path(temporary)/'map_heights.hgt'
            write_hgt_patch(candidate/BASE/'map_heights.hgt', restored, patch['height_before'],box,
                            reference['minimum'],reference['maximum'])
            reversible &= sha(restored) == manifest['maps']['map_heights.hgt']['before_sha256']
        checks['all_three_files_reverse_to_exact_published_baseline'] = bool(reversible)
        heights = rgb(candidate/BASE/'map_heights.tga')
        old_height = rgb(source/BASE/'map_heights.tga')
        changed = np.any(heights != old_height, axis=2)
        inside = np.zeros(changed.shape,dtype=bool);inside[y1:y2,x1:x2]=True
        checks['all_elevation_changes_inside_Alpine_scope'] = not np.any(changed & ~inside) and bool(
            np.all(~changed[y1:y2,x1:x2] | (reference['weight']>0)))
        checks['water_shores_and_marker_platform_nodes_unchanged'] = bool(
            np.array_equal(reference['before'][reference['protected'] | ~reference['land']],
                           reference['after'][reference['protected'] | ~reference['land']])
            and not np.any(changed[y1:y2,x1:x2] & (ndi.distance_transform_edt(reference['land'])<=2)))
        values = np.memmap(candidate/BASE/'map_heights.hgt',mode='r',dtype='<f4',offset=8,shape=(4081,8161))[::-1]
        consistent = True
        for y in range(0,4081,64):
            decoded,_ = decode(heights[y:y+64],reference['minimum'],reference['maximum'])
            consistent &= np.array_equal(values[y:y+64],decoded) and np.isfinite(values[y:y+64]).all()
        checks['entire_HGT_is_exact_signed_bottom_up_TGA_decode'] = bool(consistent)
        quality = metrics(*[decode(a,reference['minimum'],reference['maximum'])[0]
                           for a in (reference['before'],reference['after'])],
                           reference['check'],(reference['weight']==1)&reference['land'])
        checks['held_out_zoom8_MAE_improves_by_at_least_half'] = (
            measurements_agree(quality, manifest['held_out_zoom8'])
            and quality['after']['mean_absolute_metres'] < .5*quality['before']['mean_absolute_metres'])
    sys.path.insert(0,str(source/'tools'))
    from audit_physical_refinement import audit
    physical = audit(candidate)
    checks['all_16_physical_and_river_passage_checks_pass'] = physical['status'] == 'PASS'
    from verify_runtime_map import verify as legacy_chain
    chain = legacy_chain(source)
    checks['reconstructed_baseline_chain_to_sealed_V3_passes'] = (
        checks['all_three_files_reverse_to_exact_published_baseline'] and chain['status']=='PASS')
    return {'status':'PASS' if all(checks.values()) else 'FAIL','checks':checks,
            'baseline_commit':receipt['baseline_commit'],'candidate_maps':manifest['maps'],
            'held_out_zoom8':quality,'physical':physical,'baseline_chain':chain,
            'measurement_report_tolerance':{'absolute_metres':MEASUREMENT_ABSOLUTE_TOLERANCE_METRES,
                'relative':MEASUREMENT_RELATIVE_TOLERANCE,'sample_counts_and_all_native_byte_checks':'exact'},
            'native_runtime_tested':False,'scope':'Source candidate only; no installed file/cache/editor/game execution.'}


def package(candidate, evidence):
    output = evidence/'DLVA-Alpine-physical-candidate-v1.zip'
    names = [BASE/name for name in CHANGED] + [Path('CANDIDATE.json')]
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for name in names:
            archive.write(candidate/name,name.as_posix())
    with zipfile.ZipFile(output) as archive:
        assert archive.testzip() is None
        for name in names:
            assert hashlib.sha256(archive.read(name.as_posix())).hexdigest() == sha(candidate/name)
    dump(output.with_suffix('.zip.receipt.json'),{'status':'PASS','bytes':output.stat().st_size,
        'sha256':sha(output),'members':[n.as_posix() for n in names],
        'CRC_and_all_member_SHA256_verified':True,'native_runtime_tested':False})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['build','verify','package'])
    parser.add_argument('--source',type=Path,default=ROOT)
    parser.add_argument('--candidate',type=Path,required=True)
    parser.add_argument('--evidence',type=Path,default=HERE/'evidence')
    args=parser.parse_args();source=args.source.resolve();candidate=args.candidate.resolve();evidence=args.evidence.resolve()
    if args.action=='build':
        result=build_candidate(source,candidate,evidence)
    elif args.action=='verify':
        result=verify(source,candidate,evidence);dump(evidence/'validation.json',result)
    else:
        result=verify(source,candidate,evidence)
        if result['status']!='PASS':raise ValueError('Refuse to package failing candidate')
        package(candidate,evidence);result=json.loads((evidence/'DLVA-Alpine-physical-candidate-v1.zip.receipt.json').read_text())
    print(json.dumps({k:v for k,v in result.items() if k not in {'physical','baseline_chain'}},indent=2))
    if result.get('status')=='FAIL':raise SystemExit(1)


if __name__=='__main__':
    main()
