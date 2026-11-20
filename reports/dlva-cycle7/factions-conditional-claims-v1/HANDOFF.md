# Isabelle of Hainaut and Gisors — conditional claims

Cycle 7 evidence against Alpha 1.6 `de45ca94d7b2b15ad77f666c119bdca0afd01485`, tree `04100170c940475b0d85a3493ee30259d67ccbca`, private ref `codex/alpha16-source-sync-20261120`. Factions owns these three review files. Campaigns retains chronology and Integration retains any later source admission. This review uses the existing April design opening and exact Summer 1180 scene. [Exact source](https://github.com/KingSav3ge/Deus-Lo-Vult/commit/de45ca94d7b2b15ad77f666c119bdca0afd01485)

## Artois

Gislebert §94 describes a share of the count’s possessions tied to Isabelle’s marriage and due only **after Philippe of Alsace’s death**. The core examples in this passage are Arras, Saint-Omer, Aire and Hesdin. The account describes reversion to the count of Hainaut and his heirs if Isabelle died without an heir of her body, or if such an heir later died without an heir of their own body. Neither marriage nor a future death observation supplies a title holder for a gameplay region. [Gislebert, §94, pp. 129–130](https://commissionroyalehistoire.be/pdf/H1GislebertDeMons/gislebertDeMons_slim.pdf#page=186)

The chronicle uses *extra Fossatum*. Vanderkindere’s note identifies the Neuf-Fossé, with a reported extent from La Bassée toward Arques. A broad Lys description gives geographic context only. It cannot replace that wording, include everything south of the river or support a complete legal perimeter. The printed note also rejects the Hildesheim *carta de matrimonio* published by Arndt as a formulary exercise. An authenticated 1180 marriage instrument establishing the full grant, precise Lys limit and reversion wording was not verified. The fixture attributes those conditions to the chronicle, holds the boundary, and refuses promotion of the formulary. [Gislebert, p. 130, notes 2–3](https://commissionroyalehistoire.be/pdf/H1GislebertDeMons/gislebertDeMons_slim.pdf#page=186)

The 1181 Arras hospital charter still has Philippe of Alsace and **Élisabeth of Vermandois**, his wife, allocating revenue from Arras and Bapaume. The original 1192 Bapaume diploma has Philippe II confirming a specific earlier grant from the deceased count. The charters corroborate the difference between a deferred claim and later royal action. They do not attest the whole marriage instrument or a mapped date of possession. [Arras, DiBe 8260](https://www.diplomata-belgica.be/charter_details_en.php?dibe_id=8260) · [Bapaume, DiBe 6263](https://www.diplomata-belgica.be/charter_details_en.php?dibe_id=6263)

Péronne is a separate 1200 peace between Philippe II and Count Baldwin. It names particular concessions, including Saint-Omer and Aire, and addresses return if **Prince Louis** dies without bodily heirs while excluding land held of Vermandois from that reversion clause. Those terms are excluded as evidence for the 1180 marriage agreement. [Péronne, CARo no. 621](https://caro.huma-num.fr/corpus/France/Philippe_2/621a)

## Gisors

The June 1180 instrument renews the sworn Ivry agreement and sets a reciprocal standstill for claims to existing possessions with three exceptions. They are the disputed **Auvergne right**, the **Château-Raoul fief**, and **small, divided fiefs in Berry** where the kings’ men encroached. The exception provides no general award in Auvergne or Berry. If the kings cannot agree, designated bishops and barons from each side inquire into the rights, including testimony under oath, and the kings agree to abide by what they determine. The charter records that procedure and no resulting award. Gislebert §95 narrates an Auvergne claim and repeated negotiations. The exact exceptions and arbitration rules come from the charter, whose original is lost and whose critical text uses copies B, C and D. [Gisors, CARo no. 7](https://caro.huma-num.fr/corpus/France/Philippe_2/7a) · [Gislebert, §95, p. 131](https://commissionroyalehistoire.be/pdf/H1GislebertDeMons/gislebertDeMons_slim.pdf#page=187)

The parties’ historical language about homage and mutual aid stays with the evidence. The fixture supplies no generic English faction vassalage, alliance mutation, region boundary, faction binding or ownership change. It requires an independently reviewed source for any eventual award and a separate exact authoring contract for any representation. It contains no timer or scheduled effect.

## Receiving

Three additions under `reports/dlva-cycle7/factions-conditional-claims-v1/` provide the fixture, checker and this handoff. The checker binds the frozen scene, selected-source tables, and the exact Cycle 6 Factions and Campaigns France receipts. Run this from the exact Alpha 1.6 source root.

```sh
p=reports/dlva-cycle7/factions-conditional-claims-v1
python3 -I -S -B "$p/verify.py" --root .
```

For documentary custody, pass `--references EXACT_CAPTURE_DIRECTORY` with the five pinned local captures described in `FIXTURE.json`. The documentary bytes are not part of the patch. The original Commission PDF was read on its three relevant rendered pages with OCR cross-checked against the published edition’s transcript. The 23 synthetic cases, 14 adverse controls, five Git inputs and five documentary pins were checked. The add-only patch reversed cleanly in a disposable receiver. No active files changed and no native tests ran.
