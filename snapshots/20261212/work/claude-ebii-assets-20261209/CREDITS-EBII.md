# CREDITS-EBII: what this work folder holds from Europa Barbarorum II

Source: `Documents\DLVA\Sources\ebii` (EBII 2.35/2.4a) and `Sources\documentation\tools`, copied 12-09. The release terms follow `work\sources-inventory-20261209\EBII-ASSET-RIGHTS.md`.

| Item in this folder | Source | Author | Licence | Release status |
|---|---|---|---|---|
| `tools/cuf/` (CUF font and strings.bin tools) | Sources/documentation/tools/cuf | The Europa Barbarorum Team, 2013 | BSD-style, 3-clause (`tools/cuf/CUF/COPYRIGHT`, kept with the tool) | release-ok, with the notice kept |
| `tools/ebc/` (EBC) | Sources/documentation/tools/ebc | The Europa Barbarorum Team, 2013 | BSD-style, 3-clause (`tools/ebc/EBC/COPYRIGHT`, kept with the tool) | release-ok, with the notice kept |
| `tools/XmlToModeldb/` (v0.72) | Sources/documentation/tools/XmlToModeldb | EB team, internal build tool | none published | credit-required (a build tool only; never shipped in the mod) |
| `reference/modeldbxml/` (EBII's 682 model XMLs, the stylesheet and unitlist) | Sources/ebii/data/modeldbxml | Europa Barbarorum II team | none published | needs-EB-permission (reference only) |
| `holding-needs-EB-permission/` (20 models: meshes, textures, cards, info pictures, model XML; one row per file in `FILES.csv`) | Sources/ebii/data/unit_models, ui/units, ui/unit_info | Europa Barbarorum II team | none published | **needs-EB-permission** |
| `roundtrip/` (test scripts, and DLVA's own models as XML) | DLVA's live modeldb | DLVA | DLVA's own | n/a |

## BSD notice (CUF and EBC)
> Copyright (C) 2013 The Europa Barbarorum Team. All rights reserved. Redistribution and use in source and binary forms, with or without modification, are permitted provided that redistributions retain the copyright notice, the conditions and the disclaimer, and that the team's name is not used to endorse derived products without permission.

The full text is in `tools/cuf/CUF/COPYRIGHT`; the copy in `tools/ebc/EBC/COPYRIGHT` is identical.

## For DLVA's main credits (before a public release)
- Europa Barbarorum II team: the modding tools (CUF, EBC, XmlToModeldb), plus any EB unit art that's used once permission is granted.
- Ask the EB council (Tux, paullus, V.T. Marvin, per the TWC wiki) once, for all of the art in `holding-needs-EB-permission/FILES.csv`.

## Staged units (12-09): PRIVATE USE until EB grants permission

Everything below is EB art used in `stage/` and installed by `install.py`. Status: **private use only, needs-EB-permission**. Do not ship it in a public release until the EB team agrees.

| DLVA unit | EB model (renamed ebii_*) | Owners | Status |
|---|---|---|---|
| Bedouin Camel Archers | bedouin_camelry | hejaz uyunids uyunids_qatif nabhani hamdanids hadramawt | private use, needs-EB-permission |
| Bedouin Horsemen | bedouin_cavalry | hejaz uyunids uyunids_qatif nabhani hamdanids hadramawt | private use, needs-EB-permission |
| Bedouin Archers | bedouin_archer | hejaz uyunids uyunids_qatif nabhani hamdanids hadramawt | private use, needs-EB-permission |
| Bedouin Axemen | bedouin_axeman | hejaz nabhani hadramawt | private use, needs-EB-permission |
| Yemeni Highlanders | sabaean_highlanders_early | hamdanids hadramawt | private use, needs-EB-permission |
| Yemeni Archers | sabean_archer | hamdanids hadramawt | private use, needs-EB-permission |
| Habesha Archers | ethiopian_archer | makuria daju zagwe damot shewa | private use, needs-EB-permission |
| Habesha Spearmen | ethiopian_spearman | zagwe damot shewa makuria | private use, needs-EB-permission |
| Highland Javelinmen | ethiopian_skirmisher | zagwe damot shewa | private use, needs-EB-permission |
| Saharan Horsemen | garamantes_cavalry | fezzan kanem | private use, needs-EB-permission |
| Saharan Javelinmen | garamantes_infantry | fezzan kanem | private use, needs-EB-permission |
| Zenata Horsemen | gaetulian_cavalry | berbers fezzan | private use, needs-EB-permission |
| Berber Javelinmen | maures_infantry | berbers | private use, needs-EB-permission |
| Alan Horse Archers | alan_riders | alania | private use, needs-EB-permission |
| Kipchak Tribal Horse Archers | sarmatian_horse_archer | cumans volga_bulgaria | private use, needs-EB-permission |
| Turkmen Tribesmen | turan_riders | cumans alania derbent | private use, needs-EB-permission |
| Circassian Foot | circassian | alania derbent | private use, needs-EB-permission |
| DLVA hadramawt Yemani Javelinmen (art swap only) | sabaean_communal_levy | hadramawt | private use, needs-EB-permission |
| north arabian camel (mount) | mount_n_arabiancamel | camel archers | private use, needs-EB-permission |

- The art files are the meshes, textures, sprites, cards and info pictures: 321 files, 285 MB. They are copied from `holding-needs-EB-permission/`, with source paths in `FILES.csv` there.
- No EB animation or skeleton is used. Every model is remapped to vanilla/DLVA skeletons (MTW2_*, fs_camel).
- DLVA wrote the stats, text, recruit lines and the mount entry itself; none of these come from EB files.
- arabian_slinger was dropped: DLVA has no slinger animation.
