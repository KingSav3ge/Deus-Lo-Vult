# Response to the 1180 family audit (2 December 2026)

Source: `DLVA_1180_Family_Review_Historical_Audit.md` (findings F01 to F63), sent by Ian. The corrections below are in `build_families.py` (and the regenerated `FAMILIES.json` and `REVIEW.md`). They are staged on the live descr_strat `ee40a5fc` with `apply_royal_families.py --refresh` for the 38 installed historical factions, at project files `royal-families-1180/audit-fixes-20261202/`. The validator reports 0 problems. Nothing is installed yet.

What `--refresh` changes in descr_strat: each faction's `character_record` and `relative` lines are rewritten from the data, and four on-map characters change age and three leave the map (see F44 and F46). No map character is added or moved, and no army is removed. Staged hashes: descr_strat `6ed85124`, descr_names `01e3a42a`, text/names.txt `66c9df29`, text/english/names.txt `958234a3`.

## Changed in the game data

| Finding | Faction | Change |
|---|---|---|
| F32 | Byzantium | Added Agnes-Anna of France (9), married to Alexios II on 2 Mar 1180. |
| F44 | Navarre | Ian chose the later dates: Sancho VII is now 10 (b. c.1170), Fernando 8 (c.1172) and Blanca 6 (c.1174). Sancho VII and Fernando leave the map as children; their map characters become plain generals (Blasco, Domingo) and keep their armies. Navarre now has a single adult, Sancho VI, until Sancho VII comes of age in about 1186. |
| F46 | Bohemia | Ian chose the later date: Ottokar is now 15 (b. c.1165) and leaves the map; his map character becomes the general Berthold. Note: his younger brother Vladislaus Henry is still 20 (b. c.1160), which may conflict with the later date for Ottokar. |
| F43 | HRE | Added Irmgard of Henneberg as Conrad's wife. |
| F22 | Sicily | "Emma" as Tancred's mother is replaced by a labelled placeholder (Gemma); the abbess Emma was his aunt. |
| F35 | Sicily | Added Sibylla of Acerra as Tancred's wife. |
| F36 | Leon | Ferdinand's line now shows Teresa Fernandez de Traba (d. 7 Feb 1180) and their son Fernando (b. 1178). Urraca of Portugal, annulled in 1175, drops out of the tree. |
| F37 | Portugal | Added Sancho's daughter Teresa (b. c.1176), keyed Tareja so she doesn't clash with her aunt. |
| F40 | Wales | Added Emma of Anjou as Dafydd's wife. |
| F25 | Ireland | Tailtiu is replaced as Rory's mother by Caillech De. |
| F26 | Ireland | Cathal is now 29 (b. c.1150/51) and the note names his mother, Derbforgaill. |
| F38 | Denmark | Added Ingeborg (b. c.1175) and Gertrud of Saxony (Knud's wife from 1177). |
| F42 | Bohemia | Added Adleta of Meissen as Ottokar's wife. |
| F31 | Serbia | Miroslav and Stracimir are now 68 and 67, older than Nemanja (66), who was the youngest brother. |
| F17 | Ayyubids | Sitt al-Sham is now Saladin's living sister. Ayyub's wife is a labelled placeholder. |
| F18 | Ayyubids | Added Khutlu-Khayr (alive) as Shahanshah's wife. The note says Taqi al-Din was a half-brother. |
| F19 | Ayyubids | Ayyub is now born c.1100 and Shahanshah c.1120, so the father is no longer about five at his son's birth. |
| F33 | Jerusalem | Added Maria Komnene as Balian's wife. |
| F34 | Antioch | Bohemond's line now shows his living wife Theodora Komnene. The note names Orgueilleuse as the boys' mother. |
| F56 | Papacy | Ubaldo Allucingoli is now 67 instead of 83 (birth in the 1110s favoured). |
| F62 | Flanders | Added Yolande (c.1175) and Henry (c.1176) to Baldwin's children. |
| F39 | Toulouse | Added Beatrice of Beziers as Raymond VI's wife. |
| F29 | Almohads | Zaynab and Sahir are now attested names (Bennison) rather than placeholders; Sahar is renamed Sahir. |
| F20 | Abbasids | Zumurrud is now an-Nasir's mother, with his father al-Mustadi (d. 30 Mar 1180). An-Nasir's consort is a labelled placeholder. |
| F67 | Abbasids | Az-Zahir is now 5. |
| F47 | Vladimir | Sbyslava is now 1. |
| F28 | Vladimir | Olga's death is moved after 1162, labelled as a placeholder. |
| F24 | Cilicia | Stephen's death is corrected to 1162. |
| F21 | Khwarezm | Il-Arslan's wife is identified as the elder Terken Khatun, killed in 1174. |

Note-only corrections (labels, holds and wording in REVIEW.md): F01, F02, F03, F05, F07, F08, F09, F10, F11, F12, F13, F14, F15, F44, F45, F46, F49, F50, F51, F52, F55, F57, F58, F59, F61 and F63. Each game divergence now says "GAME DIVERGENCE" or "GAME DEVICE" in its note.

## Where I disagree or can't follow the audit

- **F01, F02 (Byzantium, France):** I'm keeping the adult heir. The engine destroys a faction when no adult man is left, and Alexios (10) and Philip (14) can't be on the map. Both are now labelled as divergences. One option for Ian: make Philip 16 and put him on the map as heir. That is closer to the historical succession, but it would mean adding a character, which `--refresh` doesn't do.
- **F09, F10, F11 (Geza, Sultan Shah, Mieszko and Odon):** they stay as on-map family members, now labelled. Taking Geza off the map would leave Hungary with one adult. Rivals belong in events or rebel stacks, not in the family tree.
- **F07, F08 (Henry the Lion, Sverre):** not added to the families, because they are enemies of the ruler. They need rebel armies or event work, which is outside this thread.
- **F23, F41, F43 (Beatrice of Rethel, Eudoxia, Gottfried):** the engine allows one wife per father line. A second wife would push the existing children to the wrong mother, so these stay in the notes. Gottfried, an adult son, would also need a new map character.
- **F52 (Sanjar Shah):** not added. He would need an invented mother, which goes against the audit's own point about invented wives.
- **F60 (elapsed years):** the engine's `dead N` is a whole number and must be at least 1. I keep "1180 minus death year" as the convention, so deaths from early 1180 (Teresa of Leon, al-Mustadi) show as 1. The convention is now stated here; the numbers were not changed to completed anniversaries.
- **Deaths the engine requires:** a dead ancestor needs a `dead N` value, even when the death date is unknown. Those numbers are kept, but each such note now says the number is a placeholder (F22, F25, F28, F29).
- **F14 (Brittany):** Constance stays linked as Geoffrey's wife (a year early), now labelled. Without the link she isn't in his family at all.

## Not checked

Everything here is offline. The new wives, the minor husband (Alexios with Anna), and the renamed placeholders have not been seen in game.
