# DLVA 1180 opening forces
**Status: design and scoped six-line pilot, not installed or game-tested.** Uses the current 950-settlement MSI receiver, not the older 1,613-settlement GitHub scene.

## What opens today

| Scope | Observed |
| --- | --- |
| Settlement garrisons | 940 of 950 have a same-owner resident army; 393 include peasants, of which 301 are entirely peasants. |
| Missing resident forces | 10 settlements, including Lyon, Ajdabiya and Najera. Najera also has a Castilian army on the marker despite Navarre owning the city; treat as an ownership/actor reconciliation case, not a Navarre garrison. |
| On-map land forces | 158 off-settlement army records; 52 contain peasants, 22 consist entirely of peasants. A bodyguard-only field actor is a retinue/escort, not a free full army. |
| Town Militia eligibility | 98 of 156 active named factions, covering 338 of their settlements, have no owned unit whose English title is exactly Town Militia. This is a missing regional militia slot or binding, not licence to give them another culture's unit. |

Population, tier, walls and town/castle state stay as built. Use base settlement tier for defence strength; add the capital bonus only with a receiver-bound capital mapping or direct game verification. The first settlement in each faction block is a clue, not authority by itself. A neighbouring field force is not a resident garrison.

## Garrisons

Basic = Town Militia, using a culturally appropriate admitted unit and existing in-game model. Trained = local regular foot or trained missile troops. Elite = restricted defensive guard, not a ruler's generic bodyguard. Companies use their existing unit sizes. The standard is a target, not an automatic top-up; credit real resident troops in their proper bands and preserve reviewed historical forces.

| Opening settlement | Ordinary complement | Verified capital bonus |
| --- | --- | --- |
| Village | 1 Town Militia | +1 Town Militia |
| Town | 2 Town Militia | +1 trained |
| Large town | 2 Town Militia, 1 trained | +1 trained |
| City | 2 Town Militia, 2 trained | +1 elite |
| Large city | 2 Town Militia, 2 trained, 1 elite | +1 elite |
| Huge city | 2 Town Militia, 3 trained, 1 elite | +1 elite |
| Motte-and-bailey | 1 Town Militia, 1 trained | +1 trained |
| Wooden castle | 2 Town Militia, 1 trained | +1 trained |
| Castle | 1 Town Militia, 3 trained | +1 elite |
| Fortress | 1 Town Militia, 3 trained, 1 elite | +1 elite |
| Citadel | 1 Town Militia, 3 trained, 2 elite | +1 elite |

- No new named garrison commanders for villages, towns, motte-and-bailey sites or wooden castles. Where a native formation requires an actor, qualify a generic garrison host on the exact engine before deploying. Preserve existing political/family actors and record exceptions, especially a low-tier capital.
- Distinguish merchant towns, frontier fortresses and military capitals by trained troop mix rather than universally increasing quantity. Trained bow/javelin troops only where local.
- Peasants belong in separately triggered siege emergencies, not the permanent roster. No peasant-only defence substituted with a bodyguard or assumed regional loan.
- Rebuilding empty sites starts with exact owner/host reconciliation, then the tier floor and whichever lawful local roster is missing. Jiroft still needs a Kerman garrison after its proposed ownership change; do not use Hormuz's army or assume Kerman owns the generic ME Town Militia ID.

## Field armies

| Opening role | Design target |
| --- | --- |
| Household escort or small patrol | Keep the existing leader/retinue if present; normally 1–3 local companies. Use a proper spear/regular foot or local light/missile complement as the task calls for. |
| Frontier detachment | 3–5 total companies; at least one reliable line company and a scouting/ranged element where doctrine supports it. For horse-based factions use an appropriate mounted screen; do not force cavalry onto incompatible factions. |
| Main host | 5–9 total companies as a provisional design bracket, not a blanket grant. A coherent line, at least one useful support element, and a faction-specific advantage. Add elites and siege trains only when an opening formation specifically warrants them. |
| Minor or isolated faction | Defend the capital first. Give it a small mobile element only when warranted; avoid field host duplication and movement-denial by bloated armies. |

A line or spear company is normally a better peasant replacement than a second bodyguard. Keep historical commanders, retinues, traits, positions and non-placeholder units unless an explicit whole-army redesign is approved. Never use a uniform cavalry/archer quota across all cultures. Peasant-only stacks need a role adjudication before any merge or removal. Compare upkeep and soldier counts per faction; the starting endowment does not authorize treasury changes, stockpiled experience, blanket elite upgrades, or new recruitment rules.

## Exact staged pilot

Four resident swaps: Canterbury (one), Wizna (one), Philomelion (two). All become a locally owned Town Militia and retain nominal company size. Two field swaps are separate: William Marshal retains his bodyguard and gains Levy Spearmen in place of one Peasants; Almohad commander Asad swaps one ME Peasants for Berber Spearmen. No company was added, no actor was moved and no other line changed. Nominal total upkeep goes down 37 across these exact six swaps, while the two field companies each have eight fewer nominal soldiers. No statement of native unit scale, strength balance or actual paid upkeep.

The pilot does not finish the tier floors or fix unowned unit/host cases. After a scope and ownership join, test starts for a city and an exact field action, plus one turn and an isolated save/reload. The previous Jiroft candidate shares the same scene parent and must be rebased explicitly, not combined by copying one staged scene over the other.

## Files
- SETTLEMENT-GARRISON-DESIGN.csv: all 950 settlements with tier floors, current companies and exact local militia admission scan.
- FIELD-ARMY-DESIGN.csv: the 158 land field stacks; recommended review path per stack, not speculative promotions.
- OPENING-STACKS.csv and PEASANT-REPLACEMENT-QUEUE.csv: exact starting records and reasons for held swaps.
- OPENING-FORCES-PILOT.diff/json: small review-only candidate and reproducible receipt.
