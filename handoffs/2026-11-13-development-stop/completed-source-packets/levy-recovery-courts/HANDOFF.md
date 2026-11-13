# 1180 campaign: casualty-repair source increment and court reconciliation

Two concrete source deliverables are ready: a replayable **five-levy repair-only experiment** and an **actual candidate-bound historical court view**. This advances the campaign without new starting armies, invented nobles, calendar changes, blanket public-order bonuses or native operations. It does not certify a finished historical or playable campaign.

## Identified baseline and current local state

The content parent is the accepted BASIC650/towns2 component `29a6f898969ec61e25579da0722ec6465564dfcc183f932ac11e3e866a0b3156`, with scene `b07adb4f1768318eec6387326c135abac9916f75247182698557b94f64297498`. The current source plan is `22ddfbad8e6620729015d872cd02f83fb000bd86ecc694b3e56e42f762e5ceeb`. The exact EDB from its sealed base is 505,952 bytes, SHA-256 `b9f3f9c110894543917c3705032872b791cda842a2593c9b370ccda8b5bd1919`; it matches the plan's expected EDB. Captured bytes and the complete known plan are in `inputs`, with original locators in `CAPTURE-RECEIPT.json`.

The integrator's saved `local-update-execution-20261112-01/FINAL-LOCAL-UPDATE-HANDOFF.md` says this 503-type/222-provider candidate was installed without launching the game; installed receipt `6e58ef194624e24693e39f740a6935cfce3ea05533f2048b0d906d3bf41a4b40`, installer commit `d27d016d5631c2df887c97a8284d703bd3f7b978`. That is cited saved integration evidence, **not a new installed-tree or user-state inspection by Campaigns**. The separate 504-type York/Rouen city/guard packet was excluded from that update and remains a different pending source candidate. Do not conflate them.

No canonical Git probe, denied inventory, current installed-file walk, engine read, settings, game process, UI or save access was attempted here. The isolated content ancestry retains `c821b3e6ec5d65739a1dbd099cb4e98b93d3f62b`; published Main `fd8265ef...` is the integrator's reported context, not a newly verified checkout identity.

## Actual defect and implemented recovery experiment

The five new BASIC levy definitions are present in the 503-type EDU, but have **zero active recruit_pool or retrain_pool entries anywhere in the bound EDB**. Their 633 starting companies therefore do not gain a source building-pool casualty-recovery route from the starting-force component. This is a precise source finding; it does not deny merging units or prove every possible runtime repair path unavailable.

| Existing unit type | Companies / exact sites |
| --- | ---: |
| Innu Levy Archers | 2 |
| Native Levy Archers | 537 |
| Nile Bow Levy | 14 |
| Nubian Levy Spearmen | 10 |
| Sudanese Levy Javelinmen | 70 |

The experiment adds **25 retrain_pool entries**: one for each exact unit at each of the five existing civil core levels. Each uses explicit unchanged EDU ownership, initial pool **1**, nominal refill **0.25 per campaign turn**, cap **1**, and XP **0**. No original pool, core capability, construction/governor condition, recruitment slot or free-upkeep value changes. A matching recruit_pool for one of these types causes the producer to stop, rather than make a false repair-only claim. EE Peasants and its existing recruitment/religion routes are deliberately outside scope. No castle route is added.

All **633 companies / 633 sites** join an existing supported civil core and exact faction ownership in the current source. Their **35,608 nominal men / 35,912 nominal upkeep** already exist and are unchanged; these are not a new grant or a measured player's bill. All eight EDU cost fields and all type definitions remain exact. Actual repair prices, pool/strength fractions, upkeep, AI behavior and upgrade/XP retention are unmeasured. Repairs can restore existing soldiers; no new army, character, initial company, new unit type or fresh recruitment route is selected.

The pool parameters are a conservative provisional design, not a historical muster rate. Four unmodified turns to one nominal pool is not a certified year. The source remains `start_date 1180 summer`, `timescale 0.50`. The requested four turns per year is not activated or claimed; modifiers and native pool charges still need observation.

The maintainer documents M2TW `retrain_pool`, with fresh recruitment allowed if a recruit_pool also exists: [18/04 release](https://github.com/Pannoniae/rex/releases/tag/18/04), [exact keyword confirmation](https://github.com/Pannoniae/rex/issues/27#issuecomment-5308335506). [17/08](https://github.com/Pannoniae/rex/releases/tag/17/08) separately records retraining fixes. These are primary documentation, **not proof the protected executable implements every feature**. The plan-declared engine pin is preserved; it was not reread or executed.

`final/COMPONENT.json` is a single **seven-target cumulative net-BASE** component, ID `1180-basic650-towns2-levy-repair-experiment`. It carries all six prior targets byte-for-byte and adds the EDB. Do not stack it on the old six-target net-BASE component, apply its old spans to postimages, or combine it with the 504-type city packet by replacement. It introduces **zero asset files**, retaining the exact inherited 222-provider profile. The production helper needs a separately admitted finite seven-target profile; no old production guard is relaxed by this packet. Native activation remains false.

## Historical court data: completed source joins, no fabricated rulers

All **ten** Factions-nominated authored files match their exact contract pins in the immutable integration source. The current all-site scene retains the same **93 faction IDs** and all **65 original character headers**, despite its additional generic army records. All **seven seat references** match the actual source ledger's owner, region and coordinates. This closes those bounded derivative joins; it is not whole-repository parity or an installed-map certification.

The new court view carries the existing **56 safe research-metadata people**, all original evidence/source qualifiers, **seven opening-date decisions** and **eight evidence holds**. Every engine actor reference remains null. It creates no family records, kinship, heirs, native people, capital assignment, death or succession. The owner's 47 cited parentage edges remain research in its contract, not serialized engine families. **No complete family is certified.** The court view is additive Campaigns consumption, not a competing registry or personality edit.

`RULERS-AND-COURTS.md` is the readable source view; `court-review-01/COURTS.json` is the machine record. Louis/Philip co-kingship, Manuel/Alexios/Maria phase boundaries and other life-state uncertainties stay explicit. Source Alan/Roger/Henry labels do not supply historical bindings. A historical chronicle must not kill a character or force a war because a calendar date has arrived.

## Campaign state and concrete remaining order

`CAMPAIGN-STATE.json` separates current data from pending designs. The source has 1,613 military-covered sites, **1,610 civil villages, two towns and one large town**, and **65 playable / 28 nonplayable native lists**. Native selection lists are not accepted major/minor historical classifications. The user's minor-unselectable rule remains binding; do not guess the missing classification.

The village exception is preserved: ordinary units require no newly assigned persistent village commander. York and Rouen remain the two unresolved non-village persistent roles; London has a named character in source, not a historical identity certification. The 61 original named characters at village-class placeholders remain preserved for a separate placement/hierarchy decision. No optional higher-quality village commander-candidate unit is added and TWME conversion stays unproved.

The sourced hierarchy catalogue and capital candidates still need small approved native batches. The existing two-city/guard packet is source-validated but not part of this 503-type baseline. Do not silently promote the other 1,610 villages, assign capitals from source ordering, or invent governors from cosmetic officers. The existing writing contains **12 faction description bodies and six decision drafts**; handlers activated here: zero. Quarterly timing, life-state conditions and supported presentation/persistence hooks remain separate event gates.

Priority for the sole integrator is: consume the policy/court metadata now; review the 504-type hierarchy packet as a separate fresh-campaign profile; admit this finite repair experiment for later controlled testing; obtain exact dated/native role joins for York/Rouen; continue city/castle/capital corrections in small sourced batches. Existing garrison coverage and preserved user play need not wait for all-world biographies.

## Validation actually completed

**31 distinct focused methods pass: 23 recovery and eight court joins**, zero skips. Both suites pass again from their exact applied source patches; this is not 62 distinct methods. Recovery tests cover pool collisions, every selected level, old pool retention, ownership/cost/size, exact 633-site joins, wrong scope/activation, line endings, full inverse, reproducibility and publication readback failures. Court tests reject roster/selection/header drift, unsafe identity promotion and engine binding; seat drift stays held, with no capital emitted.

Applied repair CLI reproduces **all 13 producer artifacts byte-for-byte**, plus seven captured BASE inputs. The **actual frozen merger CLI** reproduces all seven native target files. All seven independent inverse applications restore their captured BASE. Uppercase component ID is rejected with exit 2 and no output. Applied court CLI reproduces its full JSON and source receipt exactly, and all four source-patch postimages match. No merger fork is used.

Initial TEST-01 had one incorrect test expectation: it expected CRCRLF while the actual EDB uses CRLF. Source bytes were inspected; the test was corrected and a separate doubled-CR fixture added. The unchanged producer handles both. The failed log remains; final TEST-02 passes all 23. Original previews and all old sealed packets remain unchanged. No uncertain write remains. Source receipt and manifest pins are rechecked before final publication.

## Exact artifacts and integration gates

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `final/COMPONENT.json` | 528474 | `50d02153fcb0a595a5f916533141dc6df29f11107046a8aab0a14f69f83a799c` |
| `final/payload/data/export_descr_buildings.txt` | 508737 | `be885facbbb5ce95df5d26563ed57993ec6534fd37b305f6af633cb20be77787` |
| `final/SOURCE-RECEIPT.json` | 21117 | `afd364d7a09c1191f3f65bfbb64bd1c4e1a3acde050e4ed7de5c649b9eb2b883` |
| `final/ROUTES-633.json` | 526413 | `05e6a56df24c949fa6ccd9b02e9f13cbfcb659ff2f490a9748a5ff707802f7b5` |
| `LEVY-REPAIR-SOURCE.patch` | 36016 | `fac6d48f97b2e050633a457a5150ef49469c7cbabf1fa23aa761f0d09e7f8f82` |
| `court-review-01/COURTS.json` | 137898 | `ee9ddad9963ffd6d10620c28cbb3797632a76814c94d2e74154623bb2512fba9` |
| `COURT-RECONCILIATION-SOURCE.patch` | 156669 | `f07f4d4309b09ca3dbad78a75e0f799c087c59f1e7dd0b63a0aa8648a7bbf037` |
| `CAMPAIGN-STATE.json` | 3132 | `4c7ef07da55428120a8fdb94d1c08ddea7184aa5bae17342275acdec41ef6fe3` |

Two patches are independent additive source deliveries: `LEVY-REPAIR-SOURCE.patch` adds the repair producer/tests/policy/docs; `COURT-RECONCILIATION-SOURCE.patch` adds the reconciler/tests and Campaigns research view. Neither deploys native files. The existing input contracts pin their actual source and are required for replay.

**No installation or gameplay is performed or authorized by these source tools.** Later designated testing must compare the no-change 503-type control and only this EDB derivative on the exact same engine: damaged unit offered repair, no fresh-unit card, queue/pool/cash debit, completion/refill, wrong faction/core, capture, AI, XP/equipment preservation, and full restart/save/reload. Preserve current settings, V4 fence/HOLD, all user saves and installed receipt. Qualification also needs the same build's capacity, localization, campaign turns and completed combat. This packet is source progress, not a playable-beta pass.
