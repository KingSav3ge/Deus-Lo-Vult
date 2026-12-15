"""Build the DLVA Religious War front-end refresh from the approved local art."""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parent
ART = ROOT.parent / "fe-palette-20261205"
MOD = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180")
LAYOUT = "data/menu/mtw2.lnt"
BOOK = "data/menu/_m2_border.tga"
BATTLE_BOOK = "data/menu/_m2_border_cb.tga"
PICKER = "data/menu/_m2_grand_campaign_panels.tga"
CONTROLS = "data/menu/dlva_menu_controls.tga"
FACTION_PAGE = "ImpCam_choose_faction"
STOCK_FACTION_SLOTS = 21
FACTION_CONTROLLER = "campaign_factin_select_controller_proxy"
STOCK_LAYOUT_SHA = "25ec4467b237902a77bdef8d791bc88c7c38a0172c5118f91307ee0159a7ba48"
# Exact live files inspected for this patch. The book is a read-only input.
EXPECTED = {
    LAYOUT: "cf558a2ccfcdc4ce0d89e0cc25724b479326a1a77346562d905e757f838bb559",
    BOOK: "39114b25c564516843ba68e58e4193d8b24ca4709f65ba6a430dc7eb469a3df4",
    BATTLE_BOOK: "4a8e4ad97efee49bf2a05b2f40eb16d9f17b399c319573af3762e55cfc403414",
    PICKER: "d0c05fd3e58349471a966ddbfd7156dd1879fbdabf615585ae8389167353d692",
}

MAIN = {
    "main_menu_singleplayer": (77, 207, "primary", "Start New Campaign"),
    "main_menu_continue": (77, 264, "standard", "Continue Campaign"),
    "main_menu_load_game": (77, 321, "standard", "Load Campaign"),
    "main_menu_multiplayer": (557, 207, "standard", "Multiplayer"),
    "Main_menu_options2": (557, 264, "standard", "Options"),
    "main_menu_quit2": (557, 321, "standard", "Leave Realm"),
}
NEW = {
    "new_game_prologue": (77, 207, "standard", "Tutorial"),
    "new_game_imperial_campaign": (77, 264, "primary", "Main Campaign"),
    "new_game_provincial_campaign": (77, 321, "muted", "Custom Campaign"),
    "new_game_custom_battle": (557, 207, "standard", "Custom Battle"),
    "new_game_quick_battle": (557, 264, "standard", "Quick Battle"),
}

STATES = {
    "standard": {
        "enabled": ((58, 39, 30), (121, 86, 53), (159, 113, 64)),
        "highlighted": ((81, 49, 34), (186, 129, 68), (229, 177, 100)),
        "selected": ((43, 25, 21), (149, 96, 51), (199, 140, 75)),
        "disabled": ((45, 40, 33), (97, 79, 54), (117, 99, 72)),
    },
    "primary": {
        "enabled": ((75, 36, 29), (161, 111, 60), (213, 156, 85)),
        "highlighted": ((98, 48, 33), (207, 143, 76), (241, 188, 102)),
        "selected": ((57, 27, 22), (170, 105, 55), (211, 148, 80)),
        "disabled": ((45, 40, 33), (97, 79, 54), (117, 99, 72)),
    },
}
ACTIVE_STATES = ("enabled", "highlighted", "selected")

spec = importlib.util.spec_from_file_location("dlva_tga", ART / "tga.py")
tga = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tga)


def sha(content):
    return hashlib.sha256(content).hexdigest()


def lnt_single(source, tag, name):
    pattern = rf"(?ms)^[ \t]*<{tag}>{re.escape(name)}[ \t]*\n.*?^[ \t]*</{tag}>[ \t]*\n"
    parts = list(re.finditer(pattern, source))
    if len(parts) != 1:
        raise ValueError(f"Expected one {tag} {name}, found {len(parts)}")
    return parts[0][0]


def plate(image, box, fill, edge, inner, cut=5, alpha=255):
    x0, y0, x1, y1 = box
    vertices = [(x0 + cut, y0), (x1 - cut, y0), (x1, y0 + cut), (x1, y1 - cut),
                (x1 - cut, y1), (x0 + cut, y1), (x0, y1 - cut), (x0, y0 + cut)]
    mask = Image.new("L", (x1 - x0 + 1, y1 - y0 + 1))
    ImageDraw.Draw(mask).polygon([(x - x0, y - y0) for x, y in vertices], fill=alpha)
    yy, xx = np.indices((mask.height, mask.width))
    value = 6 - 12 * yy / max(mask.height - 1, 1)
    value += 3 * np.exp(-((xx - (mask.width - 1) / 2) / (mask.width * 0.34)) ** 2)
    value += np.random.default_rng(71).normal(0, 1.7, yy.shape)
    surface = np.clip(np.array(fill, dtype=float)[None, None, :] + value[..., None], 0, 255)
    patch = Image.fromarray(surface.astype(np.uint8)).convert("RGBA")
    patch.putalpha(mask)
    image.alpha_composite(patch, (x0, y0))

    draw = ImageDraw.Draw(image)
    draw.line(vertices + vertices[:1], fill=(*edge, 255), width=1)
    draw.line([(x0 + cut + 2, y0 + 3), (x1 - cut - 2, y0 + 3)], fill=(*inner, 255))
    draw.line([(x0 + cut + 2, y1 - 3), (x1 - cut - 2, y1 - 3)], fill=(*inner, 255))


def button(variant, state, arrow=None):
    wide = arrow is None
    width, height = (390, 44) if wide else (136, 29)
    image = Image.new("RGBA", (width, height))
    fill, edge, metal = STATES[variant if variant != "muted" else "standard"][
        state if variant != "muted" else "disabled"
    ]
    plate(image, (3, 2, width - 4, height - 4), fill, edge, tuple(int(c * 0.66) for c in metal))
    draw = ImageDraw.Draw(image)
    y = (height - 2) // 2
    if wide:
        for x in (23, width - 24):
            draw.line([(x - 6, y), (x, y - 6), (x + 6, y), (x, y + 6), (x - 6, y)], fill=metal)
            draw.polygon([(x - 2, y), (x, y - 2), (x + 2, y), (x, y + 2)], fill=metal)
    else:
        # Native Back/Start strings sit off-center to leave room for arrowheads.
        x, direction = (19, -1) if arrow == "back" else (width - 17, 1)
        draw.line([(x - 4 * direction, y - 4), (x + direction, y),
                   (x - 4 * direction, y + 4)], fill=metal, width=2)
    return image


def picker():
    image = Image.new("RGBA", (1018, 463))
    rule = (124, 88, 54)
    trim = (89, 62, 42)
    # The large left opening is the campaign art viewport. Keep the book visible there.
    plate(image, (5, 0, 419, 288), (32, 24, 19), rule, trim, alpha=48)
    plate(image, (5, 292, 198, 391), (49, 34, 26), rule, trim, alpha=235)
    plate(image, (203, 292, 419, 391), (40, 29, 23), rule, trim, alpha=241)
    plate(image, (432, 0, 720, 38), (69, 41, 31), rule, trim)
    plate(image, (432, 41, 720, 391), (37, 27, 22), rule, trim, alpha=243)
    plate(image, (734, 0, 1009, 203), (44, 31, 24), rule, trim, alpha=242)
    plate(image, (734, 209, 1009, 391), (44, 31, 24), rule, trim, alpha=242)
    for y0, y1 in ((37, 60), (116, 139), (219, 241)):
        plate(image, (754, y0, 989, y1), (65, 38, 28), (102, 65, 39), (79, 51, 34))
    for left, right in ((0, 200), (206, 406), (412, 611)):
        plate(image, (left, 414, right, 461), (55, 37, 27), rule, trim)
    for left, top, right, bottom in ((618, 414, 815, 437), (618, 438, 815, 461), (823, 414, 1017, 437)):
        plate(image, (left, top, right, bottom), (55, 37, 27), rule, trim)
    return image


def texture_and_objects(entries, aliases):
    filename = Path(CONTROLS).name
    blocks = [f"<texture>{filename}", "  <path>textures</path>"]
    for name, (x, y, w, h) in entries.items():
        blocks.extend([f"  <region>{name}", f"    <left>{x}</left>", f"    <top>{y}</top>",
                       f"    <right>{x+w}</right>", f"    <bottom>{y+h}</bottom>", "  </region>"])
    blocks.append("</texture>")
    objects = {}
    for name, bindings in aliases.items():
        lines = [f"<UI object>{name}", "  <type>push_button</type>"]
        for state, sprite in bindings.items():
            lines.extend([f"  <UI region>{state}", f"    <page>{filename}</page>",
                          f"    <region>{sprite}</region>", "  </UI region>"])
        objects[name] = "\n".join(lines + ["</UI object>", ""])
    return "\n".join(blocks) + "\n", objects


def artwork():
    atlas = Image.new("RGBA", (512, 512))
    entries = {}
    aliases = {}
    for index, variant in enumerate(("standard", "primary")):
        bindings = {}
        for i, state in enumerate((*ACTIVE_STATES, "disabled") if variant == "standard" else ACTIVE_STATES):
            name = f"dlva_{variant}_{state}"
            sprite = button(variant, state)
            x, y = 2, 2 + (4 * index + i) * 47
            atlas.paste(sprite, (x, y))
            entries[name] = (x, y, *sprite.size)
            if state in ACTIVE_STATES:
                bindings[state] = name
        aliases[f"dlva_{variant}_button"] = bindings
    aliases["dlva_muted_button"] = {
        "enabled": "dlva_standard_disabled",
        "highlighted": "dlva_standard_highlighted",
        "selected": "dlva_standard_selected",
    }
    for column, (obj, direction) in enumerate((("arrow_return", "back"), ("arrow_continue", "forward"))):
        bindings = {}
        for i, state in enumerate(ACTIVE_STATES):
            name = f"dlva_{direction}_{state}"
            sprite = button("standard", state, direction)
            x, y = 2 + 140 * column, 380 + 33 * i
            atlas.paste(sprite, (x, y))
            entries[name] = (x, y, *sprite.size)
            bindings[state] = name
        aliases[obj] = bindings
    return atlas, *texture_and_objects(entries, aliases)


def shift_piece(piece, x, y, width, height, art=None):
    for field, value in (("x", x), ("y", y), ("width", width), ("height", height)):
        piece, count = re.subn(rf"<{field}>-?\d+</{field}>", f"<{field}>{value}</{field}>", piece)
        if count != 1:
            raise ValueError(f"Missing or repeated {field} in {piece.splitlines()[0]}")
    if art:
        piece, count = re.subn(r"<object_id>[^<]+</object_id>", f"<object_id>{art}</object_id>", piece)
        if count != 1:
            raise ValueError("Missing or repeated UI object")
    return piece


def faction_slot(index):
    if index <= 11:
        return 152 + 66 * (index - 1), 43, 59, 59
    return 185 + 66 * (index - 12), 105, 59, 59


def refresh_picker(page, stock_page):
    title = lnt_single(page, "UI piece", FACTION_PAGE)
    page = page.replace(title, shift_piece(title, 419, 7, 190, 26))
    controller = lnt_single(page, "UI piece", FACTION_CONTROLLER)
    stock_controller = lnt_single(stock_page, "UI piece", FACTION_CONTROLLER)
    page = page.replace(controller, stock_controller)
    slots = re.findall(r"(?m)^[ \t]*<UI piece>(CFP_symbol48_\d+)[ \t]*$", page)
    stock_slots = re.findall(r"(?m)^[ \t]*<UI piece>(CFP_symbol48_\d+)[ \t]*$", stock_page)
    expected = [f"CFP_symbol48_{index}" for index in range(1, STOCK_FACTION_SLOTS + 1)]
    if stock_slots != expected or slots[:STOCK_FACTION_SLOTS] != expected:
        raise ValueError("Unexpected native faction pagination slots")
    # M2EX's controller reuses these named pieces as the active page changes.
    for index, name in enumerate(slots, 1):
        old = lnt_single(page, "UI piece", name)
        new = ""
        if index <= STOCK_FACTION_SLOTS:
            slot = lnt_single(stock_page, "UI piece", name)
            new = shift_piece(slot, *faction_slot(index))
        page = page.replace(old, new)
    return page


def refresh_layout(raw, texture, objects, stock_page):
    source = raw.decode("latin1")
    if "\n" in source.replace("\r\n", ""):
        raise ValueError("Expected the inspected CRLF layout")
    source = source.replace("\r\n", "\n")
    for name in ("main_menu", "new_game"):
        old = lnt_single(source, "lpage", name)
        revised = old
        if name == "main_menu":
            removals, buttons = ("_M2_Main_Menu_PANELS", "_M2_Main_Menu_PANELS2"), MAIN
        else:
            removals, buttons = ("_M2_Single_Player_PANELS_2", "new_game_provincial_campaign_2"), NEW
        for remove in removals:
            revised = revised.replace(lnt_single(revised, "UI piece", remove), "")
        for key, (x, y, style, _) in buttons.items():
            piece = lnt_single(revised, "UI piece", key)
            revised = revised.replace(piece, shift_piece(piece, x, y, 390, 44, f"dlva_{style}_button"))
        if name == "new_game":
            title = lnt_single(lnt_single(source, "lpage", "load_game"), "UI piece", "new_game_title")
            title = title.replace("<UI piece>new_game_title", "<UI piece>dlva_new_game_title")
            text_key = re.findall(r"<UI text>(\w+)", title)
            if len(text_key) != 1:
                raise ValueError("Could not identify the shared title component")
            title = title.replace(f"<UI text>{text_key[0]}", "<UI text>UI_NEW_GAME_TITLE")
            title = shift_piece(title, 0, 82, 1024, 88)
            start = revised.index("\n") + 1
            revised = revised[:start] + title + revised[start:]
            # The engine omits the label without a scenario catalogue. Retain the native
            # action and leave it visually absent on the standard DLVA install.
            history = lnt_single(revised, "UI piece", "new_game_historical_battles")
            revised = revised.replace(history, shift_piece(history, 557, 321, 390, 44))
        source = source.replace(old, revised)
    old = lnt_single(source, "lpage", FACTION_PAGE)
    source = source.replace(old, refresh_picker(old, stock_page))
    for name in ("arrow_return", "arrow_continue"):
        source = source.replace(lnt_single(source, "UI object", name), objects.pop(name))
    first_object = source.index("<UI object>")
    source = source[:first_object] + texture + "".join(objects.values()) + source[first_object:]
    return source.replace("\n", "\r\n").encode("latin1")


def write_tga(path, image):
    path.parent.mkdir(parents=True, exist_ok=True)
    tga.write(path, np.asarray(image.convert("RGBA")), 32)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-mod", type=Path, default=MOD)
    args = parser.parse_args()
    inputs = {name: (args.game_mod / name).read_bytes() for name in EXPECTED}
    if {name: sha(data) for name, data in inputs.items()} != EXPECTED:
        raise SystemExit("The installed menu inputs differ from the inspected build.")
    if (args.game_mod / CONTROLS).exists():
        raise SystemExit("The new menu atlas path is already in use.")
    backdrop, info = tga.read(args.game_mod / BOOK)
    approved = np.asarray(Image.open(ART / "bb" / "backdrop_preview.png").convert("RGB"))
    if info["bpp"] != 24 or not np.array_equal(backdrop[:, :, :3], approved):
        raise SystemExit("The active menu backdrop does not match the supplied theme example.")

    atlas, texture, objects = artwork()
    panels = picker()
    stock = (args.game_mod.parents[1] / LAYOUT).read_bytes()
    if sha(stock) != STOCK_LAYOUT_SHA:
        raise SystemExit("The stock M2EX paging layout differs from the inspected build.")
    stock_page = lnt_single(stock.decode("latin1").replace("\r\n", "\n"), "lpage", FACTION_PAGE)
    layouts = refresh_layout(inputs[LAYOUT], texture, objects, stock_page)
    baseline = ROOT / "baseline"
    candidate = ROOT / "candidate"
    paths = (CONTROLS, PICKER, BATTLE_BOOK, LAYOUT)
    for name in paths[1:]:
        saved = baseline / name
        saved.parent.mkdir(parents=True, exist_ok=True)
        saved.write_bytes(inputs[name])
    write_tga(candidate / CONTROLS, atlas)
    write_tga(candidate / PICKER, panels)
    write_tga(candidate / BATTLE_BOOK, Image.fromarray(backdrop))
    (candidate / LAYOUT).write_bytes(layouts)
    pins = {name: {"before": EXPECTED.get(name), "after": sha((candidate / name).read_bytes())}
            for name in paths}
    (ROOT / "manifest.json").write_text(json.dumps(pins, indent=2) + "\n", encoding="utf-8")
    print(f"Staged {len(pins)} menu files against the exact installed baseline.")


if __name__ == "__main__":
    main()
