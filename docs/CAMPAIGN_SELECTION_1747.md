# Campaign schedule: 2 November 2026, 17:47 UTC

Ian's latest explicit decision selects:

| Era | Selected years |
| --- | --- |
| Early Medieval | 1060, 1100, 1180 |
| Middle Medieval | 1225, 1280, 1330 |
| Late Medieval | 1380, 1428, 1444 |

The map currently being developed is the **1180 campaign under development**,
retaining **summer 1180**. Its existing placements and owners still require dated
evidence or explicit holds. This is no longer just an unselected editing fixture;
the literal `Ascendance_Editing` native folder name remains unchanged. Selection
does not certify historical placeholders or native campaign playability.

The source metadata uses bookmark schema version 2. Exactly nine entries are
selected. The 1180 authoring scenario carries `development_season: summer`; its
exact day and native engine-season binding remain unresolved. All 54 official
starting-state fields remain null. No artificial January date is introduced.

Seven prior bookmark scenarios remain byte-for-byte at their original paths:
1066, 1096, 1185, 1220, 1337, 1378 and 1415. Their explicit superseded-reference
records pin those bytes and identify the replacement bookmark. Their event and
research files retain original dates, IDs, citations, caveats and reciprocal joins.
These are historical evidence references, not seven additional selected starts.

Newly selected years receive empty research/event links until dated evidence is
reviewed. Only the unchanged 1280 and 1444 selected scenarios retain their existing
links. The catalogue still preserves all 22 inert event records; five currently
belong to selected starts, and seventeen belong to historical references. No event,
ownership, ruler, army, treaty or succession is automatically moved to another year.

Run ordinary source validation and isolated review bundles:

```powershell
python -B tools/build_campaign_candidates.py --root .
python -B tools/build_campaign_candidates.py --root . --review-bookmark campaign_1180
python -B tools/build_campaign_candidates.py --root . --output C:/DLVA-Review/current-starts
python -B tools/audit_campaign_build.py --root . --output C:/DLVA-Review/current-starts
```

The output has exactly nine selected folders, including 1180 and 1428, and no old
1066/1415 folders. The independent input audit requires all sixteen source scenario
files: nine selected and seven pinned historical references. With the quarterly
policy/module it requires 45 exact input hashes; without them, 43. Missing old
evidence cannot silently reduce the contract.

`build_campaign_candidates.reference_review(root, old_id)` permits an in-memory
historical evidence review with explicit superseded status. It never emits an
extra campaign folder. Earlier 1066 starting-plan and quarter tools remain useful
as historical review evidence, not 1180 or current-schedule setup. Starting-state
reports identify superseded candidate scope; their current-nine territory rows do
not copy those old ownership proposals.

The native summer-1180 source and overlay declarations remain byte-identical,
including the existing `0.50` timescale. The user's four-turn design remains in the
separate authoring calendar contract; M2EX loader/API, global turn origin, calendar,
aging and save/reload are unverified. This migration changes no native file and
clears no held QA-runner or runtime gate.

Campaigns owns these config/schema/report/test changes. Factions & Personalities
and Research supply dated evidence and proposed stable identities, without another
config/native writer. The integrator alone admits changes and owns the shared map.
The 1180 starting-condition request records the specific evidence interfaces.
