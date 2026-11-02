> Current schedule (Ian, 2026-11-02 17:47 UTC): **1060,1100,1180 / 1225,1280,1330 / 1380,1428,1444**. Summer 1180 is the campaign under development. Prior bookmark discussions below are historical; their dated evidence is not retimed. See [the migration contract](../docs/CAMPAIGN_SELECTION_1747.md).

# Dated campaign starting-state review

Current entrypoint: `campaigns/start-plans/1066-english-pilot-02.json`, the
**7 January 1066** proposal. Intended late years remain **1378, 1415, 1444**;
1428 is superseded research provenance. The July pilot and its old pending-year
wording below are retained as history and do not describe the current selection.
See [the follow-on](CAMPAIGN_1066_ENGLISH_PILOT_02.md) for current decisions.

This increment adds a non-installing planner for the changing region map. It reads
the existing campaign builder, nine selected scenario inputs, registry and native
fixtures. It does not upgrade the research-only scenario schema, emit native
campaign files, allocate faction slots or activate event scripts.

The first pilot is a **1066 summer hypothesis**, reviewed at the analyst-selected
Julian label `1066-07-01`. The official start remains null. Harold Godwinson joins
the existing crowned-role evidence by its exact person, entity and claim IDs.
His coronation/death boundary days remain held. Character age, location, armies,
diplomacy, institutions and religion are unresolved.

Four principal-place crown-jurisdiction candidates are supplied: London, York,
the actual Lincoln, and Shrewsbury, all under `DLVA-0021`. These are field-scoped
inferences; they do not certify county or duchy boundaries. The actual Lincoln is
`Lincoln_Alt_Province`, index 844. `Lincoln_Province`, index 6, identifies the
Clyde review district. Exact index/region/settlement checks prevent that join trap.

Shrewsbury's England candidate differs from the fixture's Wales owner. The
Domesday evidence records pre-Conquest royal/sheriff holding, rather than a July
observation; continuity into the summer hypothesis remains explicit inference.
Roger's later position is not assigned to 1066. Property lordship is kept distinct
from crown jurisdiction. No native transfer is generated.

Sources are the translated primary [Anglo-Saxon Chronicle](https://avalon.law.yale.edu/medieval/ang11.asp)
and the scholarly primary-source database [PASE Domesday, Roger 4](https://pase.ac.uk/domesday/person/39267/).
The plan retains exact locators, access dates, scope, confidence and limits.
Open Domesday direct retrieval returned HTTP 403; that access-limited lead is not
required by the planner or substituted for the accessible PASE evidence.

## Run

From a repository containing this patch, choose a **new external output folder**:

```powershell
python -B tools/review_campaign_start.py --root . `
  --plan campaigns/start-plans/1066-english-pilot-02.json `
  --output C:\Users\ian_c\AppData\Local\Temp\dlva-campaign-review-new
python -B -m unittest discover -s tests -p test_campaign_start_review.py
```

The source crosswalk must match the plan's recorded SHA-256. The tool inventories
the editor fixture and runtime overlay separately. Ownership comes from the
containing `faction` section; `faction_creator` is retained as provenance only.
Characters are inventoried by source name and age without copying old coordinates
into the plan or certifying their historical identities.

Outputs are a JSON review, entity/year and territory/year CSV crosswalks, and a
hash manifest. CSV blank owners mean unresolved. Registry intervals are research
triage only; every exact-date validity stays unverified and no faction is selected
or removed on that basis. The 1066 candidate does not propagate into other starts.

## Connect the revised map

Supply `--target-crosswalk path.json --migration migration.json`. The migration
must contain exact raw-byte SHA-256 identities and a complete many-to-one partition:

```json
{
  "schema_version": 1,
  "source_crosswalk_sha256": "64 lowercase hexadecimal characters",
  "target_crosswalk_sha256": "64 lowercase hexadecimal characters",
  "groups": [
    {"target_region": "carrier_region_id", "members": ["old_region_id", "another_old_region_id"]}
  ]
}
```

The example shows shape only; a real file must cover every active nonwasteland
source and target exactly once. A changed target without this partition is
rejected. Duplicate membership, omitted constituents, stale hashes and removed
target references are rejected. Mixed known owners stay in conflict; a known
principal place plus unresearched constituents stays incomplete. Even unanimous
evidence produces a candidate pending geographic review, never a native owner.
There is no majority-owner, nearest-town, coordinate or rebel fallback.

## Coordination and remaining work

Source `8dc1c13` selects 1415, retained by current direction. The earlier Forge
1428 request is superseded research provenance; it neither changes the bookmark
nor blocks 1415. Retain its evidence without copying its holdings into 1415.

The map integrator supplies the accepted region migration and principal-place
associations. The factions owner supplies reviewed native actor allocations and
political abstractions. Next campaign work must expand dated world holdings and
starting characters/armies, resolve an actual start date and engine calendar,
then implement native scenario/event adapters and validate gameplay on one build.
The held campaign receipt guard remains untouched. Offline reviews and generated
research bundles do not establish editor, campaign, battle, end-turn or save/reload
success.
