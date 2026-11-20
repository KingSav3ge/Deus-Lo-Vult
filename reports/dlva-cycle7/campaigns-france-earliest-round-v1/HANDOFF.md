# Cycle 7 · France’s first played round

**Status.** Released for offline Campaigns review. Native activation is held.

**Base.** Alpha 1.6, private ref `codex/alpha16-source-sync-20261120`, commit `de45ca94d7b2b15ad77f666c119bdca0afd01485`, tree `04100170c940475b0d85a3493ee30259d67ccbca`.

**Scope.** Four additions under `reports/dlva-cycle7/campaigns-france-earliest-round-v1/`. `FIXTURE.json` contains the events, authored notices, exact pins and synthetic scenarios. `review.py` validates and renders `PREVIEW.md`. This handoff records the boundaries. Campaigns owns this review path. Integration owns receiving. No actor or site join is proposed.

| Julian historical day and ID | Evidence and wording |
|---|---|
| 28 April 1180 · `france.bapaume_wedding_celebrations` | Philip II and Isabelle of Hainaut celebrated their wedding at Bapaume. The marriage blessing belongs to Arrouaise (Tronc-Bérenger). Gislebert places the marriage at Bapaume in his account. Viard’s editorial note 54 distinguishes the blessing from the celebrations. |
| 29 May 1180 · `france.saint_denis_consecration_second_crown` | At Saint-Denis on Ascension, Isabelle was consecrated and crowned queen, and Philip wore the royal crown again alongside her. Gislebert §94 and the Viard chapter on Philip’s second crowning support the distinction. Philip’s first coronation stays on 1 November 1179, before the April opening. |
| 28 June 1180 · `france.trie_gisors_ivry_renewal` | Philip II and Henry II renewed the 1177 Ivry pact between Trie and Gisors. Louis VII was alive and had made the earlier agreement with Henry. The renewal names Philip and Henry as parties. Gislebert §95 gives the broader negotiations, while Vanderkindere’s note and the critical act fix the June date. |

The exact supplied Gislebert scan was inspected at PDF pages 185–187 (printed pp. 129–131). The relevant Latin and notes were cross-checked against the OCR of the same edition. CARo’s apparatus identifies the original act as lost and its date as transmitted through the chronicle witnesses. The fixture uses the edition’s 28 June date, preserves the distinction between a historical pact and an engine alliance, and makes no territorial inference. [Gislebert §§94–95](https://commissionroyalehistoire.be/pdf/H1GislebertDeMons/gislebertDeMons_slim.pdf#page=185) · [Viard, chapter V and notes 52 and 54](https://fr.wikisource.org/wiki/Les_Grandes_Chroniques_de_France/VI/Philippe_II_Auguste) · [CARo act no. 7](https://caro.huma-num.fr/corpus/France/Philippe_2/7a) · [Roger of Hoveden’s 1177 annal](https://elfinspell.com/Hoveden35.html)

**First-round rules.** The April 14 Julian design leaves all three events inside the first played interval. A completed first round and restored free control are required at the 1 July review boundary. Each notice requires its own historical participants and confirmations. The Saint-Denis rite requires the marriage confirmation and both ceremonial facts. It can render if only the Bapaume celebrations are unconfirmed. The pact requires both kings’ participation, the earlier agreement, renewal and Louis alive on 28 June. Missing facts suppress the affected notice for the first-round observation. The fixture provides no automatic catch-up.

**Replay and September.** The offline checkpoint records each run’s accepted first-round snapshot. An identical repeat after JSON restoration yields no notice. A changed snapshot is refused, and a distinct run has independent delivery keys. This qualifies only the synthetic checkpoint. The pinned September fixture keeps Louis’s 18/19 September date candidates and its 1 October review boundary. It has no dependency on delivery of the spring notices.

**Receiving checks.** All 14 scenarios and 14 restored repeats passed, along with nine changed-snapshot refusals and one independent-run check. Exact forward apply and inverse were checked on a disposable index. The cold-applied render reproduced byte-for-byte. The inverse restored the Alpha 1.6 tree. The 414 native inputs and 40 provider routes remain exact. The live Summer opening, historical actor bindings, dated effects, diplomacy and ownership have no changes in this patch.

```sh
p=reports/dlva-cycle7/campaigns-france-earliest-round-v1
python3 -I -S -B "$p/review.py" --repo . | cmp - "$p/PREVIEW.md"
```

Native blockers remain an admitted April bookmark, qualified global-round and return-of-control evidence, historical participant and occurrence bindings, effective localization, and a save-aware message sink. No runtime action or Forge change is requested.
