# Source36 description corrections, 13 November 2026

Claude, at Ian's direction. Baseline `main` at
`4b5f95f705064a3b85a27a4c1a52e9ce2f2b3b3e`.

Seven `IMPERIAL_CAMPAIGN_*_DESCR` values were rewritten in both
`authoring/current-source36/data/text/campaign_descriptions.txt` and
`.../text/english/campaign_descriptions.txt` with the repository's
`tools/render_campaign_description_bodies.py`, which proves every other byte is
unchanged. The two files remain byte-identical to each other.

| Key | Change |
| --- | --- |
| `FRANCE` | Rebound to the version 3 body from `campaigns/research/1180-playable-descriptions-20261113/v3/`. Source36 had carried an unrecorded variant ("already crowned and exercising royal government"). |
| `MEXICA` | Replaced inherited text about Moctezuma II's Triple Alliance (1502-1520). |
| `TEUTONIC_ORDER` | Replaced inherited text about the Order's founding and Baltic wars; says the Order does not exist in 1180. |
| `MONGOLS` | Replaced generic Mongol Empire statistics with the divided steppe of 1180. |
| `HEJAZ` | Replaced a word-for-word copy of the Cilicia text with the Sharifate of Mecca in 1180. |
| `KYIV` | Replaced text that repeated Novgorod material with the contested Kievan throne in 1180. |
| `CILICIA` | Replaced the inherited "kingdom" text with Ruben III's principality in 1180. |

The six non-France factions are `nonplayable` and `dead_until_resurrected` in
the selected scene, so none of this text is on the 1180 selection screen. The
rewrites keep the slots from showing anachronisms if they are later made
playable. They follow Ian's rulings for the playable set: third person,
British spelling, names 1180, ASCII only.

`BINDINGS.json` holds each body with its sources, the claims they support and
stated uncertainties. Sources were read as search-result excerpts on
13 November 2026; pages were not opened. Treat each text as reviewed against
those excerpts and the reviewer's general knowledge, not as source-certified.

Not verified: compiled `.strings.bin`, in-game display, any native test.
