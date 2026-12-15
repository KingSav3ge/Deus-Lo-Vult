# Corrected BASIC650/towns2 compatibility: Neka must accompany the moved town

**The v3 map-only candidate is not compatible with the selected current BASIC650/towns2 scene.** It leaves region 1235's new town without its starting army and strands Neka at the old site. The separate v4 source candidate restores the exact-coordinate town/army join by changing only Neka's two coordinate values. It is not installed or admitted.

## Exact receiving source

Selected source plan: `C:\Users\ian_c\Documents\DLVA\work\beta-integration-20261109\control-plans-20261110\BASIC650-TOWNS2-222-SOURCE-01\CONTROL-PLAN.json`.

- Plan SHA256: `22ddfbad8e6620729015d872cd02f83fb000bd86ecc694b3e56e42f762e5ceeb`.
- Reported source execution: `ec4d0db906e0954f865d52fa4d4bb5265332fc8b`; this is plan metadata, not a fresh Git/cleanliness claim.
- Current scene: 532516 bytes, SHA256 `b07adb4f1768318eec6387326c135abac9916f75247182698557b94f64297498`.
- This exactly matches Campaigns' nominated `priority-castles-1180-27/inputs/CURRENT-SCENE.txt` and the accepted BASIC650/towns2 final scene.
- Map and crosswalk match the common preimages used by v3. The sealed v3 packet and all 17 manifest members remain unchanged.

The three old v3 scene cases establish only their own dated compatibility. They do not establish current BASIC650/towns2 actor compatibility. Use this separate current-source join for the selected profile. Any later scene, castle or London-identity amendment needs an explicit new rebase; the coordinate producer rejects any different scene bytes.

## Minimal army correction

Neka remains in the `slave` faction, `sub_faction apachean`, general, male, age 20. The proposed header changes only:

```diff
-x 910, y 792
+x 918, y 844
```

His existing `Native Levy Archers` line, experience 0, armour 0 and weapon level 0 remain byte-exact. No army, company, actor, name, biography, stat, owner, settlement, population, building, calendar or treasury is added, removed or changed. All other complete character records and all 1624 unit lines remain exact. All 1616 character headers are retained. No castle classification is applied here.

The scene stays 532516 bytes. Proposed output SHA256: **`8b8fdbf93cf5ffcc09f5313f005356eb1cf0c5705a4f08457c5f9e408340318c`**. Its inverse restores the exact current scene. `COORDINATE-COMPONENT.json` contains the two current-relative byte edits, old/new scene and actor pins, and all three native output hashes. This is derived from the actual current scene, never transplanted from an older full scene.

The offline army join demonstrates the failure and repair:

| Candidate | Towns with a local army | Missing town army | Duplicate town army |
| --- | ---: | --- | --- |
|v3 map/CW with current scene|1612|1235|None|
|v3 map/CW plus two-coordinate correction|1613|None|None|

This is point/army matching, not persistent-commander, force-quality, historical or native gameplay certification.

## Finite actor and consumer audit

`DECLARED-READSET.json` declares 23 exact native paths and six named external inputs. The selected plan is queried only at those exact keys; no manifest enumeration or global consumer inventory occurs. `SOURCE-JOIN.json` records exact providers/pins and explicit absent-from-selected-managed-profile statuses.

All 1616 actor records and every scene resource directive were tested against the **full 3691-cell base→v3 change mask**, plus the old/new town sites. Only Neka is affected. None of the five resource directives lies on a changed cell. Resource types, positions and owning footprints remain unchanged. The separate Kilnsey/Valencia research caveats produce no resource edits.

The active campaign script, victory conditions, region/terrain definitions, EDB, route/features/height/ground/roughness layers and both named region/settlement localization files were checked within the finite scope. Hits are recorded with line numbers in `FINITE-CONSUMERS.json`.

The selected London identity is retained: `London_Province` displays **Home Counties** in both pinned localization files, the settlement key remains `London`/`LONDON`, the active census uses `London`, and the selected victory conditions retain `London_Province`. The London settlement block, script and localization bytes are unchanged. This neither selects nor certifies a different London-identity overlay.

No affected Central Plains key or Neka reference was found in the selected campaign script or victory conditions. The inherited Central Plains editing keys remain in region definitions and localization; exact historical names are still held. Missing managed mission databases/compiled localization are not asserted absent from the engine or other sources.

Trade-route 5×5 samples at both old/new coordinates are black. No route/road layer or road building changes; those samples do not prove engine road connectivity. The water mask is exact. Campaigns' pinned static site screen passes the new marker with no warnings: positive flat paired height support 1081.674m, correct cardinal host colour, allowed ground RGB `[101,124,0]`, and empty centre feature. Native compilation, passability, roads/access, models, movement and save/reload are still unrun.

## Campaigns ledger and authority amendment

The accepted `FULL-1613-LEDGER.json` still holds `[910,792]` in both row `xy` and `basic650_change.xy` for `Shipaulovi_Bikeyand_province`. `CAMPAIGNS-AMENDMENT-REQUEST.json` records exact proposed coordinate amendments and the ledger/choice/physical-envelope pins.

The matched BASIC physical row is owner/region/unit/band/definition-scoped and contains no coordinate field. Its artwork/definition tuple is unchanged; no new physical or historical approval is fabricated. Campaigns/Integrator must rejoin the new scene and coordinates to their typed source/ledger and retain all role, budget and persistent-commander limits. Nominal 56 soldiers, 58 upkeep and 585 replacement value for this company remain definition-level values; there is no new company or budget change.

## Deliverables and verification

`candidate/payload/` emits exactly three native files: the unchanged sealed v3 map raster, v3 crosswalk and corrected current scene. `QA.json` records eight offline checks and three stale/edited/already-relocated scene rejection cases. Source consumers and assets remain read-only. The old sealed v3 remains preserved as a prototype; do not relabel its older no-actor findings as current evidence.

`CURRENT-RELATIVE-COMPONENT.json` uses the existing `dlva-byte-component/1` shape: two numeric scene spans, 3691 native raster cell spans and 4 crosswalk row spans (two semantic row changes; remaining spans preserve the sealed v3 JSON escaping only). `COMPONENT-REPLAY.json` verifies exact local replay of all three targets. **This component is relative to current BASIC650/towns2, not net-BASE.** Integrator must compose/rebase through its accepted current-source workflow; do not feed it alongside the old net-BASE BASIC component as independent common-base targets. Generic-merger admission is not claimed. The source scene diff is only four changed digit bytes inside the two declared numeric fields.

Reproduce only into a fresh output version using `rebase_plains_basic650.py` from this map workspace. The script refuses an existing folder and an unpinned current scene/plan. The packet is source-only; no installed file, save, setting, game/editor process, deployment, push or cleanup was accessed or changed.

Remaining blockers: Campaigns/Integrator ledger/source-authority amendment; reverify the exact selected plan and any additional castle/London overlay; historical seat/name/owner binding; unmanaged/default missions, compiled localization and any undeclared consumers; native compiler/roads/access/model/movement/battle/save testing. Exact 1180 site identity remains a held gameplay proposal. No whole-map or native correctness claim follows.
