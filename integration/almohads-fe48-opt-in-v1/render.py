"""Render the exact original four-state Almohad FE48 artwork in memory."""

import original_normal as normal


DIRECTORY = "data/menu/symbols/fe_buttons_48"
SUFFIX = {"normal": "", "grey": "_grey", "roll": "_roll", "select": "_select"}
# Map the four original shades in rim / chevrons / left field / right field order.
ORIGINAL_COLORS = ((37, 48, 45), (251, 208, 82), (39, 130, 115), (24, 108, 104))
COLORS = {
    "grey": ((45, 45, 45), (165, 165, 165), (103, 103, 103), (87, 87, 87)),
    "roll": ((164, 129, 55), (255, 233, 149), (66, 171, 150), (43, 144, 135)),
    "select": ((251, 203, 89), (255, 230, 145), (31, 112, 104), (20, 87, 84)),
}
INSET = ((59, 53), (118, 40), (177, 53), (167, 139), (150, 164),
         (118, 192), (86, 164), (69, 139))


def relative(state):
    return f"{DIRECTORY}/symbol48_almohads{SUFFIX[state]}.tga"


def render_variant(state):
    palette = dict(zip(ORIGINAL_COLORS, COLORS[state], strict=True))
    pixels = bytearray()
    for y in range(normal.SIZE - 1, -1, -1):
        for x in range(normal.SIZE):
            colors = []
            for j in range(4):
                for i in range(4):
                    px, py = 4*x + i, 4*y + j
                    original = normal.sample(px, py)
                    if original is None:
                        continue
                    color = palette[original]
                    # Add a second fine line inside the selected gold rim.
                    if (state == "select" and original in ORIGINAL_COLORS[2:]
                            and not normal.inside(px, py, INSET)):
                        color = (166, 140, 60)
                    colors.append(color)
            total = len(colors)
            if total == 0:
                pixels.extend(bytes(4))
                continue
            bgra = [(sum(color[k] for color in colors) + total//2)//total for k in (2,1,0)]
            pixels.extend((*bgra, (255*total + 8)//16))
    return normal.HEADER + pixels + normal.FOOTER


def render(state):
    if state == "normal":
        result = normal.render()
        if normal.body_pin(result) != normal.PIN:
            raise ValueError("Previously sealed original normal image differs")
        return result
    return render_variant(state)
