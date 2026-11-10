# Summer 1180: Nordic royal families and commanders

Prepared on 10 November 2026. This additive research packet reviews Denmark, Norway and Sweden. It reuses the accepted Scottish William I and David records without creating duplicate people. It contains 18 new research people and 12 parentage edges. None is a native actor or family-tree admission.

The source binding remains Main `7f7dc875c4df86cda4ca98503b1c45b46491d011` through the accepted history contract `855d0bf22301594776e7cc85f8e778347db0b51eb6e1654ef2e6e3183c8a9400`. This packet uses its captured authored source, not a fresh live scan or the installed Broader341 derivative. A later integration must rebase against the actual target and preserve its actors, units, families and settlements. No native files, display names, personalities, installed state or earlier seals were changed.

## Concrete historical corrections

**Denmark:** Valdemar I is the senior king. His son Knud VI had already been crowned junior king in 1170; his sole reign begins in 1182. The younger Valdemar, later Valdemar II, is a child of about 9–10, not the holder of his later duchy or kingship. Sophie is the mother of both sons. Their approximate summer ages are deliberately ranges rather than invented birthdays. Sources: [Valdemar I](https://danmarkshistorien.lex.dk/Valdemar_den_Store,_1131-1182), [Knud VI](https://danmarkshistorien.lex.dk/Knud_6.,_1163-1202), [Valdemar II](https://danmarkshistorien.lex.dk/Valdemar_Sejr,_1170-1241).

**Danish military leadership:** Absalon is an attested military leader, archbishop of Lund and bishop of Roskilde simultaneously in this period. His brother Esbern Snare and his foster relationship with Valdemar must not be converted into royal parentage. Neither church office nor military service establishes an exact summer starting settlement or native governor eligibility. [Absalon](https://lex.dk/Absalon).

**Norway:** Magnus V and Sverre are both living contenders in summer 1180. Sverre's victory at Ilevollene on 27 May does not make him uncontested king or kill Magnus. Erling Skakke died on 19 June 1179 and Kristin Sigurdsdatter died in 1178; both belong in ancestry, not the living commander roster. Magnus derives royal ancestry through Kristin, daughter of Sigurd I and Malmfrid. His father Erling was not a king. Sources: [Magnus V](https://snl.no/Magnus_5._Erlingsson), [Kristin](https://snl.no/Kristin_Sigurdsdatter), [Ilevollene](https://snl.no/slaget_p%C3%A5_Ilevollene), [Erling Skakke](https://snl.no/Erling_Skakke).

**Sverre's family:** Gunnhild is recorded as his mother. The claimed father Sigurd II Munn remains explicitly disputed; it is not an engine-eligible family edge. His approximate birth is unsuitable for an exact native age here. His marriage to Margrete Eriksdatter belongs to 1185, not the opening consort roster. Magnus's proposed spouse is also uncertain and is not admitted. Sources: [Sverre, scholarly biography](https://snl.no/Sverre_-_norsk_konge), [University of Oslo coin collection](https://www.dokpro.uio.no/umk_eng/myntherr/ss.html), [Magnus V](https://snl.no/Magnus_5._Erlingsson).

**Sweden:** Knut Eriksson's kingship is supported for 1167–1196. The museum identifies Erik Knutsson as his son and records Erik's later accession in 1208. That does not establish Erik's opening age, presence or heir eligibility in 1180. This batch leaves Knut's exact age, spouse and mother unfilled rather than reconstructing a speculative family. Sources: [Royal Coin Cabinet, object 100257](https://pengar.ekonomiskamuseet.se/object_details.php?e=no&l=en&object=0AC6FD7F-E39E-4D15-A173-6E2C9A72B9CE), [object 100406](https://pengar.ekonomiskamuseet.se/object_details.php?e=no&l=en&object=3313EB25-CBDB-4E93-B648-9CB47E2ECFE4).

## Command and seat decisions

The exact technical IDs remain `denmark`, `norway` and `sweden`. Existing authored leaders are placeholders; this packet does not assert that Abel or Anund is a historical alias. It does not replace any header or select an engine heir. The Norwegian command needs an explicit campaign abstraction that represents the ongoing civil war. Neither inventing a new playable faction nor silently making Sverre sole king is admitted by these facts.

The captured crosswalk has the following exact candidate joins. Indices are source row identifiers, not certified engine region IDs. Coordinates belong to the authored `USER_CROP_3400x1540_GAME_BOTTOM_LEFT` frame and are not new native observations.

| Region | Settlement | Index | Authored owner | Authored coordinates | Review outcome |
| --- | --- | ---: | --- | --- | --- |
| Sjaelland_Province | Roskilde | 40 | sweden | 2462, 1196 | Church-office evidence; historical geographic join required |
| Lund_Province | Lund | 41 | denmark | 2474, 1194 | Church-office evidence; no royal capital certification |
| Trondelag_Province | Trondheim | 47 | denmark | 2449, 1184 | Contested military-political centre; historical geographic join required |

Roskilde's and Trondheim's labels raise discrepancies worth checking against the actual frozen geometry. A label alone does not establish the footprint, so this packet authorizes no territory transfer. Trondheim/Nidaros was important to the conflict, but this does not establish a single fixed capital for the whole command. Probable Sigtuna mint activity in the 1180s is likewise not evidence of an exact 1180 campaign capital or the king's physical location.

Crosswalk SHA256: `b590805f818a463c73112166c129164c395ea983a11ce225a3a3327fae738d57`. The verifier checks this captured file, the nine other nominated captured source inputs, the three exact faction-block joins and the two reused Scottish record hashes. It never scans the installed game.

## Admission and validation

`NORDIC-REVIEW.json` contains people, dated events, evidence-graded parentage and the Norwegian abstraction hold. `SOURCE-JOINS-AND-SCOTLAND-REUSE.json` provides exact accepted-source pointers and separate site candidates. `SOURCES.json` records 12 consulted sources and access limits. The Swedish National Archives SBL domain was robots-blocked; no inaccessible full text was claimed or retried. The museum sources are independently readable but do not fill all Swedish genealogy gaps. An incidental chronology error in the Kristin article was not imported. These are bounded claim-level reviews, not whole-page accuracy certifications.

There is no official exact opening day yet. June through August is only this packet's age-review window within the accepted summer convention. Exact hosts, native ages, family eligibility, bodyguards, persistence, governor capability and succession behavior remain separate implementation gates. Historical military leadership does not resolve the generic commander persistence problem.

Run with the existing Python 3.12.14 interpreter, without installation:

```powershell
& 'C:\Users\ian_c\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -I -B .\verify_nordic.py
& 'C:\Users\ian_c\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -I -B .\test_nordic.py
```

Validation checks citation presence and read status, deceased ancestors, both Norwegian contenders, disputed paternity, future marriage exclusion, Danish junior kingship, uncertain Swedish child status, exact source joins and preservation of all prior packet seals. Negative regressions reject attempts to promote those holds into assignments. See `VALIDATION.json` for the completed commands, output and fresh archive replay. This is offline source validation only.

Integration is additive research review: collect this entire directory and verify its delivery manifest. Do not run `build_packet.py` over existing outputs; it intentionally refuses overwrite. Do not apply these records as a native family tree. Rebase any subsequent implementation against the current private derivative, explicitly choose the Norwegian abstraction, verify geography before any ownership changes and qualify native family/succession behavior separately.

With Scotland counted only once, 19 of the 65 playable commands now have partial coverage in these batches; 46 remain outside this coverage. No complete family is certified. The next bounded priority is Hungary, Poland, Bohemia and Novgorod, especially rulers, living heirs and opening-phase contradictions.
