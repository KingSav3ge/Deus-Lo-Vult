"""Replay a three-army compatibility repair on exact Imperial scene profiles."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

MAIN = "004c45365fe2aac56c2b14667a475b4351f393f6"
SCENE = Path("data/world/maps/campaign/imperial_campaign/descr_strat.txt")
SELECTED = Path("authoring/current-source36") / SCENE
PROFILES = {
    "main": (
        SELECTED, 2,
        (536304, "9d8abcdda65b9242aa9e8742cddcaba9b6596988fb5b92f42ae57798b0851dc5"),
        (536260, "90bab54246ba3bcb02ec151b0677719341866824b8980eefe543837e3124d6b8"),
    ),
    "main-quarterly-garrisons": (
        SCENE, 2,
        (536369, "c904c28edc66afaed56292e95f43069f420a4672508345e9381a91514fb7f109"),
        (536325, "dc2e4e5b4a0c3899b76af61a4e4141e04a725ae39db0ce8411946fa4aa52e606"),
    ),
    "msi": (
        SCENE, 3,
        (536952, "ed2737edf932710e35401e9a7f13b01ed0492ec87106d3500ca6b3a751179d80"),
        (536886, "03530ffdba35deb8ada8e126df8ce5767930a0b7a757accee3b6495e9d9c0d70"),
    ),
}
ACTORS = (
    b"Asad, general, male, age 20, x 2556, y 851",
    b"Asbat, general, male, age 20, x 2550, y 871",
    b"Jalaf, general, male, age 20, x 2350, y 878",
)
PREFIX = b"sub_faction almohads, "
ARMY = b"\narmy\nunit\t\tME Peasants\t\texp 0 armour 0 weapon_lvl 0\n\n"
FACTION = re.compile(rb"(?m)^faction[ \t]+([a-z_]+),[^\n]*\n")


def pin(body):
    return len(body), sha256(body).hexdigest()


def substitutions(body, actors, inverse):
    headers = list(FACTION.finditer(body))
    indices = [i for i, header in enumerate(headers) if header[1] == b"almohads"]
    if len(indices) != 1:
        raise ValueError("Expected one exact Almohad faction block")
    i = indices[0]
    start = headers[i].end()
    end = headers[i + 1].start() if i + 1 < len(headers) else len(body)
    block = body[start:end]
    illegal = re.findall(rb"(?m)^character[ \t]+sub_faction[^\n]*$", block)
    expected = [b"character\t" + PREFIX + actor for actor in actors]
    if illegal != ([] if inverse else expected):
        raise ValueError("Unexpected Almohad sub_faction rows")
    for actor in actors:
        plain = b"\ncharacter\t" + actor + ARMY
        prefixed = b"\ncharacter\t" + PREFIX + actor + ARMY
        old, new = (plain, prefixed) if inverse else (prefixed, plain)
        if block.count(old) != 1 or new in block:
            raise ValueError("Expected one exact actor and retained army")
        block = block.replace(old, new, 1)
    return body[:start] + block + body[end:]


def replay(body, profile, *, inverse=False):
    _, count, before, after = PROFILES[profile]
    expected, result = (after, before) if inverse else (before, after)
    if pin(body) != expected:
        raise ValueError("Wrong exact input for selected profile and direction")
    output = substitutions(body, ACTORS[:count], inverse)
    if pin(output) != result:
        raise ValueError("Projected output pin differs")
    if substitutions(output, ACTORS[:count], not inverse) != body:
        raise ValueError("Exact inverse differs")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True, choices=PROFILES)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--output-new", type=Path)
    parser.add_argument("--inverse", action="store_true")
    args = parser.parse_args()
    relative = PROFILES[args.profile][0]
    try:
        root = args.source_root.resolve(strict=True)
        path = root / relative
        if path.resolve(strict=True) != path or not path.is_file():
            raise ValueError("Expected the regular unaliased scene at the profile path")
        body = path.read_bytes()
        output = replay(body, args.profile, inverse=args.inverse)
        if args.output_new is not None:
            stage = args.output_new.absolute()
            if (stage.resolve() != stage or stage == root or root in stage.parents
                    or "steamapps" in {p.casefold() for p in stage.parts}):
                raise ValueError("Output must be in a new unaliased scratch tree outside Steam and the input root")
            stage.mkdir()
            target = stage / relative
            target.parent.mkdir(parents=True)
            with target.open("xb") as stream:
                stream.write(output)
            if target.read_bytes() != output:
                raise ValueError("Scratch output readback differs")
    except (OSError, ValueError) as error:
        parser.exit(1, f"HOLD: {error}\n")
    print(json.dumps({"profile": args.profile, "path": relative.as_posix(), "rows": PROFILES[args.profile][1],
                      "direction": "inverse" if args.inverse else "forward",
                      "input": pin(body), "output": pin(output)}, indent=2))


if __name__ == "__main__":
    main()
