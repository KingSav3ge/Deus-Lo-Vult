# Current design amendment — 31 October 2026

Ian accepted **1066,1096,1185 /1220,1280,1337 /1378,1428,1444**, replacing1415 with1428. The detailed source candidate is [campaigns/design-v1](../campaigns/design-v1/README.md). Its preferred opening phases remain recommendations; exact dates and native state remain unselected. The earlier1415 review inventory below and in the production Python builder is preserved for receipt replay pending a separately tested migration. It is not the revised native setup.

---

# Campaign files and events workstream

## Accepted campaign selection

Ian selected these nine campaign years and DLVA era labels:

| Era | Years |
| --- | --- |
| Early Medieval | 1066, 1096, 1185 |
| Middle Medieval | 1220, 1280, 1337 |
| Late Medieval | 1378, 1415, 1444 |

The selected year is a design decision, not a qualified native scenario. Exact months/days remain open. The assistant's proposed 1282 replacement was not accepted; retain 1280. The Ming-focused 1368 alternative was withdrawn after the map correction.

The map reaches the Asian plains and does not include all China. Read the actual rasters, crosswalk and contracts before assigning represented actors or territory. Off-map developments can supply context without inventing on-map ownership.

## Source and working scope

- Repository: KingSav3ge/Deus-Lo-Vult.
- Initial inspected main: 61422607177de62a4ea4b076778196146d21be43, source edition 2026.10.30.3.
- Work branch: dlva/campaigns/nine-bookmark-events.
- Selection: config/campaign-bookmarks.json.
- Continuity ledger: campaigns/workstream-state.json.
- Forge work item: campaign-files-events.
- Re-read live main, this branch and applicable AGENTS.md before each batch. Inspect current work orders and preserve other owners' changes. The map and union-faction research owners have separate active work.
- Use connected GitHub when shell networking is unavailable. A map-only local snapshot is not a full clone. Read the Cloud Environment skill and current environment status when a managed execution target is exposed; do not claim it exists from a tag alone.

Ian authorized campaign file and event development. Implement candidate scenario inputs, tools, data, event definitions and researched content on this branch. Keep the canonical 1180 fixture, default runtime overlay, geography, accepted registry and AI profiles intact while developing isolated candidates. Do not merge this work, advance main, publish a combined release, or deploy to the installed game as part of this workstream.

## Current inspection

The canonical native campaign is data/world/maps/campaign/Ascendance_Editing. It remains the summer-1180 editing fixture. Relabelling its year does not establish a researched bookmark.

The inspected default overlay has runtime-overlay/files/data/world/maps/campaign/imperial_campaign/descr_events.txt containing only a comment that no unported donor events are installed. Existing event title/string/history resources and historical-registry/formation-event-designs.json are inputs to inspect, not evidence of connected runtime event execution.

No campaign script was found in the inspected recursive main file list. Determine the actual M2EX/native scripting and calendar contract before choosing an adapter. Do not invent commands, infer executable systems from localization strings, or install donor event collections wholesale.

## Work priorities

1. Audit the current campaign format, calendar/turn mapping, faction lifecycle requirements, event resources, formation-event designs and runtime adapter entry points. Record supported syntax and genuine gaps.
2. Build a reusable candidate scenario layout and a sourced event catalogue for all nine selected years. Use stable event/bookmark IDs, date precision, evidence links, uncertainty and represented actor/region references.
3. Implement portable validation for duplicate IDs, invalid dates, missing source/actor/region joins, starting-state contradictions, dependency gates and event reuse. Add meaningful regression cases for identified failure modes.
4. Develop substantive scenario batches, starting with 1066, 1096 and 1185, followed by 1220/1280/1337 and 1378/1415/1444. Research actual rulers, holdings, diplomacy, armies, religions and institutions. Keep unsupported or unresearched values explicit.
5. Implement event logic only against verified engine support. Separate historical context, deterministic calendar notices and conditional gameplay events. Define applicability, prerequisites, one-time/persistent state, ordering and missing-actor behavior. Test pre-start, boundary, post-event and restart/reload semantics portably where meaningful. Do not force historical battles, victories, political unions or territorial transfers solely because their historical date arrives.
6. Connect the highest-confidence candidate to a reproducible builder/validator, then expand coverage. Keep prospective native outputs separate from the canonical fixture and default overlay.
7. Update this branch's ledger, one draft PR and the Forge item with exact commits, changed paths, completed checks, blockers and concrete next steps. Avoid repeating completed research or checks without a reason.

## Historical research leads

These are proposed anchors from the planning conversation, not fixed campaign dates or verified event implementations:

| Year | Lead |
| --- | --- |
| 1066 | English succession, Norwegian/Norman invasions and Hastings |
| 1096 | First Crusade mobilisation and departures; distinguish the intended departure date from actual travel |
| 1185 | Baldwin IV's death and Jerusalem succession; Norman capture of Thessalonica and Byzantine crisis |
| 1220 | Mongol invasion of Khwarazm; Bukhara/Samarkand, retaining chronicle date differences |
| 1280 | Castile-Granada frontier and Moclín; retain the disputed day rather than inventing precision |
| 1337 | Confiscation of Aquitaine and the opening Anglo-French war |
| 1378 | Rival papal elections and the Western Schism |
| 1415 | Henry V's expedition and Agincourt; Council of Constance as relevant context |
| 1444 | Varna crusade and Ottoman-Balkan diplomacy |

Consult primary sources and institutional evidence, with critical scholarship for chronology and interpretation. Record source access and viewpoint limits. A contemporary account can be partial, and a primary text's presence does not settle a disputed date.

## Acceptance and reporting

Every run should produce one substantive, reviewable source or research increment if feasible. Report research/data consistency, native source generation, offline tests and actual editor/game observation separately. A candidate folder, generated script or fixture does not certify playability.

The existing campaign-start crash remains a separate runtime issue. Do not change executable files, lifecycle flags or default manifests to make a speculative candidate appear valid. Campaign start, battle, movement/end-turn and save/reload require fresh evidence on the exact intended installation.

The initial selection-only change validates nine unique years, three groups of three, null exact start dates and preservation of the 1180 fixture. Native files have not been changed by that step.

