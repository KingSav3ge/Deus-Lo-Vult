"""Cold-build three masked Greenland native files from the accepted 2c455 base.

No network, active-source overwrite, manifests, game, or editor operations.
"""
import argparse
from pathlib import Path
import shutil

import numpy as np

import greenland_surface as g


def build(root, packet, output):
    root,packet,output = Path(root).resolve(),Path(packet).resolve(),Path(output).resolve()
    if output.exists() or output.is_relative_to(root) or output.is_relative_to(packet):
        raise ValueError('Output must be NEW and outside source and frozen packet')
    before_build = g.baseline(root,packet)
    m = g.scope(root)
    surface = g.Surface(packet)
    lon,lat = g.coordinates(m['nodes'],g.PB,physical=True)
    centres,means,counts,baseline_centres = g.cell_support(root,m,surface)
    source = g.node_field(m,centres)
    platform_source,platforms = g.platforms(root,packet,m,source)
    grey = g.quantize(platform_source)
    decoded = (grey.astype('float64')*(9511.272/255)).astype('float32')
    px0,py0,px1,py1 = g.PB
    yy,xx = np.nonzero(m['nodes']);yy += py0;xx += px0
    old_grey = np.array(g.tga(root/g.NATIVE/g.NAMES[0])[yy,xx,0],copy=True)
    old_hgt = np.array(g.hgt(root/g.NATIVE/g.NAMES[1])[yy,xx],copy=True)
    r = g.roughness(m['context_land'],m['support'],centres)
    cx0,cy0,_,_ = m['context_box'];x0,y0,x1,y1 = g.RB
    r = r[2*(y0-cy0):2*(y1-cy0),2*(x0-cx0):2*(x1-cx0)]
    rmask = np.repeat(np.repeat(m['region'],2,axis=0),2,axis=1)
    old_r = np.array(g.tga(root/g.NATIVE/g.NAMES[2])[2*y0:2*y1,2*x0:2*x1,0][rmask],copy=True)
    new_r = r[rmask]
    output.mkdir(parents=True)
    native = output/g.NATIVE
    # Copy-only output is portable on unprivileged Windows and cannot alias
    # source bytes through hardlinks. Only three copies are subsequently edited.
    shutil.copytree(root/'data',output/'data',copy_function=shutil.copy2)
    for rel in g.read(packet/'RECIPE.json')['bindings']:
        target = output/rel;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(root/rel,target)
    h = g.tga(native/g.NAMES[0],mode='r+');h[yy,xx] = grey[:,None];h.flush();del h
    h = g.hgt(native/g.NAMES[1],mode='r+');h[yy,xx] = decoded;h.flush();del h
    h = g.tga(native/g.NAMES[2],mode='r+')
    view = h[2*y0:2*y1,2*x0:2*x1];view[rmask] = new_r[:,None];h.flush();del view,h
    evidence = output/'evidence';evidence.mkdir()
    arrays = {'mainland-mask':m['region'],'physical-write-mask':m['nodes'],
              'centre-support-mask':m['support'],'centre-context-land':m['context_land'],
              'node-field-metres':source,'centre-field-metres':centres,
              'centre-source-positive-means':means,'centre-source-positive-counts':counts,
              'centre-baseline-metres':baseline_centres,
              'height-before-grey':old_grey,'height-before-f32bits':old_hgt.view('<u4'),
              'height-after-grey':grey,'roughness-before-grey':old_r,'roughness-after-grey':new_r}
    for name,a in arrays.items():
        np.save(evidence/(name+'.npy'),a,allow_pickle=False)
    g.write(evidence/'PLATFORMS.json',platforms)
    gx,gy = g.FWD.transform(-42,72)
    ax,ay = np.rint([(gx-g.EDGE[0])*2/g.RES,(g.EDGE[1]-gy)*2/g.RES]).astype(int)
    anchor = np.flatnonzero((xx==ax)&(yy==ay))
    if len(anchor) != 1:
        raise ValueError('Declared anchor absent from exact mask')
    j = int(anchor[0])
    # The low old surface has no right to prohibit evidence-supported slopes.
    # Report residuals and platform/clamp exceptions rather than point fitting.
    residual = decoded.astype('float64')-source
    platform_idx = set().union(*(set(v['nodes']) for v in platforms['groups']))
    ordinary = np.ones(len(source),bool);ordinary[list(platform_idx)] = False
    unclamped = ordinary&(source>=9511.272/255)&(source<=9511.272)
    outputs = {name:g.identity(native/name) for name in g.NAMES}
    report = {
        'status':'BOUNDED_MODERN_ICE_SURFACE_CANDIDATE', 'baseline_commit':g.BASELINE,
        'region_bbox_half_open':list(g.RB),'physical_bbox_half_open':list(g.PB),
        'context_bbox_half_open':list(m['context_box']),
        'region_cells':int(m['region'].sum()),'positive_physical_write_nodes':int(m['nodes'].sum()),
        'support_centres':int(m['support'].sum()),'context_only_land_cells':157,
        'roughness_write_subcells':int(rmask.sum()),
        'changed_height_nodes':int(np.count_nonzero(grey!=old_grey)),
        'changed_hgt_values':int(np.count_nonzero(decoded.view('<u4')!=old_hgt.view('<u4'))),
        'changed_roughness_subcells':int(np.count_nonzero(new_r!=old_r)),
        'preplatform_field_metres':g.stats(source),'before_height_metres':g.stats(old_hgt),
        'after_height_metres':g.stats(decoded),'height_delta_metres':g.stats(decoded-old_hgt),
        'field_encoding_residual_metres':g.stats(residual),
        'ordinary_unclamped_max_abs_quantization_error_metres':float(np.abs(residual[unclamped]).max()),
        'land_input_nonpositive_nodes':int(np.count_nonzero(source<=0)),
        'land_input_below_one_quantum_nodes':int(np.count_nonzero(source<9511.272/255)),
        'land_input_above_encoding_limit_nodes':int(np.count_nonzero(source>9511.272)),
        'centre_support_policy':{'midpoints_per_cell':64,'positive_majority_threshold':32,
                                 'all_positive_cells':int(np.count_nonzero(counts==64)),
                                 'partial_positive_cells':int(np.count_nonzero((counts>0)&(counts<64))),
                                 'no_positive_cells':int(np.count_nonzero(counts==0)),
                                 'fallback_to_baseline_cells':int(np.count_nonzero(counts<32)),
                                 'total_positive_quadrature_values':int(counts.astype('int64').sum()),
                                 'total_valid_nonpositive_quadrature_values':int(64*len(counts)-counts.astype('int64').sum()),
                                 'direct_node_negative_values_not_used_as_terrain':True},
        'towns':31,'platform_positive_nodes':262,'platform_groups':len(platforms['groups']),
        'anchor':{'intended_lon_lat':[-42,72],'physical_node_xy':[int(ax),int(ay)],
                  'actual_lon_lat':[float(lon[j]),float(lat[j])],
                  'before_metres':float(old_hgt[j]),'field_metres':float(source[j]),
                  'after_metres':float(decoded[j])},
        'tile_checks':surface.tile_checks,'outputs':outputs,
        'array_inventory':{p.name:g.identity(p) for p in sorted(evidence.glob('*.npy'))},
        'platform_policy':'Same existing positive 3x3 stencil, positive raw-source median and global quantization; overlaps grouped, ports never flattened.',
        'roughness_policy':'Pre-new-platform centre field, land-only 5x5 relief /40 clipped0..47; same Pillow bilinear2x and nearest-even round. Context values support mainland outputs only.',
        'sampling_policy':'8x8 equal projected-area midpoints per region cell. Positive-surface mean with >=32/64 support, otherwise accepted baseline centre. Shared nodes use land-normalized bilinear centres, never direct fjord-point replacement.',
        'height_precision':'HGT equals float32 TGA decode; original global limits and signed coast retained.',
        'modern_surface_not_medieval_ice_reconstruction':True,
        'access_mask_or_ground_changed':False,'locations_or_ownership_changed':False,
        'native_editor_or_game_observed':False,
        'limitations':['Modern composite surface and provider datum; exact medieval thickness unknown.',
                       'Coarse coast retained. Poor positive surface support retains the accepted centre; no new fjord or water geometry.',
                       'Town platforms are deliberate fixture exceptions to raw surface.',
                       'Roughness is a relief index, not slope degrees or engine access certification.']}
    g.write(evidence/'BUILD-REPORT.json',report)
    return report


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline',required=True,type=Path)
    p.add_argument('--packet',required=True,type=Path)
    p.add_argument('--output',required=True,type=Path)
    a = p.parse_args()
    report = build(a.baseline,a.packet,a.output)
    print(__import__('json').dumps(report,indent=2))
