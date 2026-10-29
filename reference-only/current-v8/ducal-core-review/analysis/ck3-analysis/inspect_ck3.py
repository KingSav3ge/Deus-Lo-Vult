"""Read installed CK3 assets as local reference; export metadata, never game rasters."""
from pathlib import Path
import hashlib
import json
import re
import struct
from collections import Counter

ROOT = Path(__file__).resolve().parent
CK3 = Path(r'D:\SteamLibrary\steamapps\common\Crusader Kings III\game')
MAP = CK3 / 'map_data'
V8 = ROOT.parent / 'source-v8' / 'ascendance-geography-factions-v8'

def receipt(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
    return {'file': str(path), 'bytes': path.stat().st_size, 'sha256': h.hexdigest()}

def png_info(path):
    with path.open('rb') as f:
        data = f.read(33)
    assert data[:8] == b'\x89PNG\r\n\x1a\n'
    w, h, bit, color, compression, filtering, interlace = struct.unpack('>IIBBBBB', data[16:29])
    return {**receipt(path), 'width': w, 'height': h, 'bit_depth': bit,
            'png_color_type': color, 'color_type_name': {0:'grayscale',2:'RGB',3:'indexed',4:'gray-alpha',6:'RGBA'}[color],
            'interlaced': bool(interlace)}

def inspect_titles():
    # Tokens are data, never evaluated. Retain only counts and a small HRE example.
    file = CK3 / 'common' / 'landed_titles' / '00_landed_titles.txt'
    source = re.sub(r'#.*', '', file.read_text(encoding='utf-8-sig'))
    tokens = re.findall(r'"(?:[^"\\]|\\.)*"|[A-Za-z0-9_.:-]+|[={} ]', source)
    tokens = [t for t in tokens if t != ' ']
    stack = []
    title_stack = []
    counts = Counter()
    duchies = {}
    title_depth = {}
    for i,t in enumerate(tokens):
        if t == '{':
            key = tokens[i-2] if i >= 2 and tokens[i-1] == '=' else None
            stack.append(key)
            if key and re.fullmatch(r'[ekdcb]_[a-zA-Z0-9_]+',key):
                counts[key[0]] += 1
                title_stack.append(key)
                title_depth[len(stack)] = key
                if key.startswith('d_'):
                    duchies[key] = {'counties': [], 'baronies': 0, 'parent_titles': list(title_stack[:-1])}
                elif key.startswith('c_'):
                    for parent in reversed(title_stack[:-1]):
                        if parent.startswith('d_'):
                            duchies[parent]['counties'].append(key)
                            break
                elif key.startswith('b_'):
                    for parent in reversed(title_stack[:-1]):
                        if parent.startswith('d_'):
                            duchies[parent]['baronies'] += 1
                            break
        elif t == '}':
            if len(stack) in title_depth:
                title_stack.pop()
                title_depth.pop(len(stack))
            if stack:
                stack.pop()
    wanted = ['d_bavaria','d_nordgau','d_east_franconia','d_west_franconia','d_swabia','d_alsace','d_thuringia','d_saxony','d_angria','d_brunswick','d_westphalia','d_holstein','d_meissen','d_brandenburg','d_mecklenburg','d_hesse','d_upper_lorraine','d_lower_lorraine']
    return {'source': receipt(file), 'counts_in_00_landed_titles_only': dict(counts),
            'duchy_examples': {k: duchies[k] for k in wanted if k in duchies},
            'interpretation': 'De jure tier scaffold from installed CK3 version, not validated territorial history across 1000-1800; counts do not include separate East Asian title files.'}

def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    result = {
        'purpose': 'Local-only CK3 morphology/hierarchy reference for DLVA V8 regional refinement.',
        'no_original_file_modified': True,
        'no_ck3_raster_or_script_redistributed': True,
        'rasters': {n: png_info(MAP/n) for n in ['heightmap.png','packed_heightmap.png','indirection_heightmap.png','provinces.png','rivers.png']},
        'configuration_receipts': [receipt(MAP/n) for n in ['heightmap.heightmap','default.map','definition.csv','climate.txt','adjacencies.csv','island_region.txt','seasons.txt','positions.txt','nodes.dat']],
        'heightmap_configuration': {
            'topology_heightmap': 'packed_heightmap.png', 'indirection': 'indirection_heightmap.png',
            'original_size': [18432,9216], 'tile_size': 65, 'wrap_x': False,
            'level_offsets': [[0,0],[0,1397],[0,3129],[0,3690],[0,3861]],
            'max_compress_level': 4, 'empty_tile_offset': [225,39]},
        'coordinate_relationship': {
            'height_to_province_resolution_ratio': [2,2],
            'ratio_is_registration_proof': False,
            'heightmap_png_is_geographic_raster': True,
            'unpacked_matches_runtime_atlas_verified': False,
            'packed_and_indirection_are_geographic_rasters': False,
            'height_units_in_metres_established': False,
            'geographic_CRS_or_geotransform_in_supplied_config': False,
            'default_map_positions_and_climate_paths_commented': True},
        'dlva_constraints': {
            'canvas': [2762,1520],
            'whole_canvas_affine_transfer_acceptable': False,
            'reason': 'V8 includes Americas/Hawaii/Greenland and source-preserving regional transforms; CK3 uses a different Eurasia/Africa game projection and land extent.',
            'feasible_reference_method': 'Fit local control points around a small study area, validate unused shoreline/river landmarks, then compare ridges, catchments and passes. Restrict any resulting border change to its authorized V8 parent province mask.',
            'numeric_transfer_ready': False,
            'numerical_transfer_blocker': 'No independent cross-engine control-point registration has been measured; sea-level and height scaling to Medieval II have not been calibrated.',
            'source_terrain_status': 'Existing V8 geometry/climate/height layers retained; CK3 is a cross-check, not an automatic replacement.'},
        'title_hierarchy_reference': inspect_titles(),
        'map_roles': {
            'definition.csv': 'Province ID and RGB lookup, including non-land categories classified by default.map; not duchy geometry by itself.',
            'provinces.png': 'Game province tessellation with sea zones, rivers and wasteland; do not import all pixels as Medieval II political regions.',
            'rivers.png': 'Encoded river/source/terrain classes; RGB values are categorical, not height.',
            'climate.txt': 'Winter severity lists, not a world Koppen or medieval habitability reconstruction.',
            'adjacencies.csv': 'Special crossing/connectivity metadata, not a relief raster.',
            'positions.txt': 'Legacy/commented map-object positions, not georeferencing controls by themselves.',
            'nodes.dat': 'Opaque game data; not used or executed.',
            'holdings': 'Building/holding classes; territorial tiers reside in common/landed_titles.'}
    }
    # Sparse, evenly spaced point sampling documents the intensity encoding only.
    # No CK3 image pixels or preview files are exported.
    from PIL import Image
    import numpy as np
    Image.MAX_IMAGE_PIXELS = 200_000_000
    with Image.open(MAP/'heightmap.png') as im:
        sample = np.asarray(im.resize((1152,576),Image.Resampling.NEAREST))
        result['heightmap_intensity_sample'] = {
            'method': 'Nearest-neighbour 16x point subsampling; not whole-image extrema or physical elevations.',
            'sample_dimensions': [1152,576], 'dtype': str(sample.dtype),
            'min': int(sample.min()), 'max': int(sample.max()),
            'percentiles': dict(zip(['0','25','50','75','90','99','100'],np.percentile(sample,[0,25,50,75,90,99,100]).tolist()))
        }
    (ROOT/'ck3-reference-audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'rasters':result['rasters'],'duchy_examples':result['title_hierarchy_reference']['duchy_examples'],'hierarchy_counts':result['title_hierarchy_reference']['counts_in_00_landed_titles_only']},indent=2))

if __name__ == '__main__':
    main()
