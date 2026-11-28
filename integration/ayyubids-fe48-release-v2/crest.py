"""Rasterize an original citadel emblem as four 59 × 59 FE48 images."""

import struct

FE48 = "data/menu/symbols/fe_buttons_48"
STATES = {"normal": "", "grey": "_grey", "roll": "_roll", "select": "_select"}
SIZE = 59
HEADER = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, SIZE, SIZE, 32, 8)
FOOTER = bytes(8) + b"TRUEVISION-XFILE.\0"

# Coordinates use quarter-pixel units. The motif is an original game emblem
# using the selected faction's gold and a limestone gate flanked by round towers.
OUTER = ((30, 32), (64, 24), (118, 18), (172, 24), (206, 32),
         (198, 116), (186, 156), (162, 188), (118, 218),
         (74, 188), (50, 156), (38, 116))
INNER = ((39, 40), (68, 32), (118, 27), (168, 32), (197, 40),
         (189, 114), (178, 152), (156, 181), (118, 207),
         (80, 181), (58, 152), (47, 114))
PALETTES = {
    # Rim, field, field shadow, limestone, tower shade, gate and arrow slits.
    "normal": ((221,176,69), (84,39,63), (64,27,46), (251,227,164), (198,152,85), (45,23,41)),
    "grey": ((138,138,138), (59,59,59), (47,47,47), (190,190,190), (145,145,145), (35,35,35)),
    "roll": ((251,206,99), (126,60,86), (91,37,63), (255,241,194), (230,178,103), (60,26,53)),
    "select": ((255,231,152), (79,31,52), (56,20,40), (255,246,210), (219,159,83), (41,16,35)),
}


def target(state):
    return f"{FE48}/symbol48_ayyubids{STATES[state]}.tga"


def inside(x, y, vertices):
    result = False
    x0, y0 = vertices[-1]
    for x1, y1 in vertices:
        if (y0 > y) != (y1 > y):
            cross = (x - x0) * (y1 - y0) - (x1 - x0) * (y - y0)
            result ^= cross < 0 if y1 > y0 else cross > 0
        x0, y0 = x1, y1
    return result


def arch(x, y):
    return abs(x - 118) <= 21 and (133 <= y or (x - 118)**2 + (y - 133)**2 <= 21**2)


def sample(x, y):
    if not inside(x, y, OUTER):
        return None
    if not inside(x, y, INNER):
        return 0
    if 59 <= x <= 177 and 95 <= y <= 166:
        side = abs(x - 118)
        center_wall = side <= 30 and y >= 105
        round_tower = 24 <= side <= 57 and ((side - 40)**2 + max(105 - y, 0)**2 <= 17**2)
        if center_wall or round_tower:
            if (y >= 111 and arch(x, y)) or (119 <= y <= 135 and 37 <= side <= 42):
                return 5
            return 4 if y >= 159 or side >= 52 else 3
    return 1 if x + (y - 28)//4 < 144 else 2


def render(state):
    palette = PALETTES[state]
    pixels = bytearray()
    for y in range(SIZE - 1, -1, -1):
        for x in range(SIZE):
            colors = [palette[index] for dy in range(4) for dx in range(4)
                      if (index := sample(4*x + dx, 4*y + dy)) is not None]
            if not colors:
                pixels.extend(bytes(4))
                continue
            count = len(colors)
            bgra = [(sum(color[i] for color in colors) + count//2)//count for i in (2,1,0)]
            pixels.extend((*bgra, (255*count + 8)//16))
    return HEADER + pixels + FOOTER
