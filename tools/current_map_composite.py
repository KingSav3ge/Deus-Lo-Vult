"""Exact receiver-bound byte/text composite. This module never installs a runtime."""
from pathlib import Path
import base64,hashlib,json
SCHEMA='dlva-current-map-ledger-composite/1'
ALLOWED={
 'RUNTIME-REGION-CROSSWALK.json',
 *['data/world/maps/base/'+n for n in ['map_regions.tga','map_heights.hgt','map_heights.tga','map_roughness.tga','map_ground_types.tga','map_climates.tga']],
 'data/world/maps/campaign/imperial_campaign/descr_strat.txt',
 'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt',
 'data/world/maps/campaign/imperial_campaign/descr_win_conditions.txt'}
def digest(data):return hashlib.sha256(data).hexdigest()
def sha(path):
 with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def apply_operations(source,operations):
 result=bytearray(source);last=-1;shift=0;resolved=[]
 for op in sorted(operations,key=lambda r:r['source_offset']):
  off=op['source_offset'];before=bytes.fromhex(op['before_hex']);after=bytes.fromhex(op['after_hex'])
  if not before or off<last or off<0 or off+len(before)>len(source) or source[off:off+len(before)]!=before:raise ValueError('Stale, overlapping or out-of-bounds preimage')
  if op['kind']=='crosswalk_field' and op['field'] not in ['active','candidate_tiles','city_game_xy','ports_game_xy']:raise ValueError('Unpermitted crosswalk field')
  if op['kind']=='native_pixel' and len(before)!=len(after):raise ValueError('Native width change')
  last=off+len(before);resolved.append({**op,'postimage_offset':off+shift});shift+=len(after)-len(before)
 for op in reversed(resolved):
  off=op['source_offset'];result[off:off+len(bytes.fromhex(op['before_hex']))]=bytes.fromhex(op['after_hex'])
 return bytes(result),resolved
def invert_operations(post,operations):
 result=bytearray(post)
 for op in reversed(operations):
  off=op['postimage_offset'];after=bytes.fromhex(op['after_hex']);before=bytes.fromhex(op['before_hex'])
  if result[off:off+len(after)]!=after:raise ValueError('Inverse postimage mismatch')
  result[off:off+len(after)]=before
 return bytes(result)
def validate_plan(plan):
 if plan.get('schema')!=SCHEMA or plan.get('native_runtime_tested') or plan.get('canonical_or_runtime_writes')!=0:raise ValueError('Unsupported or false qualification')
 ids=[s['id'] for s in plan['ordered_steps']]
 if len(ids)!=len(set(ids)):raise ValueError('Duplicate component selection')
 done=set()
 for s in plan['ordered_steps']:
  if not set(s['requires'])<=done:raise ValueError('Missing or out-of-order dependency')
  done.add(s['id'])
 for rel,rec in plan['files'].items():
  if rel not in ALLOWED or Path(rel).is_absolute() or '..' in Path(rel).parts:raise ValueError('Unpermitted output target')
  for op in rec['operations']:
   if op['kind'] not in ['native_pixel','crosswalk_field','settlement_retirement','population_seed','victory_threshold']:raise ValueError('Unknown operation kind')
 return True
def replay(plan,input_root):
 validate_plan(plan);root=Path(input_root);buffers={}
 for rel,rec in plan.get('guard_files',{}).items():
  # Guards bind unchanged definition/terrain/features consumers as well as deltas.
  if Path(rel).is_absolute() or '..' in Path(rel).parts or rel in plan['files']:raise ValueError('Invalid guard target')
  data=(root/rel).read_bytes()
  if len(data)!=rec['bytes'] or digest(data)!=rec['sha256']:raise ValueError('Guard fingerprint mismatch: '+rel)
 for rel,rec in plan['files'].items():
  data=(root/rel).read_bytes()
  if len(data)!=rec['source_bytes'] or digest(data)!=rec['source_sha256']:raise ValueError('Receiver fingerprint mismatch: '+rel)
  post,resolved=apply_operations(data,rec['operations'])
  if digest(post)!=rec['postimage_sha256'] or resolved!=rec['operations']:raise ValueError('Composite postimage or post-offset mismatch')
  if invert_operations(post,resolved)!=data:raise ValueError('Composite inverse mismatch')
  buffers[rel]=post
 return buffers
