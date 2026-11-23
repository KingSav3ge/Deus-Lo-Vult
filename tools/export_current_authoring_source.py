"""Build a fresh source-only authoring export from the selected current profile.

Compile the selected opening sovereign and Guadalcanal terrain into runtime deltas.
No full mod, engine, installed tree, preference, or save is assembled.
"""
from pathlib import Path
import argparse,json,runpy
import current_authoring
import opening_sovereign

TARGET_MAP = "reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json"
DELTA_DIR = "runtime-delta"
TERRAIN_TARGET = "data/world/maps/base/map_ground_types.tga"
TERRAIN_PROVIDER = f"{current_authoring.PROFILE}/{TERRAIN_TARGET}"
TERRAIN_REPLAY = "integration/iberia-phase1-guadalcanal-ground-v1/replay.py"


def render_opening_delta(bodies, *, campaigns_scene=None, campaigns_pin=None,
                         opening_reference=None):
    component = json.loads(bodies[opening_sovereign.COMPONENT])
    routes = json.loads(bodies[TARGET_MAP])["targets"]
    matches = [row for row in routes
               if row["runtime_target_path"] == opening_sovereign.TARGET]
    current_authoring.require(len(matches) == 1, "Expected a single Imperial scene route")
    route = matches[0]
    base_scene = bodies[opening_sovereign.PROVIDER]
    current_authoring.require(route["canonical_authoring_path"] == opening_sovereign.PROVIDER
                              and route["after"] == opening_sovereign.fingerprint(base_scene)
                              and route["after"] == component["before"]["scene"],
                              "Opening sovereign provider or preimage differs")
    current_authoring.require((campaigns_scene is None) == (campaigns_pin is None)
                              == (opening_reference is None),
                              "Campaigns scene, exact pin and opening reference are required together")
    source = base_scene if campaigns_scene is None else campaigns_scene
    result = opening_sovereign.regenerate(source, component, campaigns_pin=campaigns_pin,
                                          opening_reference=opening_reference)
    source_pin = opening_sovereign.fingerprint(source)
    result_pin = opening_sovereign.fingerprint(result)
    if result != source:
        restored = opening_sovereign.reverse(
            result, component, source_pin=source_pin, result_pin=result_pin)
        current_authoring.require(restored == source, "Opening sovereign inverse differs")
    relative = f"{DELTA_DIR}/{opening_sovereign.TARGET}"
    receipt = {
        "authority": opening_sovereign.COMPONENT,
        "runtime_target": opening_sovereign.TARGET,
        "staged_provider": relative,
        "retained_source_provider": opening_sovereign.PROVIDER,
        "reported_installed_preimage": component["after"]["scene"],
        "composition_input": source_pin,
        "built_postimage": result_pin,
        "campaigns_opening_reference": opening_reference,
        "unchanged_when_already_composed": result == source,
    }
    return relative, result, receipt


def render_terrain_delta(root, bodies):
    source = bodies[TERRAIN_PROVIDER]
    recipe = runpy.run_path(str(current_authoring.path(root, TERRAIN_REPLAY)))
    result = recipe["replay"](source)
    current_authoring.require(recipe["replay"](result, inverse=True) == source,
                              "Guadalcanal terrain inverse differs")
    relative = f"{DELTA_DIR}/{TERRAIN_TARGET}"
    return relative, result, {
        "authority": TERRAIN_REPLAY,
        "runtime_target": TERRAIN_TARGET,
        "staged_provider": relative,
        "retained_source_provider": TERRAIN_PROVIDER,
        "composition_input": current_authoring.pin(source),
        "built_postimage": current_authoring.pin(result),
    }


def build(root,output, *, campaigns_scene=None, campaigns_pin=None, opening_reference=None):
    root=Path(root).resolve();output=Path(output).resolve()
    current_authoring.require(not output.exists(),'Fresh output directory required')
    current_authoring.require(root not in output.parents and output not in root.parents,'Output must be outside source input tree')
    result = current_authoring.verify(root)
    _, manifest, selected, _ = current_authoring.inspect(root)
    bodies = {manifest['files'][name]['repository_path']: raw for name, raw in selected.items()}
    for name in (current_authoring.MANIFEST, 'PACKAGE-CONTENTS.json'):
        bodies[name] = current_authoring.path(root, name).read_bytes()
    delta_name, delta, route = render_opening_delta(
        bodies, campaigns_scene=campaigns_scene, campaigns_pin=campaigns_pin,
        opening_reference=opening_reference)
    terrain_name, terrain, terrain_route = render_terrain_delta(root, bodies)
    deltas = {delta_name: (delta, route), terrain_name: (terrain, terrain_route)}
    current_authoring.require(len(deltas) == 2 and deltas.keys().isdisjoint(bodies),
                              "Runtime delta path overlaps another output or a source input")
    output.mkdir(parents=True)
    for n,raw in bodies.items():
        target=output/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        current_authoring.require(target.read_bytes()==raw,'Source output readback mismatch')
    exported=current_authoring.verify(output)
    for name, (body, binding) in deltas.items():
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(body)
        current_authoring.require(current_authoring.pin(target.read_bytes()) == binding["built_postimage"],
                                  f"Runtime delta readback differs: {name}")
    receipt={'schema':'dlva-current-authoring-source-export/1','checkpoint_id':current_authoring.ID,
        'source_git_head':result['actual_git_head'],'files':{n:current_authoring.pin(b) for n,b in bodies.items()},
        'source_verification':exported['status'],'runtime_delta':route,'terrain_delta':terrain_route,
        'full_mod_or_runtime':False,'native_qualified':False}
    (output/'SOURCE-EXPORT-RECEIPT.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
    return receipt

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output-new", type=Path, required=True)
    parser.add_argument("--campaigns-scene", type=Path)
    parser.add_argument("--campaigns-scene-pin", type=Path,
                        help="An approved JSON pin with bytes and sha256 for the complete incoming scene")
    parser.add_argument("--opening-reference", choices=("1180-04-14-Julian", "1180-06-14"))
    args = parser.parse_args()
    try:
        current_authoring.require((args.campaigns_scene is None) == (args.campaigns_scene_pin is None)
                                  == (args.opening_reference is None),
                                  "Campaigns scene, exact pin and opening reference are required together")
        incoming = args.campaigns_scene.read_bytes() if args.campaigns_scene else None
        pin = json.loads(args.campaigns_scene_pin.read_bytes()) if args.campaigns_scene_pin else None
        current_authoring.require(args.campaigns_scene_pin is None or isinstance(pin, dict),
                                  "Campaigns scene pin must be an object")
        result = build(args.root, args.output_new, campaigns_scene=incoming, campaigns_pin=pin,
                       opening_reference=args.opening_reference)
        print(json.dumps({"status": "PASS_AUTHORING_SOURCE_EXPORT_ONLY",
                          "files": len(result["files"]), "runtime_delta": result["runtime_delta"],
                          "terrain_delta": result["terrain_delta"],
                          "native_qualified": False}))
        return 0
    except (ValueError, KeyError, OSError, TypeError) as error:
        print(json.dumps({"status": "REFUSED_AUTHORING_SOURCE_EXPORT",
                          "reason": str(error), "native_qualified": False}))
        return 2


if __name__=="__main__":raise SystemExit(main())
