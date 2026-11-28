"""Build the reviewed quarterly 1180 selection with England's three starting garrisons."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import stage_a13
import stage_almohads
import stage_custom_battles


MAIN = "004c45365fe2aac56c2b14667a475b4351f393f6"
COMPOSER = Path("integration/quarterly-ayyubids-selection-v1/compose.py")


def source_head(root):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()

    stage_a13.require(Path(git("rev-parse", "--show-toplevel")).resolve() == root,
                      "Use the root of the DLVA checkout")
    head = git("rev-parse", "HEAD")
    ancestor = subprocess.run(
        ["git", "-C", str(root), "merge-base", "--is-ancestor", MAIN, head], capture_output=True)
    stage_a13.require(ancestor.returncode == 0, "Source checkout lacks the reviewed Main baseline")
    return head


def build(root, output, *, scratch_parent=None, almohad_compat=False,
          custom_battle_catalogue=False, custom_battle_map_root=None):
    root, output = root.absolute(), output.absolute()
    scratch_parent = output.parent if scratch_parent is None else scratch_parent.absolute()
    stage_a13.require(root.resolve(strict=True) == root and root.is_dir()
                      and output.resolve() == output and not output.exists()
                      and output.parent.is_dir()
                      and not output.is_relative_to(root) and not root.is_relative_to(output),
                      "Use an unaliased source root and a fresh output outside it")
    stage_a13.require(scratch_parent.resolve(strict=True) == scratch_parent
                      and scratch_parent.is_dir() and not scratch_parent.is_relative_to(root),
                      "Use an unaliased scratch directory outside the source root")
    stage_a13.require(custom_battle_catalogue or custom_battle_map_root is None,
                      "Receiver map verification requires the custom battle catalogue")
    if almohad_compat or custom_battle_catalogue:
        stage_a13.require("steamapps" not in {part.casefold() for part in (*output.parts, *scratch_parent.parts)},
                          "Use a scratch output and workspace outside Steam")
    if custom_battle_map_root is not None:
        stage_a13.require(not scratch_parent.is_relative_to(custom_battle_map_root.resolve()),
                          "Use scratch space outside the receiver map")
    head = source_head(root)
    composer = root / COMPOSER
    stage_a13.require(composer.resolve(strict=True) == composer and composer.is_file(),
                      "Expected the checked-in quarterly composer")
    with TemporaryDirectory(prefix="dlva-playable-1180-", dir=scratch_parent) as temporary:
        work = Path(temporary)
        parent = work / "a13"
        environment = {**os.environ, "TMPDIR": temporary, "TMP": temporary, "TEMP": temporary}
        subprocess.run([sys.executable, "-B", str(composer), "--root", str(root),
                        "--output-new", str(parent), "--scratch-parent", str(work),
                        "--historical-a13-receipt"],
                       check=True, stdout=subprocess.DEVNULL, env=environment)
        stage_a13.require(source_head(root) == head, "Source head changed during composition")
        projection = stage_a13.ID
        final_playable = work / "playable-with-options" if custom_battle_catalogue else output
        if almohad_compat:
            playable = work / "playable"
            stage_a13.stage(parent, playable)
            stage_almohads.stage(playable, final_playable)
            projection = stage_almohads.ID
        else:
            stage_a13.stage(parent, final_playable)
        if custom_battle_catalogue:
            projection = stage_custom_battles.stage(final_playable, output, receiver_map=custom_battle_map_root)
    result = {"source_git_head": head, "projection": projection}
    if custom_battle_catalogue:
        result["receiver_map_verified"] = custom_battle_map_root is not None
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output-new", type=Path, required=True)
    parser.add_argument("--scratch-parent", type=Path)
    parser.add_argument("--almohad-compat", action="store_true",
                        help="Apply the two reviewed source-profile Almohad qualifier removals")
    parser.add_argument("--custom-battle-catalogue", action="store_true",
                        help="Stage the 20 reviewed B20 locations and their original previews")
    parser.add_argument("--custom-battle-map-root", type=Path,
                        help="Optionally verify the exact B20 map inputs in a local map base directory")
    args = parser.parse_args()
    try:
        result = build(args.root, args.output_new, scratch_parent=args.scratch_parent,
                       almohad_compat=args.almohad_compat, custom_battle_catalogue=args.custom_battle_catalogue,
                       custom_battle_map_root=args.custom_battle_map_root)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        parser.exit(2, f"REFUSED: {error}\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
