# Inland Eregli, Black Sea Eregli and Bolu: identity annex

Source: Main **`cd25dcbf4a99e652f0adf759a3afed986041047a`**. Research only;
the accepted Burgundy receipt correction is preserved. This resolves the place
names needed for the existing map review, without changing an active binding.

| Distinct research place | Representative longitude, latitude | Supported identity |
| --- | --- | --- |
| Pleiades 648614 | 34.1527925, 37.589731 | Cybistra / Kybistra and the inland Konya Eregli area; exact ancient-site continuity remains uncertain |
| Pleiades 844944 | 31.4174136667, 41.2832553333 | Heraclea Pontica, modern Karadeniz Eregli on the Black Sea |
| Pleiades 844879 | 31.5858565, 40.7561925 | Bithynion / Bithynium–Claudiopolis–Bolu |

These are representative gazetteer points, not surveyed medieval sites or
territories. The captured Cybistra and Bolu records have multiple locations.
Oxford RPC gives Bolu's other recorded point at 31.630039 E, 40.753484 N; its link
to Pleiades makes this correlated spatial evidence, not a separate positional test.

## Historical names and dates

[TDV Eregli](https://islamansiklopedisi.org.tr/eregli) (Metin Tuncel, 1995,
sections 1–2) expressly distinguishes coastal Karadeniz from inland Konya Eregli.
It associates the latter with Heracleia Kybistra and retains naming-origin
uncertainty. Its medieval Arabic forms are attributed reports. It reports
Clavijo's coastal **Pontoratoya** on 24 March 1404 and Bender Eregli/Bendereğli
in fifteenth/sixteenth-century sources. Those are attestation contexts, not
first/last usage dates; no continuous alias ranges or calendar conversions result.

[Strabo 12.2.7](https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Strabo/12B%2A.html)
places Cybistra near Tyana and the mountains.
[Strabo 12.3.6](https://beta.perseus.tufts.edu/urn:cts:greekLit:tlg0099.tlg001.perseus-eng4:12.3/)
describes coastal Heracleia's harbour. These are ancient geographic contexts,
without medieval frontier, ruler or ownership assertions.

[Oxford RPC city 332](https://rpc.ashmus.ox.ac.uk/city/332) groups
Bithynium/Bithynion/Claudiopolis; [TDV Bolu](https://islamansiklopedisi.org.tr/bolu)
(Cengiz Orhonlu, 1992) connects the ancient and later names.
[Strabo 12.4.7](https://beta.perseus.tufts.edu/urn:cts:greekLit:tlg0099.tlg001.perseus-eng4:12.4/)
names inland Bithynium; **Boli** occurs in the translation's nineteenth-century
note 19, not Strabo's text. No exact Claudiopolis renaming year is adopted.

**Negative control:** [Tabula Peutingeriana record 1414](https://www1.ku.de/ggf/ag/tabula_peutingeriana/trefferanzeige_en.php?id=1414)
is Cibistra/Kyzistra near Yesilhisar/Kayseri, Pleiades 619195. Its explicit
distinction from Kybistra/Herakleia is not positive corroboration of Konya Eregli.
Unqualified Eregli/Ereğli must remain ambiguous; this annex is not an exhaustive
catalogue of all namesakes or a production alias resolver.

## Coordinate proposals and the map writer's decision

| Preserved reference and game coordinate | Model longitude, latitude | Research proposal and limit |
| --- | --- | --- |
| Eregli347 town [3487,1168] | 34.0482710, 37.5131754 | Inland Eregli/Cybistra area; 12.5 km from its representative point, not an exact site match |
| Eregli347 port [3417,1249] | 31.7208665, 41.4375278 | Coastal Heraclea association remains a proposal; 30.6 km offset does not uniquely identify the ancient harbour |
| Bithynium756 town [3429,1235] | 32.1014745, 40.7574519 | Existing marker remains 43.4 km / 8.67 image tiles east of the Bolu representative core |

**The identity link supports attributing the Bolu locality core to Bithynium /
Claudiopolis. It does not establish the specific outline of 64 cells, a medieval
frontier, a corridor-shaped region or correctness of the distant unchanged
marker.** Eregli's inherited two-place town/port association remains an active
binding decision for the map/location owners. No ID split, reassignment or move
is implemented. Existing region names, indices 347/756, keys, markers and fixture
owner fields are preserved; fixture ownership is not a historical claim.

The Windows reviewer reports that hydrated cd25 image cell **[3420,804]**, game
**[3420,1235]**, is RGB **[89,189,101]**, uniquely Eregli_Province/index 347.
The reported TGA is 24,969,644 bytes, SHA-256
`ec1166297a0bfce02a06cc3ee2e87040a3c9e6274e8d7a2685f025664d23ec9c`,
with the three bytes read at offset 15126678. This is an attributed single-cell
native fact, not a local payload read or evidence of a historical boundary.

Technical coordinates use the pinned Robinson projection and tile centres,
game_y=2039−image_y. A read-only calculation with existing system libproj agrees
with the separately relayed Windows subset. Neither environment's calculation
is a survey. Spherical distances are approximate. The local raster is a Git LFS
pointer: no image sampling, conversion, hydration or native-payload verification
is claimed. The current map writer is rebuilding its own current-baseline
candidate; the old 430d packet is neither applied nor endorsed here.

## Evidence, validation and routing

`sources.json` retains eight scoped sources and access limits. Fresh Pleiades
pages returned an Anubis challenge, so the already-published Main capture is
used with its contributor attribution/license. Strabo 12.2 web text was read;
direct HTTPS 503 is recorded separately. Other failed opens remain access
failures, not consulted primary instruments. Full fetched texts stay in scratch.
`places.json` separates dated context from unknown alias-validity bounds;
`mapping-proposals.json` separates researched candidates from active bindings.

Run `python -B verify.py` and
`python -B -m unittest discover -s . -p test_annex.py -v` from this directory.
Checks cover distinct IDs, aliases/source layers, eight fixed protected inputs,
unchanged crosswalks/positions and proposals that cannot certify a frontier.
No native/gameplay qualification or new personality values are supplied.
Executed: **15/15 checks and 11/11 regression tests pass**.

For relay to sole map writer **01a18ee9-1470-77e6-b8de-0b3663bd00dd** and
integration owner **01a18d26-cb17-740a-b727-20d89fc130fb**. This file does not
dispatch a live chat message. Geography → locations → factions remains the order.
No Main/native/overlay/source-library write, ZIP, installation or PR approval.
