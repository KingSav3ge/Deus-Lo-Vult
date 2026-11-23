"""Build a fresh source-only authoring export from the selected current profile.

No full mod, engine, installed tree, preference, save or runtime is assembled.
"""
from pathlib import Path
import argparse,json,runpy
import current_authoring

TERRAIN_TARGET = "data/world/maps/base/map_ground_types.tga"
TERRAIN_RECIPE = "integration/iberia-phase1-guadalcanal-ground-v1/replay.py"


def render_terrain_delta(root, bodies, manifest):
    provider = f"{current_authoring.PROFILE}/{TERRAIN_TARGET}"
    record = manifest["files"][TERRAIN_TARGET]
    current_authoring.require(record["repository_path"] == provider, "Unexpected Guadalcanal terrain provider")
    terrain = bodies[provider]
    replay = runpy.run_path(str(current_authoring.path(root, TERRAIN_RECIPE)))["replay"]
    candidate = replay(terrain)
    current_authoring.require(replay(candidate, inverse=True) == terrain,
                              "Guadalcanal terrain inverse differs")
    staged = f"runtime-delta/{TERRAIN_TARGET}"
    current_authoring.require(staged not in bodies, "Guadalcanal output collides with a source input")
    return candidate, {
        "authority": TERRAIN_RECIPE,
        "runtime_target": TERRAIN_TARGET,
        "staged_provider": staged,
        "retained_source_provider": provider,
        "composition_input": current_authoring.pin(terrain),
        "built_postimage": current_authoring.pin(candidate),
    }

def build(root,output):
    root=Path(root).resolve();output=Path(output).resolve()
    current_authoring.require(not output.exists(),'Fresh output directory required')
    current_authoring.require(root not in output.parents and output not in root.parents,'Output must be outside source input tree')
    result=current_authoring.verify(root);_,_,manifest=current_authoring.load(root)
    names={r['repository_path'] for r in manifest['files'].values()}|{current_authoring.MANIFEST,'PACKAGE-CONTENTS.json'}
    bodies={n:current_authoring.path(root,n).read_bytes() for n in names}
    terrain, terrain_route = render_terrain_delta(root, bodies, manifest)
    output.mkdir(parents=True)
    for n,raw in bodies.items():
        target=output/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        current_authoring.require(target.read_bytes()==raw,'Source output readback mismatch')
    exported=current_authoring.verify(output)
    target = output / terrain_route["staged_provider"]
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as stream:
        stream.write(terrain)
    current_authoring.require(current_authoring.pin(target.read_bytes()) == terrain_route["built_postimage"],
                              "Guadalcanal terrain readback differs")
    receipt={'schema':'dlva-current-authoring-source-export/1','checkpoint_id':current_authoring.ID,
        'source_git_head':result['actual_git_head'],'files':{n:current_authoring.pin(b) for n,b in bodies.items()},
        'source_verification':exported['status'],'terrain_delta':terrain_route,'full_mod_or_runtime':False,'native_qualified':False}
    (output/'SOURCE-EXPORT-RECEIPT.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
    return receipt

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--output-new',type=Path,required=True);a=p.parse_args()
    try:
        r=build(a.root,a.output_new);print(json.dumps({'status':'PASS_AUTHORING_SOURCE_EXPORT_ONLY','files':len(r['files']),'native_qualified':False}));return 0
    except (ValueError,KeyError,OSError,TypeError) as e:
        print(json.dumps({'status':'REFUSED_AUTHORING_SOURCE_EXPORT','reason':str(e),'native_qualified':False}));return 2

if __name__=='__main__':raise SystemExit(main())
