# Iberian opening authority and frontier review

Alpha 1.13 `bc7246a7723b2ba4f66bd900deb4b0bc23b948e9`, tree
`1d3cecc8bd3db01c509c3350668ded3a43140925`. This batch covers twelve
active peninsula seats, disjoint from the previous 61 IDs. The review
queue now contains 73 distinct IDs out of 1,618, including held cases.
The next 1,545 remain outside these four batches. This scope excludes
the Maghreb and does not reopen Tournai.

April 14, 1180 Julian is the design preview used for comparison. June 14
remains the separate historical reference and the native scene remains
Summer 1180. Each judgment is about the named seat. Local custody,
civic and ecclesiastical rights, fiscal obligation, and a claim to a
future conquest receive separate treatment. No modern or medieval
frontier line is inferred for an entire game region.

| Stable ID and seat | Imperial / Editing owner | Dated finding and disposition |
| --- | --- | --- |
| 87 · León | León / León | **Retain at the seat.** Fernando II's patronage of San Isidoro sits alongside papal exemption of the abbey from episcopal jurisdiction. The institutional catalogue supports the royal context, with local rights distinct. [Spanish archives institutional record](https://pares.cultura.gob.es/ParesBusquedas20/catalogo/autoridad/19511) |
| 91 · Pamplona | Navarre / Navarre | **Retain.** Sancho VI's 1161 confirmation supports the opening carrier. The August 1180 clarification shows bishop, king and burgesses acting in distinct roles at San Cernin. Its later date and borough scope remain explicit. [Municipal documents nos. 6–7](https://www.academia.edu/111912092/Documentaci%C3%B3n_medieval_del_Archivo_Municipal_de_Pamplona_1129_1356_) |
| 98 · Tortosa | Aragon / Aragon | **Retain.** The 1149 charter by Ramon Berenguer IV supplies a local foundation for continuity in the Barcelona–Aragon sphere. It reserves or grants particular rights and supplies no blanket lordship for the game region. [Charter edition and city study](https://www.enciclopedia.cat/catalunya-romanica/ciutat-de-tortosa) |
| 99 · Valencia | Almohads / Almohads | **Retain.** Local submission and the 1172 transition support the Almohad carrier alongside continued local governorship. Payments to Catalan-Aragonese powers and the 1179 Cazola division of future conquest rights are distinct from possession. [Valencia political history](https://www.enciclopedia.cat/gran-enciclopedia-catalana/valencia-1) · [Cazola study and charter citation](https://www.academia.edu/40194871/Requena_y_el_proceso_de_formaci%C3%B3n_de_la_frontera_entre_los_reinos_de_Valencia_y_Castilla) |
| 100 · Teruel | Aragon / Aragon | **Retain.** Alfonso II's 1177 settlement grant supports a royal frontier settlement. It defines neither the complete neighboring frontier nor the later enlarged fuero. [DARA, Concejo de Teruel](https://dara.aragon.es/opac/doma/instLoc-Teruel.jsp) |
| 102 · Toledo | Castile / Castile | **Retain.** Alfonso VIII's 1174 confirmation supports the Castilian carrier and separate foral rights. The earlier legal compilation has disputed dating. [Mellado Rodríguez, pp. 13–14](https://www.academia.edu/124059448/Bolet%C3%ADn_de_la_Real_Academia_de_C%C3%B3rdoba_de_Ciencias_Bellas_Letras_y_Nobles_Artes_n_118_1990_) |
| 105 · Badajoz | León / León | **Hold for priority review.** The 1169 episode restored Almohad custody. Leonese intervention against the Portuguese attack does not demonstrate subsequent Leonese possession. Review the existing Almohad faction as the historical seat carrier. Exact continuity, any fiscal terms and the game footprint remain separate questions. [Chronicle discussion](https://www.academia.edu/171054463/Reconquistas_La_recuperaci%C3%B3n_del_territorio_perdido_y_sus_proyecciones_historiogr%C3%A1ficas) · [Comparative study](https://dialnet.unirioja.es/servlet/articulo?codigo=7578834) |
| 108 · Lisbon | Portugal / Portugal | **Retain.** Afonso Henriques's 1170 charter names Lisbon and accords rights to its free Muslims. This is evidence of royal authority and protected community rights in parallel. [BITAGAP, charter transmission](https://philobiblon.upf.edu/xtf/servlet/org.cdlib.xtf.dynaXML.DynaXML?gobk=&source=/unified/Display/14582BITAGAP.AnalyticCopy.xml&style=AnalyticCopy.xsl) |
| 109 · Évora | Portugal / Portugal | **Retain.** The 1166 foral gives a dated royal settlement authority at the named seat. The surrounding Alentejo military frontier remains unverified. [BITAGAP, Évora foral](https://philobiblon.upf.edu/xtf/servlet/org.cdlib.xtf.dynaXML.DynaXML?gobk=&source=/unified/Display/6046BITAGAP.Work.xml&style=Work.xsl) |
| 111 · Mérida | Almohads / Almohads | **Retain at the stronghold.** Ibn ʿIdhārī's reported detention episode brackets the opening between 573 AH and the 1184 remission. The Gregorian date in accessible OCR is unreliable. The evidence supports citadel custody, with city-wide tenure and the Guadiana frontier open. [Franco Moreno, p. 627](https://www.academia.edu/38826687/Marida_y_al_Andalus_de_la_proclamaci%C3%B3n_del_califato_al_ocaso_almohade_siglos_X_XIII_) |
| 118 · Almería | Independents (`slave`) / unregistered | **Hold for priority review.** The 1157 recovery supplies an Almohad seat candidate by continuity. The Imperial source uses the reserved container, while the Editing source has no settlement block. Preserve both inputs during review. [Study of the cited chronicles, p. 160](https://www.academia.edu/172301779/La_reacci%C3%B3n_andalus%C3%AD_frente_a_la_conquista_cristiana_El_ideal_de_recuperaci%C3%B3n_del_territorio_siglos_XI_al_XII) |
| 119 · Seville | Almohads / Almohads | **Retain.** The 1172 caliphal mosque commission supports the current seat representation. The later minaret phase is distinct. [Cathedral timeline](https://www.catedraldesevilla.es/timeline_slider_post/xii/) |

Both-scene block pins, source faction availability, current owners and
creators, and per-row evidence confidence are in `REVIEW.json`. The
eleven Editing blocks agree with their Imperial counterparts on owner.
Almería's absent Editing registration is recorded as null and its
crosswalk owner field is an empty string. The consistent reserved
container in the Imperial scene establishes the source state.
Technical base creators can differ from scene owners. Neither a
creator nor a dated historical recommendation authorizes a transfer.

## Replay and inverse

```bash
scope=reports/dlva-cycle14/factions-iberian-frontiers-v1
python3 -I -B "$scope/verify.py" --root .
```

The verifier reads ten exact input pins and reconstructs the joins.
Primary editions, historical studies, archival catalogues, and
access gaps are identified separately in the machine record. The
three-file patch was cold-tested with `git apply --check` then
`git apply`. Use `git apply --reverse --check` followed by
`git apply --reverse` for the exact inverse. Both native owner
recommendations and edits remain null. Stuttgart height remains
first, followed by separate region-work approval. No gameplay
or native behavior was tested.
