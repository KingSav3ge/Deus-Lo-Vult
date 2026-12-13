# Religious War panels (2026-12-05)

Ian: "the Faith, Victory, and Technology panels... suck." Rebuilt all four DLVA screens (Faiths, Victories, Technology, Realm) on one shared kit in the Religious War look (bronze on dark umber, faith frieze of cross, crescent, menorah, sun wheel and dharma wheel with crossed swords between).

- Art: `tools/make_art.py` -> `stage/data/ui_hd/dlva_panels/` (69 PNGs; reuses the fe-palette `faiths.py` emblems as `tools/rw_faiths.py`). Preview `preview/art_sheet.png`.
- UI layer: `stage/script/modules/dlva_00_ui_compat.nut` (::dlvaUI + ::dlvaUI.kit) and `stage/script/ui/dlva_ui_compat.nut` (daRg overlay: images, boxes, aligned and wrapped text, hover tooltips through hud.tooltip, mouse wheel).
- Screens: `screens/*.nut`, spliced into copies of the live modules by `tools/build_panels.py` (writes `stage/script/modules/` and `BASE.json`). The realm screen splices into the BB-port stage module.
- Install: `py -3.13 tools/install_panels.py [--dry]`, rollback `--rollback backup-panels-…`. Realm's panel goes in with `install_realm.py` (it picks the panel version once the kit is live).
- Mock-ups with sample data: `py -3.13 tools/mock.py` -> `preview/mock_*.png`.

Untested in game: the wheel event fields (logs "[DLVAUI] wheel event not understood" once if wrong; arrows still scroll), hud.tooltip from this layer, Picture() paths under data/ui_hd.
