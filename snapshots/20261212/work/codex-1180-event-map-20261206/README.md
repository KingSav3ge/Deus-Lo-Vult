# DLVA 1180 campaign historical event map

**Spring 1180 through December 1699.** The map covers 195 dated entries across Europe, Africa, Asia and the Americas. It has 30 high-likelihood environmental shocks and 165 historical groups with 494 mutually exclusive options, including 29 documented near-misses. Twenty alternate-history follow-ups, 10 incident stages and 34 recurring events add 192 options driven by the campaign. [Historical timeline](TIMELINE.md) · [Campaign events](CAMPAIGN-EVENTS.md) · [Event data](EVENT-MAP.json) · [Donor mechanics](MECHANICS-FROM-DONORS.md)

## When an event becomes eligible

The window opens five years, or 20 quarterly turns, before the historical reference quarter. Windows that would already be open at the start begin in Spring 1180. Historical references keep the precision of the evidence. For year-only references the schedule uses the first quarter unless a researched season supplies a better fit. An exact day remains a historical label within the corresponding civil quarter. For example, the proposed window for the January 1693 eastern Sicily earthquake opens in Winter 1688.

The intended calendar divides the campaign into 2,079 civil quarters from Spring 1180 through Autumn 1699. April 14 is the opening date used for design review. December 31, 1699 is the inclusive cutoff for new authored events. Existing treaties, recovery and ordinary play can continue past it.

## High-likelihood occurrences

Earthquakes, eruptions and well-attested weather anomalies can still occur after the player changes the political map. Their effects follow geography, season, exposure and the current world. An eruption can be very likely while a distant famine depends on regional harvests, stores, trade and relief. Climate cases with wider reconstruction uncertainty use regional bounds and shared exposure limits.

| Profile | Five years to one year before | Historical quarter or season | Full-window chance |
| --- | --- | --- | --- |
| Quarterly | 4%, 7%, 10%, 13% and 16% per quarter, with four checks in each band | 60% | 95.24% |
| Seasonal | 14%, 20%, 26%, 32% and 40%, with one check in the relevant season each year | 80% | 95.85% |

These are proposed game rates. They apply while an occurrence is outstanding and assume every scheduled check is available. The physical occurrence receives one persistent record. Its local effects use that record and each region’s exposure. The 1314–16 wet summers, for example, can hurt harvests without requiring the same famine in every campaign. [Great Famine hydroclimate study](https://www.nature.com/articles/s43247-020-00016-3)

## Outcomes and near-misses

Each group shares one campaign lock. The group opens only when its common world conditions hold. Individual outcomes then require their own evidence from the simulated campaign, such as an actual claimant, port access, a siege result, a diplomatic agreement or a recognizably viable court. A witnessed outcome settles the group as soon as its terminal conditions are met. Where the campaign simulates a discretionary AI decision, the proposed opportunity chance is 18% per qualified quarter, rising to 35% on the last eligible quarter. Then the engine draws from the weights of eligible outcomes only. Accepted in-game choices and signed agreements can settle the group directly when the game exposes those decisions.

One qualifying branch acquires the group lock. Save the selected outcome before dispatching it, and store an effect receipt so retrying after interruption gives the same result once. If the window closes without qualifying conditions or a winner, the group expires and the current world state continues. Conditions for a later event use the actual result and the current state. A dated notice should record a pending outcome until its effect can be applied or its notice-only disposition confirmed.

| Group | Historical path | Near-miss and its required conditions |
| --- | --- | --- |
| Fourth Crusade route | Divert to Constantinople with transport leverage and a viable Byzantine bid | Continue to Egypt with a funded or renegotiated transport contract and usable expedition. The choice locks the Constantinople route for that expedition. [Fourth Crusade accounts](https://sourcebooks.fordham.edu/source/4cde.asp) |
| Marienburg after Grunwald | The victorious coalition fails to take the Order’s seat, then bargains | Take Marienburg if the coalition sustains the siege, defeats the garrison and captures the city before relief. [Polish History Museum](https://muzhp.pl/en/calendar/bitwa-pod-grunwaldem-en) |
| Armada | The Channel rendezvous fails and the fleet withdraws or disperses | Parma and the fleet actually meet, retain a usable landing approach and can sustain a crossing. Invasion resolution remains a later stage. [Library of Congress](https://www.loc.gov/collections/sir-francis-drake/articles-and-essays/drake-biography/armada/) |
| Hadiach | The proposed compact never yields durable federal government | A Grand Principality of Rus’ takes effect if the estates ratify enforceable terms and the Hetmanate can sustain a governing coalition. [Encyclopedia of Ukraine](https://www.encyclopediaofukraine.com/display.asp?linkpath=pagesH%5CA%5CHadiachTreatyof) |

The timeline also covers processes that span several years. Black Death emergence and later epidemics use exposure and local response, while the calendar supplies a research window. Indigenous polities have their own gates and outcomes for contact, diplomacy, resistance and continuity. Tordesillas defines terms for its signatories, and ownership in the Americas still follows events on the map.

## Events generated by the campaign

A divergence can open a follow-up once the original outcome has finished and the same people, claims or obligations can still be identified. A Sicilian commune agreement can lead to a congress that negotiates a port charter. If the granting authority changes, another stage lets the successor decide whether to recognize the same charter.

A recurring incident needs fresh evidence after its cooldown. Two poor harvests can open a reserve decision. A town that contracts for grain can later record full, partial or failed delivery. Only usable grain actually received enters stock. A partial or failed delivery can open a later hearing for the outstanding contract. Opening local reserves closes that incident’s contracting branch.

An incident stage opens only after its predecessor finishes. Its inclusive interval starts from that result’s finalized quarter, within the card window and the December 1699 cutoff. The stage inherits the same incident and obligation. Verified results such as a grain receipt, work inspection or garrison payment resolve independently of the discretionary prompt allowance.

The proposed starting limit is one discretionary prompt per receiving faction per quarter. Prioritize eligible follow-ups approaching expiry, then older incidents. Only options whose costs, participants and local conditions qualify can be offered. [Campaign events and installed game references](CAMPAIGN-EVENTS.md)

## Campaign integration

The design is staged against local repository commit `1bce76fa19d85157ad148284a803ee1ee5e90bb1`. The repository’s older support policy and the installed scenario use older date labels. The installed Imperial scenario declares `start_date 1180 summer`, `timescale 0.25` and `end_date 9999 winter`. Its separate `descr_events.txt` is a comment-only stub, while `campaign_script.txt` already contains scripted notices and one-shot counter guards. The existing campaign catalogue provides a cross-reference for Gelnhausen, Manuel’s succession, the French crown and Thessalonica. Gelnhausen is opening context because the recorded April 13 judgment precedes the April 14 design target.

For a first native slice, bind the calendar to the actual opening and save-state clock, then qualify one event in each path. The 1202 Levant earthquake exercises a global occurrence and local exposure. The Fourth Crusade exercises a real opportunity, mutually exclusive route selection and a separately gated siege result. Add later groups after the same controls work with valid actor, settlement, route and localization bindings. Research outside exact represented geography can use a supported external notice or a separately documented spillover effect. The staged map leaves the bindings and native playtests open.
