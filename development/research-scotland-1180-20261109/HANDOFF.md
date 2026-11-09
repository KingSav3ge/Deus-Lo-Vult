# Scotland: summer1180 ruler, ancestry and authority increment

**One faction receives an opening-ruler proposal: William I of Scotland.** His younger brother David is a supporting family-role case, not another faction or king. The increment supplies both parents and all four grandparents for each brother, with eight distinct people, six new identities, two exact reuses and eight deduplicated parentage edges. Fourteen source/access records qualify the claims. All25 offline checks and12 rejection tests pass after an explicit, byte-identical baseline-document freeze. No native character, army, ownership, name, profile or runtime file was changed.

Baseline: [Main4775755c619785198c7e727b5dd943c3b48de4da](https://github.com/KingSav3ge/Deus-Lo-Vult/commit/4775755c619785198c7e727b5dd943c3b48de4da). Connected GitHub verified this head and three exact source blobs. Local Git commands returned permission errors; this packet makes no claim that the local working tree is clean. The current source profile is `profiles/1180-observed`; root `data/` remains the retained legacy provider. This task did not replay the published Pécs repair.

## Proposed people and family

William was king from1165 to1214. The relevant public Oxford extract explicitly names his parents Henry and Ada; it was read directly, while the full article remains inaccessible. David is independently identified as their youngest son and William's brother. These are field-level source-supported research cases, not complete native-character admission. [Royal Family: William I](https://www.royal.uk/william-i-r-1165-1214), [W. W. Scott: public William extract](https://academic.oup.com/oxford-dictionary-of-national-biography/reference/63486/reference-article-abstract/583063978), [Keith Stringer: public David extract](https://academic.oup.com/oxford-dictionary-of-national-biography/reference/63486/reference-article-abstract/579970214).

| Position, shared by both brothers | Research identity | Evidence and limits |
| --- | --- | --- |
| Father | `henry_huntingdon` — Henry of Scotland, earl of Northumberland and Huntingdon | Exact existing identity reused. Explicit parentage in the public Oxford extracts. Not the chronicler Henry of Huntingdon. |
| Mother | `ada_warenne` — Ada de Warenne | Exact existing identity reused; also occurs in the earlier Breton ancestry research. Explicitly named by both extracts. |
| Paternal grandfather | `david_i_scotland` — David I | Henry's father in the edited Melrose text and scholarly biography. |
| Paternal grandmother | `maud_northampton` — Matilda/Maud, countess of Northampton | Henry's mother is explicit in the older DNB biography. Distinct from her daughter Matilda de Senliz and from Henry I's queen Matilda of Scotland. |
| Maternal grandfather | `william_ii_warenne` — William II de Warenne | The edited1139 annal names Ada as Earl William's daughter; the older biography identifies the earl. |
| Maternal grandmother | `isabel_vermandois` — Isabel/Elizabeth of Vermandois | The older DNB biography names her and includes Ada among the couple's children. Exact death chronology is held; no new manuscript verification is claimed. |

The paternal links use [Kate Norgate's Henry biography](https://en.wikisource.org/wiki/Dictionary_of_National_Biography,_1885-1900/Henry_of_Scotland) and [Melrose f.14r](https://melrosechronicle.gla.ac.uk/pages/viewer.html?source=faustina&lang=lat&folio=14r). Maternal links use [William Hunt's Warenne biography](https://en.wikisource.org/wiki/Dictionary_of_National_Biography,_1885-1900/Warenne,_William_de_(d.1138)) and [Melrose f.18r](https://melrosechronicle.gla.ac.uk/pages/viewer.html?source=faustina&lang=lat&folio=18r). These reference entries retain their age and access qualifications. The [British Library catalogue](https://searcharchives.bl.uk/catalog/040-004311698) independently distinguishes Queen Matilda from her daughter; its dates are catalogue metadata, not a newly inspected charter image.

```mermaid
flowchart TD
  DavidI["David I"] --> Henry["Henry of Scotland"]
  Maud["Matilda / Maud of Northampton"] --> Henry
  Warenne["William II de Warenne"] --> Ada["Ada de Warenne"]
  Isabel["Isabel / Elizabeth of Vermandois"] --> Ada
  Henry --> William["William I — king in1180"]
  Ada --> William
  Henry --> David["David — royal brother"]
  Ada --> David
```

`FAMILIES.json` preserves the existing `dlva1180-ruler-family-research/1` keys and types. Cases are `F1180-SCO-SENIOR` and `F1180-SCO-DAVID`. Twelve ancestor positions represent six shared ancestors, not twelve distinct people. Source IDs `SC01`–`SC14` are packet-local and do not replace earlier `E` source IDs. `LIFE-STATUS.json` separates the living brothers from ancestors; person-row vital dates and native ages stay null.

No1180marriage to Ermengarde is created: their marriage belongs to1186. No later legitimate children are backdated, and unresearched earlier children are not declared nonexistent. [Jessica Nelson, publisher's substantive chapter summary](https://www.cambridge.org/core/books/abs/thirteenth-century-england-xvi/daughters-of-william-the-lion-and-queen-ermengarde/319C48EFFBB458F6C6E1A1C7C228C168).

## Authority decisions for the1180 scenario

Keep `DLVA-0022`, native actor `scotland`, and Scotland / Kingdom of Scotland as a distinct polity. The1174settlement imposed Henry II's overlordship, still relevant in1180; its cancellation belongs to1189. This does not establish English direct ownership of every Scottish region. The primary narrative records the1175York submissions. Scholarly analysis also distinguishes the treaty's demands from implementation: not every required English garrison was installed. [Melrose f.22r](https://melrosechronicle.gla.ac.uk/pages/viewer.html?source=faustina&lang=lat&folio=22r), [Dauvit Broun, relevant discussion pp.15–20](https://eprints.gla.ac.uk/3708/1/INDE2Pdauvit.pdf).

The1180annal places William and his brother Earl David together at Haddington. It also distinguishes John's consecration as bishop of St Andrews from possession of that see. A spring attestation supplies no summer army coordinate; a consecration supplies no blanket territorial owner. The printed8June date is retained as an attributed event, with the exact opening day unselected. No blanket excommunication of William is inferred from clerical censures. [Melrose f.23r](https://melrosechronicle.gla.ac.uk/pages/viewer.html?source=faustina&lang=lat&folio=23r).

David's public scholarly biography says he was never formally designated William's successor. Keep him as an important brother and royal associate; do not silently set a native heir flag. The chronicle's title Earl David does not, by itself, prove possession of Huntingdon in1180. [Stringer, relevant public extract](https://academic.oup.com/oxford-dictionary-of-national-biography/reference/63486/reference-article-abstract/579970214).

A dated policy proposal may seek relief from English constraints, preserve useful peace while weak, manage northern challengers and negotiate church appointments. This is an implementation inference, not a national personality trait or validated numeric AI setting. The [PoMS historical introduction](https://paradox.poms.ac.uk/about/introduction.html) gives the wider chronology, including the1179–87northern challenge; it supplies no exact1180army or modern-style territorial polygon.

## Native joins remain explicit holds

The exact source-profile leader is still:

```text
character Amlaib, named character, male, leader, age 35, x 2260, y 1270
```

`NATIVE-JOIN-REVIEW.json` preserves the actual tabbed header. The crosswalk places those coordinates at Lerwick/Shetland. Do not simply rename that placeholder and imply William was there in summer1180. Existing Scottish tokens `Uilliam` and `Dabid` and their localized values were found offline. English display, native age/calendar representation, family serialization and opening placement remain separate joins. The eight current Scottish region owners are not certified by this genealogy; no region or garrison transfer is proposed.

The Oxford William extract contains a1152/1153chronology conflict around Henry's death/investiture; the inconsistent sentence is quarantined. The edited Melrose dynastic text supports1152 for Henry's death. An adjacent Melrose annal misplaces Louis VII's death under1181; it is not used to retime the earlier French research. Exact Isabel death chronology and unavailable source routes remain recorded in `ACCESS-AND-CONFLICTS.json`.

## README drift, original failure and qualification

The first run passed20/21checks and10/10rejection tests. Its failure was genuine: the local profile README changed from9,540bytes to9,888bytes during the work. `VALIDATION-ATTEMPT-1.json` and `SOURCE-RECEIPT-INITIAL.json` preserve that run and input receipt byte-for-byte.

Recovery compared the complete old document against GitHub at4775755. Its SHA-256 is `755716e662d5b1fe0cf6752618b1e0e15351a40bf287bfa2fbf59f34fb877ab1`, exactly the original receipt; Git blob `9886e1c9d30d983a812cdb5ce8ac4f4ca1705237` also matches. The live file contains the complete old prefix plus an Americas optimization section; observed SHA-256 is `a9710ac089e11d2dfcb8cc4b3cf434280cdb365e13300837591736a0ac4fb0b7`. This append changes no Scottish research input. The integrator independently confirmed it was intentional and that native provider data/build plan were unchanged; that confirmation is attributed coordination evidence, not this desk's test of the Americas option or FactionsR2.

The selected README input now points to `baseline-inputs/profile-README-4775755.md` with **the same original bytes and hash**. `DRIFT-REVIEW.json`, `PROFILE-README-DRIFT.diff`, the observed live copy and the pinned GitHub response make this explicit. No changed hash was substituted into the old receipt. The validator rejects both changing that original hash and retargeting another input. Canonical README was not overwritten.

The final run passes **25/25qualification checks and12/12rejection tests**. These include source preservation, remote source-blob joins, schema compatibility, deduplication, parentage cycles/conflicts, future-marriage rejection, life-status guards, unchanged campaign years, native holds and the reviewed snapshot transition. They are offline research/source checks, not proof of historical truth, native genealogy support or game behaviour. Native UI remains unavailable and unrun.

## Integration instructions

1. Inspect `MANIFEST.json` and `READBACK.json`, then compare the selected inputs with the receiving source. The baseline is4775755and a finite readset; no clean-current-working-tree claim is made.
2. Admit the increment as research in a new directory such as `historical-registry/research/scotland-1180-20261109/`. Preserve all older people, cases, sources and held qualifiers. Reuse `henry_huntingdon` and `ada_warenne` exactly. Add six identities, two family-role cases and eight parentage edges; do not count David as another sovereign faction. Against the complete original packet this produces79people/18cases, but does not turn its ten held cases into admitted families.
3. Keep Scotland's registry identity distinct from native slot selection and the English overlordship relationship. Preserve all Wales15/17mixed-authority caveats, canonical years1060/1100/1180,1225/1280/1330,1380/1428/1444, and existing native holds.
4. Native implementation belongs to the coordinator. Resolve the character-name/display, date/age, ancestor display, family adapter and opening-location joins before generating or testing a native character change. Do not reuse offline checks as native-observed evidence.

Reproduce with the exact retained inputs from this task root:

```powershell
& 'C:\Users\ian_c\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -B .\1180-scotland-increment-20261109\build_increment.py
& 'C:\Users\ian_c\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -B .\1180-scotland-increment-20261109\validate_increment.py
```

This increment closes a bounded Scottish ruler/ancestry research gap. It does not finish Scotland's holdings, native family setup, the remaining roster's genealogy or a playable release.
