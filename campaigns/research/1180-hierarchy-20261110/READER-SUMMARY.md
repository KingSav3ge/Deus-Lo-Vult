# First 1180 hierarchy review: four cities, not a world rebuild

**Start with York and Rouen.** Retain the sealed all-site candidate; these are review proposals, not native edits.

| Order | Source row | Proposed tier | Exact force review |
| --- | --- | --- | --- |
| 1 | York / `Yorkshire_Province` / England / `[2302,1168]`; town, population 2,000 | City 4 | Keep two Peasants; review two TRAINED companies. |
| 2 | Rouen / `Normandy_Province` / England / `[2358,1091]`; town, population 2,000 | City 4 | Keep two Peasants; review two TRAINED companies. |
| 3 | London / `London_Province` / England / `[2330,1127]`; large town, population 3,800 | City 4; separate capital proposal | Preserve all seven original companies. Quality audit only; no new-company grant. |
| 4 | Paris / `Ile_de_France_Province` / France / `[2378,1082]`; village, population 400 | City 4; separate capital proposal | Keep original bodyguard; review one BASIC and two TRAINED companies. One ELITE company is capital-conditional. |

City 4's non-capital design is **two BASIC + two TRAINED**. Accepted capital authority adds **one ELITE**. London/Paris capital mappings remain proposed, with no accepted native flag or inferred first-settlement rule. Original quantity credit does not certify original unit quality.

**Core/wall gate:** `core_building stone_wall` is the mechanical city4 pairing candidate under the reported one-less city-core constraint. It is stone, wall level 2, with three recruitment and four free-upkeep slots. This is not a tested city4 load or a period-model approval. Its construction minimum `large_town` is a different concept. It requires `governor_present 1` and `market market`, neither of which may be fabricated. All new population assignments remain null.

Compared with the three palisade sites, that core changes recruitment/free-upkeep slots by +2/+2, coded growth by −1 and trade income by −6; human happiness/law/loyalty conditional values move from −4 to −2. London has smaller slot deltas. These are source-coded values, not native percentages. Do not import York's 1250s tower/later wall circuit, Rouen's post-1204 castle, London's later concentric Tower, or Paris' 1190 enclosure/completed later cathedral. If a stock model implies later fabric, hold native promotion rather than force a mismatched core.

**Assets request:** [final/ASSETS-HIGHER-TIER-REQUEST.json](final/ASSETS-HIGHER-TIER-REQUEST.json), SHA-256 `3b797a84d36260374052d6e05d63da2fada38d1d365fcda7bf59d7cd92b8308e`. Five exact proposed tuples; no current placement authority:

- York/Rouen: `Sergeant Swordsmen`, two each. First-pair total: 240 nominal men, 336 upkeep, 3,360 replacement value.
- Paris later phase: one `Peasants` plus two `Sergeant Swordsmen`; conditional capital ELITE: one `Dismounted Mailed Knights`.
- `Armored Sergeants` is an alternative, not an additional grant. Higher-cost `Dismounted Feudal Knights` requires another budget review. No stat discount or treasury debit.

Assets must assess actual 1180 role/band, each owner palette and physical graph, true costs and recruitment conditions. Existing London units need evidence, not replacement. These are preparatory reviews against the current scene/EDU/models; typed authority must be explicitly rebound after any approved hierarchy changes.

Karak remains a separate castle-centred tier 3 versus town-centred tier 2 decision; its native castle pairing is unverified. Mystras, Mansura, Galacum and Cornwall_Review retain all four date/identity holds. No invented rulers or demographic estimates are used.

**Next:** review the two town tiers; resolve era-correct core/model, population thresholds and market/governor prerequisites; obtain exact trained-role support; separately review capital/original quality; only then stage a new source amendment. Detailed evidence and source consequences are in [HANDOFF.md](HANDOFF.md) and `final/FIRST-BATCH-4.json`.

21 checks pass; two actual CLI runs reproduce all six outputs. The all-site candidate and historical catalogue remain unchanged. Native tests and mutations: zero.
