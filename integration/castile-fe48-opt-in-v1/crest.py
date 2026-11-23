"""Original Castile castle geometry and rasterizer for the four FE48 states."""

import struct


SIZE = 59
FE48 = "data/menu/symbols/fe_buttons_48"
STATES = {"normal": "", "grey": "_grey", "roll": "_roll", "select": "_select"}
HEADER = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, SIZE, SIZE, 32, 8)
FOOTER = bytes(8) + b"TRUEVISION-XFILE.\x00"
SHIELD = [(13, 15), (50, 7), (87, 15), (84, 48), (80, 64), (68, 79),
          (50, 94), (32, 79), (20, 64), (16, 48)]
FIELD = [(19, 20), (50, 13), (81, 20), (78, 47), (74, 61), (64, 74),
         (50, 86), (36, 74), (26, 61), (22, 47)]
PALETTES = {
    # Rim, red, shaded red, stone, shadow, and aperture.
    "normal": ((153, 102, 51), (150, 27, 41), (111, 16, 32), (246, 196, 82), (194, 127, 45), (45, 34, 52)),
    "grey": ((100, 100, 100), (74, 74, 74), (58, 58, 58), (180, 180, 180), (142, 142, 142), (48, 48, 48)),
    "roll": ((235, 177, 83), (183, 45, 59), (140, 25, 42), (255, 221, 122), (222, 154, 58), (46, 33, 51)),
    "select": ((255, 220, 131), (163, 26, 50), (119, 18, 43), (255, 229, 142), (226, 157, 65), (46, 27, 47)),
}


def target(state):
    return f"{FE48}/symbol48_castile{STATES[state]}.tga"


def inside(x, y, vertices):
    odd = False
    xa, ya = vertices[-1]
    for xb, yb in vertices:
        if (ya > y) != (yb > y) and x < xa + (xb - xa) * (y - ya) / (yb - ya):
            odd = not odd
        xa, ya = xb, yb
    return odd


def tower(x, y, left, top, width):
    if not (left <= x < left + width and top <= y < 68):
        return False
    if y >= top + 5:
        return True
    return int(5 * (x - left) // width) % 2 == 0


def sample(x, y, palette):
    if not inside(x, y, SHIELD):
        return None
    rim, red, shade, stone, shadow, aperture = palette
    if not inside(x, y, FIELD):
        return rim
    towers = ((28, 39, 14), (43, 27, 14), (58, 39, 14))
    if (28 <= x < 72 and 53 <= y < 69) or any(tower(x, y, *spec) for spec in towers):
        if 45 <= x < 55 and 58 <= y < 69:
            return aperture
        if 47.5 <= x < 52.5 and 55.5 <= y < 58:
            return aperture
        if any(left + 5 <= x < left + 9 and top + 11 <= y < top + 17 for left, top, _ in towers):
            return aperture
        if 67 <= y < 69 or any(left + width - 2.5 <= x < left + width and top + 6 <= y < 67
                              for left, top, width in towers):
            return shadow
        return stone
    return red if x <= 50 else shade


def render(state):
    pixels = bytearray()
    for y in range(SIZE - 1, -1, -1):
        for x in range(SIZE):
            samples = [
                color
                for j in (0.125, 0.375, 0.625, 0.875)
                for i in (0.125, 0.375, 0.625, 0.875)
                if (color := sample((x + i) * 100 / SIZE, (y + j) * 100 / SIZE, PALETTES[state])) is not None
            ]
            if samples:
                bgra = [round(sum(rgb[c] for rgb in samples) / len(samples)) for c in (2, 1, 0)]
                pixels.extend((*bgra, round(255 * len(samples) / 16)))
            else:
                pixels.extend(bytes(4))
    return HEADER + pixels + FOOTER
