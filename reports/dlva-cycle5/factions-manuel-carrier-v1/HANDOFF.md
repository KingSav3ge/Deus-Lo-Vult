# Manuel I at Durrës — one-incumbent preview

Cycle 5 evidence-only on Alpha 1.4, `codex/alpha14-source-sync-20261120`, commit `49ab5592fd28680e5391c82275154d2b5c074fe4`, tree `441414e451b66f2dcba57894aff4399f6db7893c`. The source still starts in Summer 1180 at timescale 0.50. April 14, 1180 Julian is the historical design opening. Factions owns these three new review files. Integration owns source admission. [Exact source](https://github.com/KingSav3ge/Deus-Lo-Vult/commit/49ab5592fd28680e5391c82275154d2b5c074fe4)

## Binding and inverse

The sole Byzantine leader is `Adrianos`, age 35, line 1581 and byte 18930 of the selected imperial scene. The locator is `byzantine_empire`, leader, `(2662,951)`, with an exact 131-byte record and Greek Bodyguard. The map's black settlement pixel and east-adjacent RGB `221 70 195` join the pinned LFS raster and region descriptor to `Durres_Province`. Its settlement entry at scene line 832 lies under Byzantine ownership. The `sicily` token in the region descriptor has a different source role. This map location represents the existing scenario placement. Manuel’s historical presence there and native passability were not established.

The preview changes just the name to `Manouil Komnenos` and the age to 61. Both tokens resolve once in their Greek name groups and in the retained English caption reference. Effective caption precedence remains open. The Serbian Adrianos and the 20-year-old Byzantine general Aleksios retain their records on lines 30515 and 1593. The checked starting script contains no direct matching name reference.

The in-memory scene changes from 536,290 bytes / `afd192ccb19fcbd810ff0eaf3513cb812f8f6995b484611030cb7a4406643a22` to 536,298 bytes / `05923d70db2c455d5b973ba5fc5a87b7862d032773112f26aacfaeb6f1287f22`. The postimage equals the older held carrier preview and the inverse restores the full preimage. The position, leader role, bodyguard and remaining scene bytes are preserved. The transform yields bytes only to its in-memory checker. The transfer contains three new review files and no scene, raster or caption payload. The prior standalone AI patch passed the unchanged SHA-256 check.

## Historical role boundary

- **Manuel I** is the senior emperor at the April opening. Born in November 1118, he is 61 then. His death is dated 24 September 1180. [Bibliothèque nationale de France](https://catalogue.bnf.fr/ark:/12148/cb12355806g)
- **Alexios II** is the junior co-emperor and designated successor. The working April age is 10 on the September 1169 convention. The September 1168 alternative makes him 11. Magoulias's printed p. 96 dates the Blachernai oath to 24 March 1171. The subsequent crowning in that passage belongs to Hungarian Alexios, Béla III. Stone places the child's co-coronation in 1171 without establishing its day. The indexed van Dieten article dates transfer of succession rights to 4 March and gives 1168 with 1169 queried. The exact ceremony day remains open. [Choniates, p. 96](https://www.mercaba.es/bizancio/anales_bizantinos_de_coniates.pdf#page=131) · [Note 466](https://www.mercaba.es/bizancio/anales_bizantinos_de_coniates.pdf#page=418) · [Stone](https://www.roman-emperors.sites.luc.edu/alexiicom.htm) · [van Dieten](https://www.biolex.ios-regensburg.de/BioLexViewview.php?ID=430)
- **Maria of Antioch** is the empress consort in April. Her regency follows Manuel's death. The adult protosebastos Alexios is a distinct historical person, and the age-20 game general Aleksios remains an unassigned source actor. [Stone](https://www.roman-emperors.sites.luc.edu/alexiicom.htm) · [van Dieten](https://www.biolex.ios-regensburg.de/BioLexViewview.php?ID=430)

These historical roles add no heir flag, family record, regency field or event. The independent Cycle 4 Campaigns transition and Factions household receipts retain their separate gates. The two scholarly websites above were read via indexed page extracts after direct opens failed.

## Receiving checks

Run from the pinned Alpha 1.4 source root with the hydrated map and the existing authorized retained English names reference. The pinned inputs and postimages are in `PREVIEW.json`.

```sh
p=reports/dlva-cycle5/factions-manuel-carrier-v1
python3 -I -S -B "$p/verify.py" --root . --retained-names EXACT_RETAINED_NAMES --compare "$p/PREVIEW.json" --self-test
```

The checks verify seven Git blobs, the raster LFS object and the retained reference, the scene/descriptor/raster location join, forward and inverse on the exact pinned scene, nine altered-input refusals and five direction or actor-locator refusals. The first draft failed closed when its record span included one extra blank LF. The final checker uses the original 131-byte actor span. The three-file review patch applies and reverses in a disposable receiver. No native launch occurred. Integration can choose whether to admit the carrier later, with exact effective name-provider and fresh actor-display evidence still required for native qualification.
