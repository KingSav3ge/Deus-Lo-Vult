"""Independently apply the two-member feature overlay to a fresh control copy."""
from pathlib import Path
import argparse
import json,hashlib,struct,shutil,tempfile,zipfile,sys
import numpy as np
HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,default=HERE.parents[1]);p.add_argument('--terrain-control',type=Path,required=True);p.add_argument('--packet',type=Path,default=HERE/'evidence/DLVA-F01-upper-rhone-feature-overlay.zip');p.add_argument('--temporary-root',type=Path,default=Path('/tmp'));args=p.parse_args()
ROOT=args.source.resolve();CONTROL=args.terrain_control.resolve();packet=args.packet.resolve();E=packet.parent;BASE=Path('data/world/maps/base')
def sha(path):
 with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def inventory(root):return {p.relative_to(root/'data').as_posix():{'bytes':p.stat().st_size,'sha256':sha(p)} for p in (root/'data').rglob('*') if p.is_file()}
def decode_tga(path):
 raw=Path(path).read_bytes();head=struct.unpack('<BBBHHBHHHHBB',raw[:18]);id_len,cmap,image_type,cmap_first,cmap_len,cmap_bits,xorigin,yorigin,width,height,depth,descriptor=head
 if not (id_len==cmap==cmap_len==cmap_bits==0 and image_type==2 and depth==24 and descriptor==0 and xorigin==yorigin==0):raise ValueError('Expected exact native uncompressed bottom-up RGB24 TGA layout')
 size=width*height*3;data=np.frombuffer(raw[18:18+size],dtype='uint8').reshape(height,width,3)[::-1,:,::-1].copy();footer=raw[18+size:]
 if footer!=b'\0'*8+b'TRUEVISION-XFILE.\0':raise ValueError('Unexpected native TGA footer')
 return data
receipt=json.loads(packet.with_suffix('.zip.receipt.json').read_text());parent_inventory=inventory(CONTROL);control_manifest=json.loads((CONTROL/'CANDIDATE.json').read_text());build=json.loads((ROOT/'CURRENT-BUILD.json').read_text());expected_parent=dict(build['native_data'])
for name,item in control_manifest['maps'].items():expected_parent['world/maps/base/'+name]={'bytes':item['bytes'],'sha256':item['after_sha256']}
checks={'exact_packet_sha256':sha(packet)==receipt['sha256'],'exact_named_terrain_control_manifest':sha(CONTROL/'CANDIDATE.json')==receipt['terrain_control_manifest_sha256']=='5c34e7199f4f86cde897b060c3edcd51acaeff973012b232b811836c40a2ced1','exact_published_build_metadata':sha(ROOT/'CURRENT-BUILD.json')==control_manifest['baseline_build_sha256'],'all_391_parent_files_match_baseline_plus_three_control_rasters':parent_inventory==expected_parent and len(parent_inventory)==391}
if not all(checks.values()):raise ValueError('Wrong or modified source/terrain control')
with tempfile.TemporaryDirectory(prefix='dlva-f01-independent-consumer-',dir=args.temporary_root.resolve()) as temporary:
 fresh=Path(temporary);shutil.copytree(CONTROL/'data',fresh/'data');shutil.copytree(CONTROL/'validation',fresh/'validation')
 for name in ['CURRENT-BUILD.json','CURRENT-REGION-CROSSWALK.json','REGION-COUNT-CONTRACT.json','PHYSICAL-ACCESS-CONTRACT.json','map_regions.native.png']:shutil.copyfile(CONTROL/name,fresh/name)
 with zipfile.ZipFile(packet) as z:
  checks['exact_two_members_and_CRC']=set(z.namelist())=={(BASE/'map_features.tga').as_posix(),'CANDIDATE.json'} and z.testzip() is None
  if not checks['exact_two_members_and_CRC']:raise ValueError('Packet members differ')
  z.extractall(fresh)
 m=json.loads((fresh/'CANDIDATE.json').read_text())
 if m['id']!='F01-upper-rhone' or len(m['feature_refinement_chain'])!=1:raise ValueError('This consumer check is scoped to the pinned F01 delivery')
 actual=inventory(fresh)
 checks['all_390_other_native_files_identical_to_control']=len(actual)==len(parent_inventory)==391 and all(v==parent_inventory[k] for k,v in actual.items() if k!='world/maps/base/map_features.tga')
 checks['all_four_cumulative_map_hashes_exact']=all(sha(fresh/BASE/k)==v['after_sha256'] for k,v in m['maps'].items())
 old=decode_tga(CONTROL/BASE/'map_features.tga');new=decode_tga(fresh/BASE/'map_features.tga');change=np.any(old!=new,axis=2);new_blue=np.all(new==[0,0,255],axis=2)&~np.all(old==[0,0,255],axis=2);removed_blue=np.all(old==[0,0,255],axis=2)&~np.all(new==[0,0,255],axis=2)
 checks['independent_native_TGA_reader_sees_exact_12_blue_black_changes']=int(change.sum())==12 and np.all(np.all(old[new_blue]==0,axis=1)) and np.all(np.all(new[removed_blue]==0,axis=1))
 checks['every_nonblue_feature_byte_unchanged']=np.array_equal(new[~np.all(old==[0,0,255],axis=2)&~new_blue],old[~np.all(old==[0,0,255],axis=2)&~new_blue])
 with np.load(E/'feature-delta.npz',allow_pickle=False) as d:
  x1,y1,x2,y2=map(int,d['box']);checks['fresh_feature_patch_matches_after_receipt']=np.array_equal(new[y1:y2,x1:x2],d['after']);new[y1:y2,x1:x2]=d['before']
  checks['independent_feature_delta_restores_exact_RGB_control']=np.array_equal(new,old)
 header=struct.pack('<BBBHHBHHHHBB',0,0,2,0,0,0,0,0,old.shape[1],old.shape[0],24,0)
 encoded=header+old[::-1,:,::-1].tobytes()+b'\0'*8+b'TRUEVISION-XFILE.\0'
 checks['independent_native_TGA_writer_restores_exact_control_file_hash']=hashlib.sha256(encoded).hexdigest()==sha(CONTROL/BASE/'map_features.tga')
 sys.path.insert(0,str(ROOT/'tools'));from audit_physical_refinement import audit
 physical=audit(fresh);checks['freshly_extracted_overlay_passes_all_16_physical_checks']=physical['status']=='PASS'
checks={key:bool(value) for key,value in checks.items()}
result={'status':'PASS' if all(checks.values()) else 'FAIL','checks':checks,'candidate_id':m['id'],'packet_sha256':sha(packet),'candidate_manifest_sha256':sha(E/'CANDIDATE.json'),'source_baseline_commit':m['baseline_commit'],'terrain_control_commit':m['terrain_control_commit'],'feature_pixels_changed':int(change.sum()),'new_blue':int(new_blue.sum()),'removed_blue':int(removed_blue.sum()),'physical':physical,'native_runtime_tested':False,'native_holds':m['native_access_hold']}
(E/'independent-fresh-consumer-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'checks':checks,'new_blue':result['new_blue'],'removed_blue':result['removed_blue']},indent=2))
if result['status']!='PASS':raise SystemExit(1)
