"""Check, apply, or reverse the four-file DLVA menu patch."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parent
MOD = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180")
ORDER = (
    "data/menu/dlva_menu_controls.tga",
    "data/menu/_m2_grand_campaign_panels.tga",
    "data/menu/_m2_border_cb.tga",
    "data/menu/mtw2.lnt",
)


def digest(content):
    return None if content is None else hashlib.sha256(content).hexdigest()


def read(path):
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def paths_for(mod):
    root = mod.resolve(strict=True)
    if root != mod.absolute():
        raise ValueError(f"The mod location resolves through an alias: {mod}")
    paths = {}
    for name in ORDER:
        path = root / name
        if path.is_symlink() or path.resolve() != path or path.parent.resolve(strict=True) != path.parent:
            raise ValueError(f"Menu file resolves outside its expected location: {path}")
        paths[name] = path
    return paths


def game_closed():
    result = subprocess.check_output(["tasklist.exe", "/FO", "CSV", "/NH"], text=True)
    return not any(f'"{name}.exe"' in result.lower() for name in ("m2ex", "medieval2", "kingdoms"))


def replace(path, before, after):
    if read(path) != before:
        raise RuntimeError(f"Menu file changed during install: {path}")
    if after is None:
        path.unlink()
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".dlva-menu-", delete=False) as temporary:
        sibling = Path(temporary.name)
        temporary.write(after)
    try:
        if before is not None:
            shutil.copymode(path, sibling)
            os.replace(sibling, path)
        else:
            # Windows rename does not overwrite an intervening file at a new target.
            sibling.rename(path)
    finally:
        sibling.unlink(missing_ok=True)


def run(mode, mod, packet=ROOT):
    paths = paths_for(mod)
    pins = json.loads((packet / "manifest.json").read_text(encoding="utf-8"))
    if set(pins) != set(ORDER):
        raise ValueError("Patch manifest contains an unexpected file set.")
    original = {name: read(packet / "baseline" / name) for name in ORDER}
    revised = {name: read(packet / "candidate" / name) for name in ORDER}
    for name in ORDER:
        if revised[name] is None or pins[name] != {"before": digest(original[name]), "after": digest(revised[name])}:
            raise ValueError(f"Local menu patch files fail their manifest: {name}")

    reverse = mode == "rollback"
    expected, target = (revised, original) if reverse else (original, revised)
    for name in ORDER:
        if read(paths[name]) != expected[name]:
            raise ValueError(f"Live file does not match the {mode} baseline: {name}")
    if mode == "check":
        return
    if mod == MOD and not game_closed():
        raise RuntimeError("Close M2EX before changing its front-end assets.")

    changed = []
    try:
        for name in (reversed(ORDER) if reverse else ORDER):
            replace(paths[name], expected[name], target[name])
            changed.append(name)
        if any(read(paths[name]) != target[name] for name in ORDER):
            raise RuntimeError("Menu file readback failed.")
    except BaseException:
        for name in reversed(changed):
            replace(paths[name], target[name], expected[name])
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "apply", "rollback"))
    args = parser.parse_args()
    run(args.action, MOD)
    print(f"{args.action}: all four menu paths verified.")
    if args.action != "check":
        now = datetime.now(timezone.utc)
        (ROOT / f"{args.action.upper()}-{now:%Y%m%dT%H%M%SZ}.json").write_text(
            json.dumps({
                "action": args.action,
                "utc": now.isoformat(),
                "mod": str(MOD),
                "files": json.loads((ROOT / "manifest.json").read_text(encoding="utf-8")),
            }, indent=2) + "\n", encoding="utf-8",
        )


if __name__ == "__main__":
    main()
