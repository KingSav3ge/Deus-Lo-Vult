"""Read-only format inventory of a DLVA source checkout; no game launch."""
import argparse, hashlib, json, re, struct
from pathlib import Path

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024), b''): h.update(b)
    return h.hexdigest()

def run(root, out):
    base=root/'data/world/maps/base'
    names=['id_length','color_map_type','image_type','color_map_first','color_map_length','color_map_depth','origin_x','origin_y','width','height','bits_per_pixel','descriptor']
    rasters={}
    for path in sorted(base.glob('*.tga')):
        with path.open('rb') as f: header=f.read(18)
        rasters[path.name]=dict(zip(names,struct.unpack('<BBBHHBHHHHBB',header)))
        rasters[path.name].update(bytes=path.stat().st_size,sha256=sha(path))
    defs=(base/'descr_regions.txt').read_text(encoding='utf-8-sig')
    clean=[line.strip() for raw in defs.splitlines() if (line:=raw.split(';',1)[0]).strip() and not line.strip().lower().startswith('legion:')]
    colors=[(i,line) for i,line in enumerate(clean) if re.fullmatch(r'\d{1,3}\s+\d{1,3}\s+\d{1,3}',line)]
    result={'status':'format_inventory_only_not_runtime_test','source_root':str(root),'rasters':rasters,'region_rgb_lines':len(colors),'wasteland_keywords':clean.count('wasteland'),'notes':['TGA type2 is uncompressed true-colour; descriptor0 stores bottom-left scan order; Pillow or another conforming decoder normalizes orientation.','map_regions is24-bitRGB; PNG round trips must compare decoded RGB bytes rather than encoded file hashes.','Region city markers black and port markers white remain reserved. Prefer interior placement for new markers; inherited mixed-colour neighbourhoods require reader-specific diagnostics.','Definition count differs from town count; wasteland and other cityless records require explicit audit.']}
    out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':result['status'],'raster_count':len(rasters),'region_rgb_lines':len(colors),'wasteland_keywords':result['wasteland_keywords'],'out':str(out)},indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--out',type=Path,default=Path(__file__).with_name('format-inventory.json'));a=p.parse_args();run(a.root.resolve(),a.out.resolve())
