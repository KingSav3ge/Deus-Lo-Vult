# New donor sources: what the Factions thread can use (12-09, read-only)

Nothing staged. These are recommendations to act on after Ian's 5-turn test.

## BC 3.0 faction introductions (Sources/BCBuff/data/data/text/historic_events.txt (moved 12-09; variant B in BCBuff/data (1)))

- There are 27 introductions, each a `{X_INTRODUCTION_TITLE}` and `{X_INTRODUCTION_BODY}` pair: KWAREZM, BAVANDID, KOJ, BYZANTIUM, MAKURIA, EGYPT, KHITAN, GHURID, GHAZNI, KYPCHAK, KYIV, VLADIMIR, ARMENIA, ZENGID, OMAN, UYUNID, YEMEN, PARAMARA, CHAUHAN, GEORGIA, TURKS, SINDH, FARS, ELDEGUZID, ABBASID, BOLGAR, SELJUK.
- Each one is a first-person, start-of-campaign letter (an Ibadi scholar at Nizwa, a Chauhan general writing to Prithviraj, and so on), about 2-3k characters long. They are not picker descriptions.
- **DLVA has no faction introductions at all.** Live historic_events has only the generic INTRODUCTION key, and campaign_script fires no per-faction intro.
- **Comparison with the picker:** DLVA's picker texts for the five named factions are thin and written in game-system language. For example, the Nabhani description says "The Nabhani label represents a dynastic setting in the campaign". The BC letters are far stronger history and voice.
- **Problems to fix before using them:**
  - They are set in 1174, not 1180. Some details need moving forward six years, such as Saladin's state and Tekish's war with Sultan Shah.
  - The OMAN letter treats Oman as an Imamate. In 1180 the Nabhani maliks ruled, and the Imamate had lapsed.
  - Several letters map onto split DLVA factions. KYPCHAK covers cumans, TURKS is unclear, and SELJUK has to be split between rum and the kerman_seljuks.
  - CHAUHAN has no DLVA picker key, so it needs checking whether the Chauhans are a DLVA faction at all.
- **Proposal:** port the letters that match a DLVA faction as player-only start events. Re-key them to the DLVA faction ids, update them to 1180, and fire them on turn 0 for the player's faction. That touches historic_events and campaign_script, a Mod Features or text handoff. Separately, they can be used to rewrite the thin picker descriptions.

## Tsardoms 3.0.15 portraits (Tsardoms-3.0/data/ui/custom_portraits)

- There are 305 folders, each with portrait_young, portrait_old and portrait_dead TGAs. All are people from 1345-1530, such as Bayezid I, Cosimo Medici and Basarab I.
- None of them is a person alive in 1180. Putting them on 1180 named characters would show a real later person's face under the wrong name.
- **Proposal:** use them only as generic faces, for example for unnamed office holders or a later campaign start. That is the art thread's call, not something to do for 1180.

## Tsardoms rosters (hungary, bosnia, serbia, bulgaria, karaman, venice, genoa, florence, papal_states, bohemia, austria, byzantium)

- These are 1345-1530 rosters with late-medieval units. In 1180, Bulgaria did not exist yet (it re-formed in 1185) and Karaman did not exist.
- **Proposal:** treat them as era-tier references for DLVA's later tech and era unlocks and for later campaign starts, not as 1180 rosters. Any adoption must keep the roster parity rule (equal count and ability), and it belongs with the Builds and Units thread.
