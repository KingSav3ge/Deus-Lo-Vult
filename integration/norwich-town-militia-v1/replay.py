# DLVA Norwich 1180 starting Town Militia, review-only replay.
# Main 8327d52b3fb0e4bc148e62910fa53340831e1817
# Base tree d990fa8ecc476c8e57036a35dd011105f8c81a8a
# The selected Imperial scene is historical authoring input; the MSI profile is
# the observed quarter-cadence receiver. Use the right profile and exact bytes.
# Norwich #26, Norfolk_Province, England. Village, 400, wooden palisade.
# Henry at (2342,1146) remains attached to the sole starting company.
# Replace one Peasants token with Town Militia; 80 to 80 rank-and-file,
# zero to two listed officer records, purchase 590 to 496, upkeep 59 to 49
# before free-upkeep rules. Unit count, flags and actor/family data stay intact.
# Town Watch training remains gated by town tier, governor and Catholic 60.
#
# python -B DLVA-Norwich-Town-Militia-Replay.txt --profile msi --source-root MOD
# Add --output-new NEW_SCRATCH_DIR to stage. To verify exact undo, add --inverse
# and pass the staged directory as --source-root. Use a second fresh directory
# if you need a physical inverse. The default only prints an in-memory receipt.
#
# Native gate owned by Integration: matched freshly started England campaigns
# at the same unit scale. Check Norwich has one Peasants company in A and one
# Town Militia with both correct cards in B. Prior Lincoln evidence showed 202
# with officers at the scale showing 200 Peasants, which is an expectation only.
# Check England, Norwich village and its palisade, unchanged Leicester Peasants
# and Lincoln/Gloucester Town Militia. Verify B through one ordinary round,
# then reload one disposable save and inspect the roster again. Use an isolated
# comparison and preserve existing saves. No activation by this replay.

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

SCENE = Path("data/world/maps/campaign/imperial_campaign/descr_strat.txt")
SELECTED = Path("authoring/current-source36") / SCENE
PROFILES = {
    "main": (SELECTED, 40422,
             (536304, "9d8abcdda65b9242aa9e8742cddcaba9b6596988fb5b92f42ae57798b0851dc5"),
             (536308, "6c95a22c1b2ec1b1b92e7070aa113594113a50f2c21f4384c3e25054bea4efdf")),
    "msi": (SCENE, 40568,
            (536915, "30c006d8d97517a9675094c47f2623c82934d8a7555a63176be5f08c2d6d8660"),
            (536919, "515c4f10b2728b0d0c14ffb44ec1c45cc6c87cb612701ac4ca1cbe449855cf6e")),
}
FACTION = b"\nfaction england, balanced smith\n"
TOWN = (b"\nsettlement\n{\n\tlevel village\n\tregion Norfolk_Province\n\n"
        b"\tyear_founded 0\n\tpopulation 400\n\tplan_set default_set\n"
        b"\tfaction_creator england\n\n\tbuilding\n\t{\n"
        b"\t\ttype core_building wooden_pallisade\n\t}\n}\n")
ACTOR = b"\ncharacter\tHenry, general, male, age 30, x 2342, y 1146\narmy\nunit\t\t"
UNIT_FIELDS = b"\t\texp 0 armour 0 weapon_lvl 0\n\n"
PEASANTS = b"Peasants"
MILITIA = b"Town Militia"

# Observed mod-local pins, sorted by relative path. The independently accepted
# Comminges ground is pinned here.
PROVIDERS = {
  "data/banners/main_spear.mesh": [
    51473,
    "de0dd4527a4752275bfef82c88e766ebd42e09f7fa713e97333585a47ab2d918"
  ],
  "data/banners/mini_spear.mesh": [
    24473,
    "42d160c7ad5e626a183d415795bde9937e267688a68a6a0202e1540da0dcd5cb"
  ],
  "data/banners/textures/Faction_banner_england.texture": [
    699264,
    "985d59066ce5d81e0c6c16be1473baa3142129a0f30a26a5cbe7667e5196a0ac"
  ],
  "data/banners/textures/Faction_banner_england_trans.texture": [
    699264,
    "9f33c691ed006011ee82a40aaa007bc6c921b90a369a957edffb6fe28ae1ca4a"
  ],
  "data/descr_banners_new.xml": [
    129206,
    "a1c9c0579a1ceff74dc8bc1257ca155870f8515a1a71a5f371211fce27c1c6a5"
  ],
  "data/export_descr_buildings.txt": [
    514930,
    "9f885b1a2091be687b8800080e8208dec7a4d37e28a1cea769045d737683fe2f"
  ],
  "data/export_descr_unit.txt": [
    649744,
    "b25671361fb1ce4e47ab93911b29a0ea512747f135a1a64585f23ecccf188c16"
  ],
  "data/text/english/export_units.txt": [
    584596,
    "81509328af4c9aae66eca4c1f1e93a88720c6ca36eb0d7551b271317682da1f8"
  ],
  "data/text/export_units.txt": [
    584596,
    "81509328af4c9aae66eca4c1f1e93a88720c6ca36eb0d7551b271317682da1f8"
  ],
  "data/ui/unit_info/england/town_militia_info.tga": [
    213964,
    "a11496c37a2bf430428d27d1caa386cbb223157a94c7c341b60ca925944a29ed"
  ],
  "data/ui/units/england/#Town_Militia.tga": [
    12332,
    "a06b117c7bb9938ceecdb89619a7516e96c8ad61128d66960e2f2bcfb0dd64b8"
  ],
  "data/ui/units/england/#Town_Militia_ug1.tga": [
    12332,
    "61ebfe6f2fa62c3770ee4f6b3f94f7749c4d4c37ee5f6667be36eb13510e9dab"
  ],
  "data/ui/units/england/#Town_Militia_ug2.tga": [
    12332,
    "284233949e9dfbe692074e19c82af89188fd11fdb15d6ae73bbda3726be93adf"
  ],
  "data/unit_models/_Generals_and_Captains/northern_captain_early/northern_captain_flag_early_lod0.mesh": [
    258612,
    "49f702fc21dc966b855093f626a30f3aa9c9a38906669869ac51870479daa705"
  ],
  "data/unit_models/_Generals_and_Captains/northern_captain_early/textures/late_northern_captain_england.texture": [
    349728,
    "bbb2530872510f8068436c522950d9d39ddc7d00bda0f5176e6d38094cb1fb2e"
  ],
  "data/unit_models/_Generals_and_Captains/northern_captain_early/textures/late_northern_captain_normal.texture": [
    349728,
    "4082e0f06606427eb512a4d5dd584184923a6baae67a16feb1a9a7942cd2fba2"
  ],
  "data/unit_models/_Units/EN_Lmail_Hmail/textures/EN_Lmail_Hmail_england.texture": [
    1398304,
    "b4348b2fe907978c4b5939b9201e780d9c9fa90996592803bced0bbf05b22f4a"
  ],
  "data/unit_models/_Units/EN_Lmail_Hmail/textures/EN_Lmail_Hmail_normal.texture": [
    1398304,
    "9bb882ce308034c503dfccb58c10b8468278328bb567b359ea94fc8a59e16aa5"
  ],
  "data/unit_models/_Units/EN_Peasant_Padded/town_militia_ug1_lod0.mesh": [
    222086,
    "810e66a3302be621d026951a9ab0bb0478c23b1cf22fffe8bac0b8e8ba89047a"
  ],
  "data/unit_models/_Units/EN_Peasant_Padded/town_militia_ug1_lod1.mesh": [
    148066,
    "e166ff1bd4228b17f5ce92a01196e6ac2c2c21432f79cfb01c032733e0719e52"
  ],
  "data/unit_models/_Units/EN_Peasant_Padded/town_militia_ug1_lod2.mesh": [
    114306,
    "c27c698e14a7aa01fef20ed63e08b7e415be13ec4baba0fabaa964df693930b6"
  ],
  "data/unit_models/_Units/EN_Peasant_Padded/town_militia_ug1_lod3.mesh": [
    97374,
    "31dc501803c178e710766f19b7d8c8e6d45fae08bfa78a118448e1e9aba3816e"
  ],
  "data/unit_models/_units/en_lmail_hmail/town_militia_ug2_lod0.mesh": [
    187554,
    "e15bb7306b486b67d2e2f9e7b71e77556a45807d6126acbe55269af71e2c659c"
  ],
  "data/unit_models/_units/en_lmail_hmail/town_militia_ug2_lod1.mesh": [
    125042,
    "d9a2510e5d63ff48ee77a61e458577108e8c0e7aa80dcf548f2bcd50da48afeb"
  ],
  "data/unit_models/_units/en_lmail_hmail/town_militia_ug2_lod2.mesh": [
    98758,
    "87e4372afc81b536f32547b791aa48a010c7413e16c297dc83876864e9897836"
  ],
  "data/unit_models/_units/en_lmail_hmail/town_militia_ug2_lod3.mesh": [
    77884,
    "3113f3f77c6536090e8e21ae15c045711ed6d82a076d69ca60d0f2b3754d5571"
  ],
  "data/unit_models/_units/en_peasant_padded/textures/en_peasant_padded_england.texture": [
    1398304,
    "9f3138ed65410825610df66fc8eb7c4464d7cf3034eeb6b645062902fe03dbc2"
  ],
  "data/unit_models/_units/en_peasant_padded/textures/en_peasant_padded_england_normal.texture": [
    1398304,
    "bee03c7634a8c36421bf68c4296ce906b3326d8572e9440f7693b131038b5f7a"
  ],
  "data/unit_models/_units/en_peasant_padded/town_militia_lod0.mesh": [
    189901,
    "59c05acb77463a3cd47452854b1c299910c5dbcb7d3b8e9b8eb0e5de32ad73ce"
  ],
  "data/unit_models/_units/en_peasant_padded/town_militia_lod1.mesh": [
    129285,
    "83576cf990305a3080d1a2f9f2b5696e9bbe7f545b42a25e735426ce93eab4af"
  ],
  "data/unit_models/_units/en_peasant_padded/town_militia_lod2.mesh": [
    100277,
    "5b8bd6c24de55813e2d470912ff640999c849b06cac26732e6a5ca3bf4853382"
  ],
  "data/unit_models/_units/en_peasant_padded/town_militia_lod3.mesh": [
    87785,
    "97ae41ab06d55473539a3283ca4fcd1a83b1ba154eb6b957ee018dcac3b7809f"
  ],
  "data/unit_models/attachmentsets/final european light_england_diff.texture": [
    1398304,
    "d1f892f781dd80a130f4e38c9cc26b5b1ae27ebecda0fd4cbdbdd4f5d70d249f"
  ],
  "data/unit_models/attachmentsets/final european light_england_norm.texture": [
    1398304,
    "66abe1bbd0c1ffbb313e4c8023a346ff674f2c102d30a7387a59f59d64a4942b"
  ],
  "data/unit_models/battle_models.modeldb": [
    2329216,
    "143765468341615b9aea0f7ce56d1284a98afa9b3dbeb71cc4cf7ae8e32fa693"
  ],
  "data/unit_sprites/england_Dummy_EN_Spearmen_sprite.spr": [
    10608,
    "7d774863c59a3c61f205dd3ef67fd0923fbdde0beeb7b377ee07ccdd334b1de6"
  ],
  "data/unit_sprites/england_Dummy_EN_Spearmen_sprite_000.texture": [
    65712,
    "0687479017395ff449fe7ad2ccd814ac367e502172ba04059f2d317c87df908f"
  ],
  "data/unit_sprites/england_Dummy_EN_Spearmen_sprite_001.texture": [
    65712,
    "cfb18dac5e268d566222676691119904f3261094028330a276ad52b6e3b6c86f"
  ],
  "data/unit_sprites/england_Dummy_EN_Spearmen_ug1_sprite.spr": [
    10608,
    "aac42d6ff977f933b5e9dffe5cafa3e433c21f60f04c40b8483fec99831b891d"
  ],
  "data/unit_sprites/england_Dummy_EN_Spearmen_ug1_sprite_000.texture": [
    65712,
    "6bea0c823e11b54af2764c27d6dc40ced33a5189209a8f5e5d9dbbeb64fcaec4"
  ],
  "data/unit_sprites/england_Dummy_EN_Spearmen_ug1_sprite_001.texture": [
    65712,
    "03812f61884dbee9bbe5936a46ced42d93905f54c396fdc097e20a00de95d3eb"
  ],
  "data/unit_sprites/england_Dummy_EN_Spearmen_ug2_sprite.spr": [
    10608,
    "680d88e3b81013d952e518c1568c1b66708ed0201d33c49a3dca7b8cc46e7c89"
  ],
  "data/unit_sprites/england_Dummy_EN_Spearmen_ug2_sprite_000.texture": [
    65712,
    "d1251cf55bcc318ee939446db5906261fee029e7b2dedddd4d7f41aef018b055"
  ],
  "data/unit_sprites/england_Dummy_EN_Spearmen_ug2_sprite_001.texture": [
    65712,
    "8c91dac7128faec21d51a234fb99dcceb9a44a72d58a474fc56d486c2d1d11a5"
  ],
  "data/world/maps/base/descr_regions.txt": [
    473920,
    "f7ef914f8dc8a77733356791dc3a00c5ca4cb22a2c545e73f536896cfa51fc82"
  ],
  "data/world/maps/base/map_ground_types.tga": [
    62861661,
    "1807a41000d342375153477eeb4752cb400453e3cfe4450bec5640daf80b09af"
  ],
  "data/world/maps/base/map_regions.tga": [
    15708018,
    "29a1f6b854112214476d4966e633636e3f7b87b6558736525acfdc4870a2b5a5"
  ]
}


def pin(body):
    return len(body), sha256(body).hexdigest()


def locate(body, unit):
    if body.count(FACTION) != 1:
        raise ValueError("Opening England faction section is missing or ambiguous")
    start = body.index(FACTION) + len(FACTION) - 1
    end = body.index(b"\nfaction ", start + 1)
    england = body[start:end]
    if england.count(TOWN) != 1 or body.count(b"\n\tregion Norfolk_Province\n") != 1:
        raise ValueError("Norwich settlement owner, tier or building record differs")
    if len(re.findall(rb"(?m)^character[^\n]*, x 2342, y 1146$", body)) != 1:
        raise ValueError("Norwich starting actor coordinate is missing or ambiguous")
    if england.count(ACTOR + unit + UNIT_FIELDS) != 1:
        raise ValueError("Norwich starting actor or exact single-company army differs")
    return start + england.index(ACTOR + unit + UNIT_FIELDS) + len(ACTOR)


def replay(body, profile, *, inverse=False):
    _, expected_offset, before, after = PROFILES[profile]
    old, new = PEASANTS, MILITIA
    if inverse:
        old, new = new, old
        before, after = after, before
    if pin(body) != before:
        raise ValueError("Exact scene input pin differs")
    offset = locate(body, old)
    if offset != expected_offset:
        raise ValueError("Exact Norwich unit token offset differs")
    output = body[:offset] + new + body[offset + len(old):]
    restored = output[:offset] + old + output[offset + len(new):]
    if pin(output) != after or locate(output, new) != offset or restored != body:
        raise ValueError("Exact output or inverse differs")
    return output


def read(root, relative):
    path = root / relative
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError(f"Expected an unaliased regular file: {relative}")
    return path.read_bytes()


def check_marker(body):
    if len(body) < 18:
        raise ValueError("Truncated region image header")
    width, height = struct.unpack_from("<HH", body, 12)
    pixel_start = 18 + body[0]
    if (body[1:3] != b"\0\2" or body[16] != 24 or body[17] & 16
            or (width, height) != (3400, 1540) or len(body) < pixel_start + width * height * 3):
        raise ValueError("Region image layout differs")

    def rgb(x, y):
        row = height - 1 - y if body[17] & 32 else y
        index = pixel_start + 3 * (row * width + x)
        return tuple(body[index:index + 3][::-1])

    if rgb(2342, 1146) != (0, 0, 0):
        raise ValueError("Norwich settlement marker is missing")
    adjacent = ((2341, 1146), (2343, 1146), (2342, 1145), (2342, 1147))
    if any(rgb(x, y) != (226, 234, 142) for x, y in adjacent):
        raise ValueError("Norwich marker does not adjoin its exact province color")


def check_providers(root):
    for name, identity in PROVIDERS.items():
        body = read(root, Path(name))
        if pin(body) != tuple(identity):
            raise ValueError(f"Exact provider pin differs: {name}")
        if name.endswith("/map_regions.tga"):
            check_marker(body)


def main():
    parser = argparse.ArgumentParser(description="Rehearse the exact Norwich opening garrison swap")
    parser.add_argument("--profile", choices=PROFILES, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--output-new", type=Path)
    parser.add_argument("--inverse", action="store_true")
    args = parser.parse_args()
    relative, offset, _, _ = PROFILES[args.profile]
    try:
        root = args.source_root.resolve(strict=True)
        body = read(root, relative)
        output = replay(body, args.profile, inverse=args.inverse)
        if args.profile == "msi" and not args.inverse:
            check_providers(root)
        if args.output_new is not None:
            stage = args.output_new.absolute()
            if (stage.resolve() != stage or root == stage or root in stage.parents
                    or stage in root.parents or "steamapps" in {p.casefold() for p in stage.parts}):
                raise ValueError("Output must be a fresh scratch directory outside input and Steam")
            stage.mkdir()
            target = stage / relative
            target.parent.mkdir(parents=True)
            with target.open("xb") as stream:
                stream.write(output)
            if target.read_bytes() != output:
                raise ValueError("Scratch output readback differs")
    except (OSError, ValueError) as error:
        parser.exit(1, f"HOLD: {error}\n")
    old, new = ("Town Militia", "Peasants") if args.inverse else ("Peasants", "Town Militia")
    print(json.dumps({
        "profile": args.profile, "path": relative.as_posix(), "offset": offset,
        "input": pin(body), "output": pin(output), "exact_inverse": True,
        "settlement": "Norwich", "region": "Norfolk_Province", "actor_xy": [2342, 1146],
        "before_roster": [old], "after_roster": [new],
        "nominal_rank_and_file": [80, 80],
        "checked_msi_providers": len(PROVIDERS) if args.profile == "msi" and not args.inverse else 0,
    }, indent=2))


if __name__ == "__main__":
    main()
