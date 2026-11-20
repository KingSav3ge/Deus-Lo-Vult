# Cycle 4 Byzantine opening and succession fixture

**Status.** Released for offline Campaigns review. Native activation is held.

**Base.** Alpha 1.3, private ref `codex/alpha13-source-sync-20261120`, commit `15c717beca42acafc4f2a7b1f1126d73d89587dd`, tree `7b040f183e1e13959ffb4ef2cbceb5252ef4d768`.

**Scope.** Campaigns authored `FIXTURE.json`, `verify_fixture.py` and this handoff under `reports/dlva-cycle4/campaigns-byzantine-transition-v1/`. Integration receives the patch. Factions retains person and office bindings. Systems retains actual callback and persistence design.

| Phase or proposed logical event | Historical evidence | Proposed rule for review |
|---|---|---|
| 14 April 1180 Julian, Spring design opening | Manuel I is alive and is the senior emperor. Earlier junior titulature and exact April age for Alexios II remain unresolved. | Opening context only. No post-Manuel regency is present. |
| `byzantium.manuel_i_death` | Bernard Hamilton's publisher summary reports 24 September 1180. | The date falls inside played interval 2, 1 July to 1 October. Review can begin after the second completed round only with compatible confirmation. |
| `byzantium.alexios_ii_succession` | After Manuel's death, his minor son Alexios II succeeds. The reviewed source supplies the sequence and minority. | Require confirmed death and confirmation of the distinct minor successor. No independent day, played-round anchor, adult actor promotion or hereditary flag. |
| `byzantium.maria_of_antioch_regency` | Alexios II is the minor emperor. His mother Maria of Antioch is regent, assisted by the distinct adult protosebastos Alexios, Manuel's nephew. | Require confirmed succession and the named government. Dependency ordering allows review in the same observation once all facts are known. It implies neither a separate historical day nor an interregnum. |

The prior chronology handoff's wider Byzantine claims were sealed and carried forward. Its 13 April label is superseded by the accepted 14 April design already pinned in the Cycle 1 household receipt and Systems calendar. The Cambridge publisher summary was read directly and supports the death day as printed, the minority and the subsequent regency. It supplies no independently measured native dates or verified household ages. [Cambridge chapter summary](https://www.cambridge.org/core/books/abs/leper-king-and-his-heirs/prince-reynalds-initiative/7E0717BA0DEE1F9D061000E95B37AD8B)

**Date sensitivity.** The printed death date and a synthetic September-only range lead to the same 1 October review boundary. A synthetic 30 September–1 October range has no single quarter boundary, and an unknown day supplies none. Those ranges exercise the rule and supply no alternative historical dates. A compatible late confirmation can still qualify for review while retaining the historical date. Missing facts hold the chain. An incompatible death, displaced incumbent, or incompatible succession prevents review of the affected historical outcome. No observation forces a ruler change.

**Current representability.** The frozen `1180 summer` / `0.50` Byzantine scene still has Adrianos at Durrës and no family records or explicit heir. Its adult general Aleksios is a separate source actor. Neither carrier binds a historical person here. The previous isolated Manuel header is a separate held postimage. Native work still needs an admitted Manuel identity, a qualified off-map/minor household and succession contract, distinct bindings for Maria and the adult adviser, and an engine model for a regent governing during a minor's titular reign. It also needs a verified completed-round signal and origin, localization and effect routing, and save/reload behavior. No actor creation, death command, regency effect, change of capital, or live text is included.

**Checks and inverse.** The verifier pins seven Git inputs and tests the live/opening distinction, four date cases, nine dependency cases and seven refusals. The producer checked the earlier research archive and its chronology member against their recorded digests. The source-only forward patch adds three files. The exact inverse restores the Alpha 1.3 tree. All 414 native inputs and 40 provider routes remain exact. No native tests ran and no startup gate was added.

From a repository containing the exact baseline, run:

```sh
python3 -I -S -B reports/dlva-cycle4/campaigns-byzantine-transition-v1/verify_fixture.py --repo .
```

Integration can receive this as offline evidence. No Forge change is requested.
