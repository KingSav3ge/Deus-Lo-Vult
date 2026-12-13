# EBII assets for DLVA: what is usable, and what needs permission (9 December 2026)

Source: `Documents\DLVA\Sources\ebii` (EBII 2.35 / 2.4a, installed 9 December), plus the EB tools in `Sources\documentation\tools`.

## What EBII says about reuse

EBII ships with **no general licence or permission file**. That means its own art, models, text and scripts are the EB team's, all rights reserved. A few components carry their own terms:

| Component | Terms found | Where |
|---|---|---|
| 7 music tracks by Omri Lahav, from 0 A.D. (Juno Protect You, Mediterranean Waves, Peaks of Atlas, The Road Ahead, Valley of the Nile, Ammon-Ra, Land between the two Seas) | **CC BY-SA**: usable with credit, and any edited version stays CC BY-SA | `data\sounds\music\license.txt` |
| Every other EBII music track (EB_, Michael_Levy, Barb, Rom_, the Iberian tracks, RSII_, the TPC tracks) | **May not be used for any other purpose** without the composer's (or EB team's) consent | same file |
| CUF font and strings tools, EBC (EB team, 2013) | **BSD-style**: free to use and redistribute with the copyright notice kept | `documentation\tools\cuf\CUF\COPYRIGHT` |
| Sound extractor (xidx) | **GPL v2** | `ebii\soundextractor\licence.txt` |
| Recruitment Viewer (Rafał Kosyl, 2016) | **GPL v2** | `ebii\recruitmentviewer_data\recruitmentviewer license.txt` |
| XmlToModeldb | No licence; it's an internal EB build tool | `documentation\tools\XmlToModeldb\readme.txt` |
| Sky textures | Made by Hereje and Swagger (TWC sky texture projects), credit requested | `data\globallighting\readme.txt` |

The EBII mod page on Nexus refused automated reading, so I couldn't check the permissions box there. The team's council (Tux, paullus, V.T. Marvin, per the TWC wiki) is who to ask.

## What that means for DLVA

DLVA is a private mod for now, so any EBII asset can be copied into a work folder, staged and used on Ian's PC. The table below is about what a **public release** may contain.

| Group | Public release | Owner thread |
|---|---|---|
| CUF and strings.bin tools, EBC, sound extractor, Recruitment Viewer | **Usable**: keep the licence and copyright files with them | Builds and Units, M2EX Capabilities |
| XmlToModeldb | **Usable as a build tool**: it builds DLVA's own `battle_models.modeldb` and isn't shipped. Credit EB in the docs | Builds and Units |
| The 7 0 A.D. tracks by Omri Lahav | **Usable with credit** (CC BY-SA, name the composer and licence). They're ancient Mediterranean and North African in mood, so they suit North Africa, Egypt and the Near East | Cultures |
| Sky textures (Hereje and Swagger) | **Credit**, and confirm the TWC sky projects allow reuse. They're community resources, so this is usually yes | The Map |
| Terrain, vegetation, `weather_db.xml`, `eb2_water`, battle-map lighting and fog, global lighting other than the skies | **Needs EB permission** | The Map |
| Unit models, modeldb XML, cards, sprites, settlements and blockset | **Needs EB permission**. The units are ancient, so only camels, elephants and some steppe, Indian and Arabian kit might suit minor peoples, after a period check | Builds and Units |
| Every other music track and the voice mods | **Not usable** without each composer's consent. Leave them out, even for local builds, unless Ian wants a private-only extra | Cultures |
| `descr_recruitment.xml` regional recruitment, government and province administration, region-label traits and great offices | **Ideas only**. Rewrite them in DLVA's own data and M2EX Squirrel scripts rather than copying EB's files. Nothing copied means no permission needed | Mod Features, Ancillaries and careers |

## How the threads should work
- Copy only from `Sources\ebii` or `Sources\documentation` into the thread's own work folder, and stage there. Nothing goes into the Steam install before Ian's 5-turn test and his typed approval.
- Each stage carries a `CREDITS-EBII.md` listing each file with its source path, author or composer, licence (from the table above) and a release status: `release-ok`, `credit-required` or `needs-EB-permission`.
- DLVA's main credits need an EB section before a public release, plus a list of what still needs permission, so one request to the EB team covers it all.
