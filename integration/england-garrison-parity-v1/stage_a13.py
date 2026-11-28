"""Select the three England garrison rows on the exact published A13 projection."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import stat
import tempfile

import replay


MANIFEST = "RELEASE-PROJECTION.json"
SCENE = replay.TARGET.as_posix()
PARENT_SCHEMA = "dlva-quarterly-ayyubids-sparse-projection/1"
PARENT_ID = "quarterly-ayyubids-1180-v1"
ID = "quarterly-ayyubids-england-garrisons-1180-v1"
SCHEMA = "dlva-a13-england-opening-garrison-selection/1"
MAIN = "11e81c1e1e94a0bfbe1a2f85f900a195152ee3a3"
SYSTEMS_RECIPE_SHA = "77c6bc956134e00bbf8625f125f5ac7454917b4fbc5726b81da5eea6f0eae3a0"
PARENT_PIN = (11157, "7f1bdeb38bacb5e135ec284f3b37b86c9703c91dd9e0d30aa316e9cc750fe9d8")
SUCCESSOR_PIN = (12005, '2948355e3bbeb5f81b1c17c2311c9c88cf75032220062d029690b209987dc7eb')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def identity(raw):
    return dict(zip(("bytes", "sha256"), replay.pin(raw)))


def scene_pin(inverse):
    return dict(zip(("bytes", "sha256"), replay.PINS["quarterly"][int(inverse)]))


def derived_manifest(parent, *, inverse=False):
    result = json.loads(encode(parent))
    scene = result["profiles"]["canonical_source"][SCENE]
    require(result["source_commit"] == MAIN and scene["after"] == scene_pin(inverse),
            "A13 source or Imperial result pin differs")
    if inverse:
        del result["england_garrison_parity"]
        result.update(schema=PARENT_SCHEMA, id=PARENT_ID)
    else:
        require(result["schema"] == PARENT_SCHEMA and result["id"] == PARENT_ID,
                "Expected the exact A13 release projection")
        result.update(schema=SCHEMA, id=ID)
        result["england_garrison_parity"] = {
            "authoring_parent": MAIN,
            "parent_manifest": dict(zip(("bytes", "sha256"), PARENT_PIN)),
            "profile": "quarterly",
            "target": SCENE,
            "prior_projected_scene": scene_pin(False),
            "projected_scene": scene_pin(True),
            "holdings": ["London", "York", "Rouen"],
            "systems_recipe_sha256": SYSTEMS_RECIPE_SHA,
            "native_activation": "NOT_RUN",
        }
    scene["after"] = scene_pin(not inverse)
    return result


def inventory(root, names):
    expected_dirs = {parent.as_posix() for name in names for parent in Path(name).parents
                     if parent != Path(".")}
    files, directories = set(), set()
    for path in root.rglob("*"):
        name = path.relative_to(root).as_posix()
        info = path.lstat()
        require(not getattr(info, "st_file_attributes", 0) & 0x400,
                f"Unexpected directory reparse point or file alias: {name}")
        if stat.S_ISDIR(info.st_mode):
            directories.add(name)
        else:
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
                    f"Expected an ordinary standalone file: {name}")
            files.add(name)
    require(files == names and directories == expected_dirs, "Unexpected A13 package path set")


def read_package(root, manifest):
    rows = manifest["profiles"]["canonical_source"]
    require(len(rows) == 9, "Expected exactly nine A13 paths")
    names = {"runtime-delta/" + name for name in rows}
    inventory(root, names | {MANIFEST})
    bodies = {}
    for name, row in rows.items():
        path = "runtime-delta/" + name
        body = replay.read(root, Path(path))
        require(identity(body) == row["after"], f"A13 payload moved or changed: {name}")
        bodies[path] = body
    return bodies


def package_inputs(root, *, inverse=False):
    source_pin, dest_pin = (SUCCESSOR_PIN, PARENT_PIN) if inverse else (PARENT_PIN, SUCCESSOR_PIN)
    raw = replay.read(root, MANIFEST)
    require(replay.pin(raw) == source_pin, "Exact A13 package manifest pin differs")
    current = json.loads(raw)
    bodies = read_package(root, current)
    path = "runtime-delta/" + SCENE
    original = bodies[path]
    patched = replay.replay(original, "quarterly", inverse=inverse)
    require(replay.replay(patched, "quarterly", inverse=not inverse) == original,
            "England scene does not round-trip")
    bodies[path] = patched
    receipt = encode(derived_manifest(current, inverse=inverse))
    require(replay.pin(receipt) == dest_pin, "Exact output manifest pin differs")
    return {**bodies, MANIFEST: receipt}


def output_paths(root, output):
    root, output = root.absolute(), output.absolute()
    require(root.resolve(strict=True) == root and root.is_dir()
            and output.resolve() == output and not output.exists()
            and not output.is_relative_to(root) and not root.is_relative_to(output),
            "Use distinct unaliased input and fresh output directories")
    return root, output


def write_package(output, bodies):
    with tempfile.TemporaryDirectory(prefix=".england-garrisons-", dir=output.parent) as temp:
        pending = Path(temp)
        for name, body in bodies.items():
            target = pending / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(body)
            require(target.read_bytes() == body, f"Scratch readback differs: {name}")
        output.mkdir()
        for child in pending.iterdir():
            child.rename(output / child.name)
    require(all((output / name).read_bytes() == body for name, body in bodies.items()),
            "Final output readback differs")


def stage(root, output, *, inverse=False):
    root, output = output_paths(root, output)
    actual = Path(replay.__file__).with_name("replay.py").read_bytes()
    require(sha256(actual).hexdigest() == SYSTEMS_RECIPE_SHA, "Reviewed Systems replay differs")
    write_package(output, package_inputs(root, inverse=inverse))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package-root", type=Path, required=True)
    parser.add_argument("--output-new", type=Path, required=True)
    parser.add_argument("--inverse", action="store_true")
    args = parser.parse_args()
    try:
        stage(args.package_root, args.output_new, inverse=args.inverse)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, f"REFUSED: {error}\n")
    print("Exact England garrison selection verified")


if __name__ == "__main__":
    main()
