"""Validate the native menu patch and render previews of the staged textures."""

from pathlib import Path
import re
from tempfile import TemporaryDirectory
import textwrap
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import build
import install


def fields(block, names):
    return tuple(int(re.search(rf"<{name}>(-?\d+)</{name}>", block)[1]) for name in names)


def read_tga(path):
    pixels, info = build.tga.read(path)
    return Image.fromarray(pixels), info


def picker_detail_controls(page, slot_pattern):
    for name in (*re.findall(slot_pattern, page), build.FACTION_CONTROLLER, build.FACTION_PAGE):
        page = page.replace(build.lnt_single(page, "UI piece", name), "")
    return page


def verify_layout(layout, original, atlas, stock):
    name = Path(build.CONTROLS).name
    texture = build.lnt_single(layout, "texture", name)
    region_names = re.findall(r"<region>(\w+)", texture)
    boxes = []
    for region in region_names:
        box = fields(build.lnt_single(texture, "region", region), ("left", "top", "right", "bottom"))
        left, top, right, bottom = box
        assert 0 <= left < right <= atlas.width and 0 <= top < bottom <= atlas.height
        assert all(right <= l or left >= r or bottom <= t or top >= b for l, t, r, b in boxes)
        assert atlas.crop(box).getchannel("A").getextrema() == (0, 255)
        boxes.append(box)
    assert len(boxes) == 13
    for obj in ("dlva_standard_button", "dlva_primary_button", "dlva_muted_button", "arrow_return", "arrow_continue"):
        block = build.lnt_single(layout, "UI object", obj)
        assert re.findall(r"<UI region>(\w+)", block) == list(build.ACTIVE_STATES)
        assert all(sprite in region_names for sprite in re.findall(r"<region>(\w+)</region>", block))

    for page_name, changes in (("main_menu", build.MAIN), ("new_game", build.NEW)):
        old = build.lnt_single(original, "lpage", page_name)
        page = build.lnt_single(layout, "lpage", page_name)
        boxes = []
        for name in changes:
            before = build.lnt_single(old, "UI piece", name)
            after = build.lnt_single(page, "UI piece", name)
            for tag in ("identifier", "menu_id", "UI text", "tool_tip_id", "font_id"):
                assert re.findall(rf"<{tag}>[^<\n]+", before) == re.findall(rf"<{tag}>[^<\n]+", after)
            x, y, w, h = fields(after, ("x", "y", "width", "height"))
            assert 0 <= x < x + w <= 1024 and 0 <= y < y + h <= 768
            assert all(x + w <= l or x >= r or y + h <= t or y >= b for l, t, r, b in boxes)
            boxes.append((x, y, x + w, y + h))
        if page_name == "new_game":
            assert page.count("<UI text>UI_NEW_GAME_PROVINCIAL_CAMPAIGN\n") == 1
            assert page.count("<UI text>UI_NEW_GAME_TITLE\n") == 1
            assert "_M2_Single_Player_PANELS_2" not in page
    picker_before = build.lnt_single(original, "lpage", build.FACTION_PAGE)
    picker_after = build.lnt_single(layout, "lpage", build.FACTION_PAGE)
    stock_picker = build.lnt_single(stock, "lpage", build.FACTION_PAGE)
    geometry = r"<(x|y|width|height)>-?\d+</\1>"
    assert build.lnt_single(picker_after, "UI piece", build.FACTION_CONTROLLER) == build.lnt_single(
        stock_picker, "UI piece", build.FACTION_CONTROLLER
    )
    slot_pattern = r"(?m)^[ \t]*<UI piece>(CFP_symbol48_\d+)[ \t]*$"
    stock_slots = re.findall(slot_pattern, stock_picker)
    assert re.findall(slot_pattern, picker_after) == stock_slots
    slots = []
    for name in stock_slots:
        piece = build.lnt_single(picker_after, "UI piece", name)
        template = build.lnt_single(stock_picker, "UI piece", name)
        assert re.sub(geometry, "", piece) == re.sub(geometry, "", template)
        x, y, w, h = fields(piece, ("x", "y", "width", "height"))
        assert 0 <= x < x + w <= 1024 and 33 <= y < y + h <= 164 and (w, h) == (59, 59)
        assert all(x + w <= l or x >= r or y + h <= t or y >= b for l, t, r, b in slots)
        slots.append((x, y, x + w, y + h))
    assert picker_detail_controls(picker_before, slot_pattern) == picker_detail_controls(picker_after, slot_pattern)
    assert len(stock_slots) == build.STOCK_FACTION_SLOTS
    for page in set(re.findall(r"<lpage>(\w+)", original)) - {"main_menu", "new_game", build.FACTION_PAGE}:
        assert build.lnt_single(layout, "lpage", page) == build.lnt_single(original, "lpage", page), page


def exercise_install():
    # Rehearse applying, detecting an occupied atlas path, and reversing on four loose files.
    with TemporaryDirectory(dir=build.ROOT) as directory:
        mod = Path(directory)
        (mod / "data/menu").mkdir(parents=True)
        for name in install.ORDER:
            baseline = build.ROOT / "baseline" / name
            if baseline.exists():
                (mod / name).write_bytes(baseline.read_bytes())
        (mod / build.CONTROLS).write_bytes(b"occupied")
        try:
            install.run("apply", mod)
        except ValueError as failure:
            assert build.CONTROLS in str(failure)
        else:
            raise AssertionError("Installer accepted an occupied atlas path")
        assert (mod / build.LAYOUT).read_bytes() == (build.ROOT / "baseline" / build.LAYOUT).read_bytes()
        (mod / build.CONTROLS).unlink()
        install.run("check", mod)
        replace = install.replace

        def fail_layout_write(path, before, after):
            if path.name == Path(build.LAYOUT).name:
                raise OSError("test failure at the final layout write")
            replace(path, before, after)

        with patch.object(install, "replace", side_effect=fail_layout_write):
            try:
                install.run("apply", mod)
            except OSError as failure:
                assert str(failure) == "test failure at the final layout write"
            else:
                raise AssertionError("Failed to exercise recovery after partial writes")
        install.run("check", mod)
        install.run("apply", mod)
        assert all((mod / name).read_bytes() == (build.ROOT / "candidate" / name).read_bytes()
                   for name in install.ORDER)
        install.run("rollback", mod)
        install.run("check", mod)


WINDOWS_FONTS = Path("C:/Windows/Fonts")
COMMUNITY_FACTIONS = (
    "upemba_communities",
    "mowachaht_yuquot",
    "igbo_ukwu_communities",
    "ntusi_communities",
    "haida_communities",
    "musqueam_communities",
    "aztalan_communities",
    "guayabo_communities",
    "upper_xingu_communities",
)


def label(image, position, text, size=19, color="#e88346", font="georgia.ttf", anchor="mm"):
    ImageDraw.Draw(image).text(position, text, font=ImageFont.truetype(WINDOWS_FONTS / font, size),
                               fill=color, stroke_width=1, stroke_fill="#211611", anchor=anchor)


def faction_pages():
    scene = build.MOD / "data/world/maps/campaign/imperial_campaign/descr_strat.txt"
    lines = [line.partition(";")[0].strip() for line in scene.read_text(encoding="cp1252").splitlines()]
    eligible = [line for line in lines[lines.index("playable") + 1:lines.index("end")] if line]
    registry = (build.MOD / "data/descr_sm_factions.txt").read_text(encoding="cp1252")
    factions = [name for name in re.findall(r"(?m)^faction[ \t]+(\w+)", registry) if name in eligible]
    assert len(factions) == len(eligible) and set(factions) == set(eligible)
    size = build.STOCK_FACTION_SLOTS
    return [factions[start:start + size] for start in range(0, len(factions), size)]


def verify_community_factions(pages):
    english = build.MOD / "data/text/english"
    descriptions = dict(re.findall(r"(?m)^\{([^}]+)\}([^\r\n]+)",
                                   (english / "campaign_descriptions.txt").read_text(encoding="utf-16")))
    expanded = dict(re.findall(r"(?m)^\{([^}]+)\}([^\r\n]+)",
                               (english / "expanded.txt").read_text(encoding="utf-16")))
    positions = {faction: (page, slot) for page, factions in enumerate(pages, 1)
                 for slot, faction in enumerate(factions, 1)}
    verified = {}
    for faction in COMMUNITY_FACTIONS:
        key = faction.upper()
        prefix = f"IMPERIAL_CAMPAIGN_{key}"
        assert faction in positions, f"Community faction is missing from the playable list: {faction}"
        for field in ("TITLE", "DESCR"):
            assert descriptions.get(f"{prefix}_{field}", "").strip(), (faction, field)
        for suffix in ("", "_STRENGTH", "_WEAKNESS", "_UNIT"):
            assert expanded.get(f"{key}{suffix}", "").strip(), (faction, suffix)
        for size, dimensions in ((24, (32, 41)), (48, (59, 59))):
            directory = build.MOD / f"data/menu/symbols/fe_buttons_{size}"
            for state in ("", "_grey", "_roll", "_select"):
                art_path = directory / f"symbol{size}_{faction}{state}.tga"
                art, info = read_tga(art_path)
                assert art.size == dimensions and info["bpp"] == 32, art_path
                assert art.getchannel("A").getextrema() == (0, 255), art_path
        verified[faction] = (descriptions[f"{prefix}_TITLE"], *positions[faction])
    return verified


def draw_factions(screen, factions):
    for index, faction in enumerate(factions, 1):
        x, y, width, height = build.faction_slot(index)
        path = build.MOD / f"data/menu/symbols/fe_buttons_48/symbol48_{faction}.tga"
        if path.exists():
            art, _ = read_tga(path)
            screen.alpha_composite(art.resize((width, height), Image.Resampling.LANCZOS), (x, y))
    label(screen, (512, 19), "Select Faction", 17)


def preview(book, panels, atlas, layout, pages):
    def sheet():
        return book.copy()

    def sprite(name):
        texture = build.lnt_single(layout, "texture", Path(build.CONTROLS).name)
        return atlas.crop(fields(build.lnt_single(texture, "region", name), ("left", "top", "right", "bottom")))

    def menu(controls):
        out = sheet()
        for _, (x, y, variant, name) in controls.items():
            disabled = variant == "muted"
            swatch = "standard_disabled" if disabled else f"{variant}_enabled"
            out.alpha_composite(sprite(f"dlva_{swatch}"), (x, y))
            label(out, (x + 195, y + 22), name, 19, "#b8ae9e" if disabled else "#e8894d")
        return out

    main = menu(build.MAIN)
    title_texture, _ = read_tga(build.MOD / "data/menu/textures/fe_texture1.TGA")
    title_region = build.lnt_single(layout, "region", "BI_main_menu")
    bounds = fields(title_region, ("left", "top", "right", "bottom"))
    title = title_texture.crop(bounds).resize((490, 171), Image.Resampling.LANCZOS)
    main.alpha_composite(title, (288, 33))

    new_game = menu(build.NEW)
    label(new_game, (512, 127), "New Game", 51, "#e8894d")
    new_game.alpha_composite(sprite("dlva_back_enabled"), (47, 637))
    label(new_game, (133, 650), "BACK", 11, "#fff1d9", "seguisb.ttf")

    screenshot = Path(r"C:\Users\ian_c\Pictures\Screenshots\Screenshot (142).png")
    picker = sheet()
    picker.alpha_composite(panels, (3, 190))
    draw_factions(picker, pages[0])
    if screenshot.is_file():
        reference = Image.open(screenshot).convert("RGBA").resize((1024, 768), Image.Resampling.LANCZOS)
        picker.paste(reference.crop((765, 437, 989, 556)), (765, 437))
    light, heading = "#f4e9d5", "#f1d6a9"
    label(picker, (581, 213), "England", 15, heading)
    label(picker, (479, 249), "Kingdom of England", 13, heading, anchor="lm")
    label(picker, (688, 249), "1180 AD", 13, heading, anchor="rm")
    ImageDraw.Draw(picker).line((451, 267, 702, 267), fill="#92663b", width=1)
    paragraphs = [
        "Royaume d’Angleterre.",
        "Henry II governs England while holding lands across the Channel. The revolt of 1173 showed how easily a dispute within his family could draw Scotland, France and his own barons into the same war.",
        "The Young King already wears a crown, and the question of what power belongs to each of Henry’s sons remains open.",
        "Begin by keeping London and the approaches to the Channel secure. Normandy gives the king a continental foothold, but sending every household knight abroad would leave English towns and the northern marches to fend for themselves.",
    ]
    y = 282
    for paragraph in paragraphs:
        for line in textwrap.wrap(paragraph, 38):
            label(picker, (451, y), line, 12, light, "seguisb.ttf", "lm")
            y += 13
        y += 9
    for title_text, title_y, copy, copy_y in (
        ("Strengths", 241, "The Angevin Household Knights give Henry a strong mounted reserve.", 272),
        ("Weaknesses", 320, "The Channel divides the king’s forces between England and Normandy.", 352),
    ):
        label(picker, (876, title_y), title_text, 15, heading)
        for index, line in enumerate(textwrap.wrap(copy, 36)):
            label(picker, (876, copy_y + index * 13), line, 12, light, "seguisb.ttf")
    label(picker, (876, 421), "Longbowmen", 13, heading)
    label(picker, (116, 514), "Campaign Rules", 15, heading)
    label(picker, (116, 550), "Long", 13, light, "seguisb.ttf")
    for index, line in enumerate(("Hold 140 regions, including", "Middlesex, Lower Normandy,", "Bordelais, Poitou and Dublin.")):
        label(picker, (313, 507 + index * 17), line, 12, light, "seguisb.ttf")
    for x, first, second in ((11, "Advice Level", "Tell Me Everything"),
                             (217, "Difficulty", "Medium Difficulty"),
                             (423, "Battle Difficulty", "Medium Difficulty")):
        label(picker, (x, 619), first, 14, heading, anchor="lm")
        label(picker, (x, 641), second, 12, light, "seguisb.ttf", "lm")
    label(picker, (646, 618), "Manage All Cities", 12, light, "seguisb.ttf", "lm")
    label(picker, (646, 642), "Show Foreign Movement", 12, light, "seguisb.ttf", "lm")
    label(picker, (849, 618), "No Battle Time Limit", 12, light, "seguisb.ttf", "lm")
    picker.alpha_composite(sprite("dlva_back_enabled"), (0, 738))
    picker.alpha_composite(sprite("dlva_forward_enabled"), (887, 738))
    label(picker, (84, 751), "BACK", 11, "#fff1d9", "seguisb.ttf")
    label(picker, (939, 751), "START", 11, "#fff1d9", "seguisb.ttf")
    ImageDraw.Draw(picker).polygon(((90, 166), (90, 182), (108, 174)), fill="#b48854")
    label(picker, (512, 176), "Use the mouse wheel or the arrows to see more factions.", 11, light, "seguisb.ttf")

    for name, image in (("main-menu", main), ("new-game", new_game), ("faction-picker", picker)):
        image.convert("RGB").resize((1600, 900), Image.Resampling.LANCZOS).save(
            build.ROOT / f"{name}-preview.jpg", quality=91
        )


def main():
    root = build.ROOT
    candidate = root / "candidate"
    read_layout = lambda path: path.read_text(encoding="latin1")
    original = read_layout(root / "baseline" / build.LAYOUT)
    revised = read_layout(candidate / build.LAYOUT)
    stock = read_layout(build.MOD.parents[1] / build.LAYOUT)
    atlas, atlas_info = read_tga(candidate / build.CONTROLS)
    panels, panel_info = read_tga(candidate / build.PICKER)
    book, _ = read_tga(build.MOD / build.BOOK)
    battle, battle_info = read_tga(candidate / build.BATTLE_BOOK)
    assert (atlas.size, panels.size, battle.size) == ((512, 512), (1018, 463), (1024, 768))
    assert all(info["bpp"] == 32 and info["desc"] == 8 for info in (atlas_info, panel_info, battle_info))
    assert np.array_equal(np.asarray(book), np.asarray(battle))
    verify_layout(revised, original, atlas, stock)
    exercise_install()
    pages = faction_pages()
    community = verify_community_factions(pages)
    preview(book, panels, atlas, revised, pages)
    print("Passed atlas bounds and state checks, native paging layout checks, exact backdrop comparison,")
    print("and isolated file apply/readback/rollback. Rendered three offline previews.")
    print(f"The current play list has {sum(map(len, pages))} factions across {len(pages)} pages at stock capacity.")
    print("Verified picker text and 72 faction badge files. Positions below follow installed faction definition order.")
    for name, page, slot in community.values():
        print(f"  Page {page}, slot {slot} — {name}")


if __name__ == "__main__":
    main()
