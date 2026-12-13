from pathlib import Path
import hashlib,json,csv,zipfile
W=Path(__file__).parent
c=json.loads((W/'COUNTS-AND-SOURCE-SHA256.json').read_text())
notes="""# DLVA roster asymmetry: 156-faction priority pass

**Design decision:** Share the civic floor, not the combat roster. Give a faction a recognisable way to win and at least one materially different army build to work toward. It does not need a same-cost answer to every playstyle; some fights should demand terrain, timing, hiring, allies, a costly specialist, or retreat. Design observations below are candidates, not historical unit grants or claims of successful runtime.

## What the opening source shows

- All **156** factions listed playable in the live Imperial campaign are in the ledger; 31 nonplayable faction sections are outside the playable scope. EDB and EDU are read from the currently installed MSI files; exact SHA-256 values are attached.
- **44** need opening access verification, **39** have only one supported non-peasant opening pattern in the building join, **29** have a high-overlap peer and deserve identity review, and **44** can move to ordinary differentiation playtests. These are audit dispositions, not a defect count.
- **166** pairs share an equal mechanical opening kit signature when both have at least three supported kits. The signature is stricter than a role label: battle model, mount, primary/secondary weapon values, armour, formation, and broad class. It intentionally ignores names, faction colors, scale and pool rates. Equal fingerprints are a review trigger; they don't establish that entire faction rosters are identical.
- We joined **279** existing-unit recruitment rows to building levels seen in starting settlements. Those are availability ceilings: event, religion, resources and hidden gates have not been evaluated in the engine. No starting match can mean the unit is granted, hired, or only becomes available after construction. A zero is a prompt to check, not permission to grant replacements.
- First review the verified starters and separate settlement garrisons from field armies in battle/playtest. The roster audit's preplaced-army column combines them, whereas the building join is a separate source.

## Focused design tests

| Faction | Test identity and weakness | Alternate army path to verify without blanket grants |
|---|---|---|
| England | Foot bow support with spear screen. Make it pay when forced to move off strong firing ground or attacked on unprotected approaches. | Compare offensive levy/spear column vs bow-heavy defense. Use the already-owned shire and levy tracks when actually recruitable; don't import French crossbows. |
| France | Existing crossbow town roster and separate Sergeant Spearmen recruitment. Test slower crossbow screen alongside a more manoeuvrable field build; don't add English longbows for parity. | Existing crossbow/spear holding force vs later specialist-assisted force. Verify the respective mounted pool and effective timing in-game rather than promising an exact unit. |
| Aragon / Navarre | The source shows three identical opening battle kits. Aragon's existing signature crossbow does not by itself separate the opening combat patterns. | Run both through identical eastern and rough-terrain scenarios. Before changing units, test a deliberate difference in availability, reinforcement tempo, or deployment mix, preserving signatures and ownership. |
| Castile / León | Both already have access to León's militia signature in source. Protect that inherited link until its intent is known; don't grant it further. Opening availability diverges because exact settlement buildings differ. | Test driven town infantry vs later mounted use only where the existing recruit chain supports it. Prefer varied composition and incentives to a second generic militia row. |
| Portugal | Existing signature crossbows are in the City Watch path, not proven immediately available. Spear and town defense already cover the body. | Compare a cheap early hold to a later crossbow-centered defense. Keep early cap low enough that scarce ranged troops remain a meaningful purchase, without disabling the path. |
| Cumans | Preplaced forces skew strongly mounted missile with a foot spear component, but the opening recruitment join is empty. Don't replace a movement-led start with universal civic tools. | Test mobility to win on open ground and a modest existing support/mercenary path to hold ground. Check actual reinforcement access before any pool changes. |
| Makuria | New Makuria-only Town Watch recruit preserves the modest spear floor; preplaced bow+spear field pattern is already distinct from western crossbow starts. | Validate spear-only town reinforcement versus later Nubian missile and spear specialists; protect the later castle and archery gates. |
| Mesoamerican factions | Similar spear and atlatl donor models are a warning, not a direction to make all neighbors use one roster. | Compare sprint/ambush, missile pressure, trap, and shield/line roles where ownership and models already support them. Difference must be visible in play, not only a string or palette. |

These are design hypotheses, not assertions about 1180 historical equipment. Use intended historical sources and review when proposing new art or material changes.

## Acceptance checks before a roster change

1. **Reach the role via the engine:** Start the exact faction. Verify recruiter, building, faith/event/era gates, population, upkeep and replenish timer. Compare the protected civic guard separately from a named commander's field stack.
2. **Two genuinely different builds:** Construct two legal forces under equal upkeep, first using the same map/opposition, then a terrain and objective swap. An alternate can be later, regional, or hire-dependent, but must differ in at least two of the following: primary damage source, mobility profile, frontline composition, formation/terrain dependence, reinforcement timing. A swapped label, kit-identical signature, or raw strength increase does not count.
3. **An exploitable weakness without a hard lock:** Include one enemy style that the primary build struggles against. Check at least one non-mirror answer such as refusing terrain, stronger positioning, ally/mercenary access, trade-up, or delaying for an existing unlock. If the faction trivially counters all matchups at the same tier, cut flexibility before buffing rivals.
4. **Repeat across neighboring factions:** Hold budget, terrain, operational goal and enemy constant. A same-kit opening pair is acceptable if field composition, role availability or unlock timing makes the decisions dissimilar. Only adjust existing exact owned paths, or open a separate asset/roster design task; never spread a protected signature just to solve a mirror.
5. **Battle plus persistence:** Verify card/info, first-tier mesh and texture, appropriate formation, near/distant rendering, one loss/replenishment cycle, at least one end turn, save/reload, and unchanged behavior for one neighboring control faction. Keep an explicit record of intentional gaps.

**Practical first batch:** prove live opening and first recruitment in Cumans, Makuria, England, and an Aragon/Navarre comparison. Then work the P0 access list before adding any unit. Use the P2 overlap list to pick comparisons after access reads clean. This ledger is read-only, changes no campaign or roster files, and is not a version bump.
"""
(W/'FACTION-ASYMMETRY-DESIGN.md').write_text(notes,encoding='utf-8')
files=['FACTION-ASYMMETRY-DESIGN.md','ACTIVE-FACTION-ASYMMETRY-LEDGER.csv','OPENING-ROLE-SOURCE-JOINS.csv','HIGH-OVERLAP-PAIRS.csv','COUNTS-AND-SOURCE-SHA256.json']
zip_path=W/'DLVA-FACTION-ASYMMETRY.zip'
with zipfile.ZipFile(zip_path,'w',compression=zipfile.ZIP_DEFLATED) as z:
 for f in files:z.write(W/f,f)
with zipfile.ZipFile(zip_path) as z:assert len(z.namelist())==5 and z.testzip() is None
print(zip_path,zip_path.stat().st_size,hashlib.sha256(zip_path.read_bytes()).hexdigest())

