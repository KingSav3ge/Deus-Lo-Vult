"""Stage exact England opening-roster parity on the two reviewed Main scenes."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re


TARGET = Path("data/world/maps/campaign/imperial_campaign/descr_strat.txt")
SELECTED = Path("authoring/current-source36") / TARGET
QUARTERLY = Path("quarterly") / TARGET
CADENCE = Path("integration/quarterly-spring-cadence-v1/replay.py")
CADENCE_SHA = "23cd4048ed97a4fc26c46a419590d16e5fb8cad25324f94da71d020940c18f3c"
OLD, NEW = b"Peasants", b"Town Militia"
PINS = {
    "selected": (
        (536304, "9d8abcdda65b9242aa9e8742cddcaba9b6596988fb5b92f42ae57798b0851dc5"),
        (536316, "f3d979107bee98c5876a83a327bc7ee3cd48188f521197c497de14a8e77108c8"),
    ),
    "quarterly": (
        (536357, "ca1476ba2dc85bcbe6ec87f49e2002ef43d16d3cff1e5fcf1bc475406739ca0e"),
        (536369, "c904c28edc66afaed56292e95f43069f420a4672508345e9381a91514fb7f109"),
    ),
}
COMPANIES = (
    ("London", b"Henry of_Normandy, named character, male, leader, age 47, x 2330, y 1127",
     7, b"\t\t\t\t"),
    ("York", b"Roger, general, male, age 30, x 2302, y 1168", 2, b"\t\t"),
    ("Rouen", b"Henry, general, male, age 30, x 2358, y 1091", 2, b"\t\t"),
)


def pin(body):
    return len(body), sha256(body).hexdigest()


def unit(name, spacing):
    return b"unit\t\t" + name + spacing + b"exp 0 armour 0 weapon_lvl 0"


def change_companies(body, old, new):
    england = list(re.finditer(rb"(?m)^faction england, balanced smith\n", body))
    if len(england) != 1:
        raise ValueError("Expected one exact England opening block")
    start = england[0].end()
    end = body.index(b"\nfaction ", start)
    section = body[start:end]
    for city, actor, total, spacing in COMPANIES:
        header = b"character\t" + actor + b"\narmy\n"
        if section.count(b"\n" + header) != 1:
            raise ValueError(f"Wrong actor or army at {city}")
        army_start = section.index(b"\n" + header) + len(header) + 1
        army_end = section.index(b"\n\n", army_start)
        lines = section[army_start:army_end].split(b"\n")
        if (len(lines) != total or not all(line.startswith(b"unit\t\t") for line in lines)
                or lines[-2:] != [unit(OLD, spacing), unit(old, spacing)]):
            raise ValueError(f"Wrong company order, count or upgrades at {city}")
        last = len(lines[-1])
        section = section[:army_end - last] + unit(new, spacing) + section[army_end:]
    return body[:start] + section + body[end:]


def replay(body, profile, *, inverse=False):
    before, after = PINS[profile][::-1] if inverse else PINS[profile]
    if pin(body) != before:
        raise ValueError(f"Exact {profile} input pin differs")
    result = change_companies(body, NEW, OLD) if inverse else change_companies(body, OLD, NEW)
    if pin(result) != after:
        raise ValueError(f"Exact {profile} output pin differs")
    return result


def read(root, name):
    path = root / name
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError(f"Expected an unaliased regular file: {name}")
    return path.read_bytes()


def plan(root):
    source = read(root, SELECTED)
    selected = replay(source, "selected")
    producer = read(root, CADENCE)
    if sha256(producer).hexdigest() != CADENCE_SHA:
        raise ValueError("Reviewed quarterly producer differs")
    namespace = {"__name__": "reviewed_quarterly_cadence"}
    exec(compile(producer, str(CADENCE), "exec"), namespace)
    cadence = namespace["replay"]
    quarterly_before = cadence(source)
    quarterly = replay(quarterly_before, "quarterly")
    if (replay(selected, "selected", inverse=True) != source
            or replay(quarterly, "quarterly", inverse=True) != quarterly_before
            or cadence(quarterly_before, inverse=True) != source):
        raise ValueError("Exact source/projection inverse differs")
    return {SELECTED: selected, QUARTERLY: quarterly}


def run(root, output=None, *, inverse=False):
    root = root.resolve(strict=True)
    if inverse:
        bodies = {
            SELECTED: replay(read(root, SELECTED), "selected", inverse=True),
            QUARTERLY: replay(read(root, QUARTERLY), "quarterly", inverse=True),
        }
    else:
        bodies = plan(root)
    if output is not None:
        output = output.absolute()
        if output.resolve() != output:
            raise ValueError("Output path has an alias")
        if output == root or root in output.parents:
            raise ValueError("Output must be outside the input tree")
        output.mkdir()
        for name, body in bodies.items():
            path = output / name
            path.parent.mkdir(parents=True)
            with path.open("xb") as stream:
                stream.write(body)
            if read(output, name) != body:
                raise ValueError(f"Staged readback differs: {name}")
    return {name.as_posix(): dict(zip(("bytes", "sha256"), pin(body)))
            for name, body in bodies.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--output-new", type=Path)
    parser.add_argument("--inverse", action="store_true")
    args = parser.parse_args()
    try:
        receipt = run(args.source_root, args.output_new, inverse=args.inverse)
    except (OSError, ValueError) as error:
        parser.exit(1, f"HOLD: {error}\n")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
