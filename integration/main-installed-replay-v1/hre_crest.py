"""Generate the four original imperial-eagle FE48 textures."""

import argparse
import struct
from pathlib import Path


SIZE = 59
FE48 = "data/menu/symbols/fe_buttons_48"
STATES = {"normal": "", "grey": "_grey", "roll": "_roll", "select": "_select"}
HEADER = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, SIZE, SIZE, 32, 8)
FOOTER = bytes(8) + b"TRUEVISION-XFILE.\x00"

OUTER = [(13, 14), (35, 10), (50, 7), (65, 10), (87, 14), (83, 49),
         (79, 64), (70, 76), (50, 94), (30, 76), (21, 64), (17, 49)]
FIELD = [(20, 20), (50, 14), (80, 20), (77, 49), (73, 62), (65, 73),
         (50, 86), (35, 73), (27, 62), (23, 49)]
LEFT_WING = [(49, 42), (43, 42), (39, 35), (34, 36), (26, 29), (26, 38),
             (31, 45), (27, 42), (29, 51), (34, 55), (31, 49), (33, 58),
             (39, 62), (36, 54), (42, 60), (42, 53), (47, 56)]
RIGHT_WING = [(100 - x, y) for x, y in LEFT_WING]
EAGLE = [(48, 26), (54, 26), (58, 29), (54, 35), (54, 43), (57, 52),
         (54, 62), (56, 72), (53, 70), (50, 76), (47, 70), (44, 72),
         (46, 62), (43, 52), (47, 42), (48, 33), (43, 33), (41, 30)]
BEAK = [(44, 28), (40, 30), (42, 34), (45, 32)]
LEFT_CLAW = [(46, 56), (44, 64), (39, 65), (37, 68), (42, 68), (42, 70), (45, 68), (48, 63)]
RIGHT_CLAW = [(100 - x, y) for x, y in LEFT_CLAW]
PALETTES = {
    # Rim, gold, shaded gold, black bird, beak and feet.
    "normal": ((115, 71, 31), (232, 184, 73), (207, 151, 48), (31, 27, 28), (129, 40, 35)),
    "grey": ((91, 91, 91), (164, 164, 164), (142, 142, 142), (48, 48, 48), (80, 80, 80)),
    "roll": ((193, 124, 53), (249, 208, 109), (224, 175, 69), (30, 25, 25), (162, 48, 38)),
    "select": ((244, 204, 115), (255, 223, 139), (232, 188, 92), (35, 28, 24), (149, 39, 33)),
}


def path_for(state):
    return f"{FE48}/symbol48_holy_roman_empire{STATES[state]}.tga"


def inside(x, y, polygon):
    hit = False
    previous = polygon[-1]
    for current in polygon:
        ax, ay = previous
        bx, by = current
        if (ay > y) != (by > y) and x < ax + (bx - ax) * (y - ay) / (by - ay):
            hit = not hit
        previous = current
    return hit


def sample(x, y, palette):
    if not inside(x, y, OUTER):
        return None
    rim, gold, shade, eagle, claws = palette
    if not inside(x, y, FIELD):
        return rim
    if any(inside(x, y, p) for p in (BEAK, LEFT_CLAW, RIGHT_CLAW)):
        return claws
    if any(inside(x, y, p) for p in (EAGLE, LEFT_WING, RIGHT_WING)):
        return eagle
    return gold if x <= 50 else shade


def render(state):
    pixels = bytearray()
    for y in range(SIZE - 1, -1, -1):
        for x in range(SIZE):
            colors = []
            for j in (0.125, 0.375, 0.625, 0.875):
                for i in (0.125, 0.375, 0.625, 0.875):
                    rgb = sample((x + i) * 100 / SIZE, (y + j) * 100 / SIZE, PALETTES[state])
                    if rgb is not None:
                        colors.append(rgb)
            if not colors:
                pixels.extend(bytes(4))
                continue
            bgra = [round(sum(rgb[c] for rgb in colors) / len(colors)) for c in (2, 1, 0)]
            pixels.extend((*bgra, round(255 * len(colors) / 16)))
    return HEADER + pixels + FOOTER


def generate(directory):
    directory.mkdir(exist_ok=False)
    for state in STATES:
        target = directory / path_for(state)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(render(state))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new-scratch-output", type=Path, required=True)
    args = parser.parse_args()
    generate(args.new_scratch_output)
