# Cycle 5 April Byzantine opening copy

**Status.** Released for offline Campaigns review. Native activation is held.

**Base.** Alpha 1.4, private ref `codex/alpha14-source-sync-20261120`, commit `49ab5592fd28680e5391c82275154d2b5c074fe4`, tree `441414e451b66f2dcba57894aff4399f6db7893c`.

**Scope.** Four additions under `reports/dlva-cycle5/campaigns-byzantine-opening-copy-v1/`. `COPY.json` contains the English selector brief, historical qualifiers, and three notice drafts. `PREVIEW.md` renders them against the exact Cycle 4 fixture. `render_preview.py` reads six pinned Git inputs and calls the existing Cycle 4 classifier for all nine cases. This handoff records the evidence and receiving contract. Campaigns owns the preview. Integration owns receiving. No active selector or faction description appears in the patch.

## Evidence applied to the opening

- Manuel I retains senior authority on **14 April 1180 Julian**. His son Alexios II is already junior co-emperor and designated heir. The opening copy uses **about ten** under the September 1169 convention. The 1168 reading gives about eleven under the corresponding autumn convention. Neither an exact birthday nor an engine age is selected. Magoulias's note 466 presents the two readings and points to Peter Wirth for the 1169 date. Stone's indexed article also gives September 1169 and co-emperorship by 1171. Van Dieten lists 1168 with 1169 as a possibility. The article index was readable; direct access timed out. [Choniates, Magoulias translation, note 466](https://www.mercaba.es/bizancio/anales_bizantinos_de_coniates.pdf#page=418) · [Stone, indexed article](https://www.roman-emperors.sites.luc.edu/alexiicom.htm) · [Van Dieten, Biographisches Lexikon](https://biolex.ios-regensburg.de/BioLexViewview.php?ID=430)
- In Magoulias's edition, 24 March 1171 labels the Blachernai oath of allegiance to Manuel's son. The later crowning in the passage concerns Béla III of Hungary. The child's exact coronation day remains unassigned. [Choniates, printed p. 96](https://www.mercaba.es/bizancio/anales_bizantinos_de_coniates.pdf#page=131)
- Maria of Antioch governs as regent only in the later minority government. The adult protosebastos Alexios Komnenos is Manuel's nephew and a distinct adviser. The selected game's 20-year-old general Aleksios remains a separate source actor. This copy updates the old unresolved April title and approximate age for review while the original fixture and the household feasibility handoff remain exact. [Hamilton, Cambridge chapter summary](https://www.cambridge.org/core/books/abs/leper-king-and-his-heirs/prince-reynalds-initiative/7E0717BA0DEE1F9D061000E95B37AD8B)

## Event binding assumptions

| Exact Cycle 4 ID | Visible treatment and gating |
|---|---|
| `byzantium.manuel_i_death` | 24 September 1180 remains the historical day. Review from the second completed round, at the 1 October boundary, depends on compatible confirmation. |
| `byzantium.alexios_ii_succession` | After confirmed death, the existing junior co-emperor succeeds to senior authority as a minor. No independently assigned day or turn. |
| `byzantium.maria_of_antioch_regency` | After confirmed succession and confirmation of the named regime, Maria governs for her son with the adult adviser. No independently assigned day or turn. |

One compatible, fully confirmed synthetic observation renders all three in dependency order. A missing confirmation holds its dependent notice. Incompatible results suppress the affected chain. The preview has no effect route, clock hookup or persistent delivery claim.

## Reproduce and receive

Run against a Git store containing the pinned Alpha 1.4 base:

```sh
p=reports/dlva-cycle5/campaigns-byzantine-opening-copy-v1
python3 -I -S -B "$p/render_preview.py" --repo . | cmp - "$p/PREVIEW.md"
```

All nine inherited cases and seven new copy refusals passed. The exact Cycle 4 verifier separately passed all 21 checks. The patch adds exactly four offline files, the cold-applied preview matches byte-for-byte, and the inverse restores the Alpha 1.4 tree. The Summer 1180 scene at 0.50, 414 native inputs and 40 provider routes remain exact. No native tests ran. Native delivery still needs accepted actor and minor/office bindings, a qualified completed-round observer, effective localization and a save-aware message sink. No Forge mutation is requested.
