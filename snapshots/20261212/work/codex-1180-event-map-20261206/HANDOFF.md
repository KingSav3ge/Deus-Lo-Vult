# 1180 campaign events handoff

Codex expanded the staged event design for Spring 1180 through December 1699. The baseline is the local `main` checkout of `KingSav3ge/Deus-Lo-Vult` at `1bce76fa19d85157ad148284a803ee1ee5e90bb1`. The packet is under `work/codex-1180-event-map-20261206`, outside the checkout. The shared repository ledger designates Claude as the implementation owner.

| File | Scope | SHA-256 |
| --- | --- | --- |
| [README.md](README.md) | Calendar, probabilities, outcome locks and incident-stage rules | `392fdf49256100a154fbed34941b23316fae61ab8c444ce2ff60136ef6297a36` |
| [TIMELINE.md](TIMELINE.md) | 195 dated entries and 81 follow-on links | `17f55cdaf36beb0032f9c93d198605e9e3b9bced4ed85b0aeb71fee2c084360f` |
| [CAMPAIGN-EVENTS.md](CAMPAIGN-EVENTS.md) | 20 alternate-history follow-ups, 10 incident stages and 34 recurring cards | `493d32047f15200d1c4a199ba4a76e8632698f69f29a437c5ca3413fc4579906` |
| [EVENT-MAP.json](EVENT-MAP.json) | Schema v3, 494 dated outcomes, 192 campaign outcomes and 231 historical references | `2a3755154cb906a438e033d734e352728325c0ce33baf429c34f69280059a5e0` |

Offline validation covered the quarter calendar and cutoff, five-year openings, shock probabilities, unique event and outcome IDs, locks, source references, prerequisites and acyclic incident chains. Existing event records were preserved. Schema v3 adds an incident follow-up record, finalized parent predicates and witnessed outcomes without weights. Native actor and settlement IDs, conditions, effects and save persistence are pending.

The installed Imperial scenario declares an 1180 summer start with a timescale of 0.25. The design uses Spring 1180 and a December 1699 cutoff on new content. Confirm the live quarter and actor bindings before dispatch. Use the 1202 Levant earthquake and Fourth Crusade route to exercise a one-time occurrence, local exposure and exclusive dated branches.

For incident dispatch, begin with the grain shortage. Confirm a finalized contract opens a check for its own shipment. Save before receipt and reload after recording partial delivery. Confirm only received grain enters stock, then save and reload again and check that the same shipment can open one hearing. Run a second shortage using local reserves and check for the absence of a shipment stage. Exercise a final allowed result in 1699-Q4 and a due date in 1700.

The [donor mechanic list](MECHANICS-FROM-DONORS.md) identifies 31 DLVA features and their installed sources. Use each new campaign card’s feature numbers to find relevant state, effects and donor provenance.

## Handoff summary

The 1180 campaign packet adds 55 designs and totals 195 dated entries plus 64 cards driven by campaign state. The first integration slice exercises one earthquake, the Fourth Crusade route decision and the grain shipment chain. Calendar and catalogue checks passed offline. Reserve campaign runtime dispatch and save/reload for the implementation slice.
