import re, os
from patch_or import patch, LIVE, CULTURES
rows = patch(open(LIVE, 'rb').read().decode('latin-1'))[1]
F = 'factions {9 cultures}'; sh = lambda s: re.sub(r'factions \{[^}]*\}', F, s)
def by(r):
    g = ['faction/culture', 'governor']
    if any('gunpowder' in c for c in r['guard']): g.append('gunpowder discovered')
    g += [c.replace('building_present_min_level ', '') + ' building' for c in r['guard'] if c.startswith('building_present')]
    return ', '.join(g)
o = open('AUDIT.md', 'w', encoding='utf-8')
o.write(f'''# EDB `or` audit, 2026-12-13 (read-only; nothing staged or installed)

**Result.** The live EDB (61b29261) has 34 active lines with an `or`, and all 34 have the fault. Cultures' staged EDBs (c570ea44, d24ef654) fix 14 of them, so **20 remain**. All 34 are building-level `requires` lines. No recruit_pool, bonus or agent line uses `or`.

**The fault.** `A and B and X or Y` has no brackets, so `Y` alone is enough. The checks on the left (A and B) only protect `X`.

**How sure this is.** The text of the lines is certain. How M2EX evaluates them is not confirmed in game. I tested three orders: strict left to right, `and` before `or`, and strict right to left. The fault exists under the first two, which are the plausible ones. To confirm: in a new 1180 game, see whether Barcelona offers the gunsmith.

**"9 cultures"** is the same list on every line: northern_european, middle_eastern, north_african, steppe, african, east_african, eastern_european, greek, southern_european. It leaves out only mesoamerican and nativeindian. None of these lines has a religion check to bypass.

## What it means in play
- **Gunpowder in 1180 (most serious).** The eight cannon lines skip `gunpowder_discovered`. 47 starting cities already meet the gunsmith alternative (a fairground-level market) and its city size, including Constantinople, Barcelona, Antioch and Damascus. The gunsmith recruits bombards.
- **Siege works.** 143 starting cities and Karak have the port that lets the catapult range skip the governor check.
- **American factions.** 4 of them hold 5 start regions where mines open through gold or iron (Iroquoian, Muisca, Sierra Nevada, Sinu). Two can open the smith through iron, and two the mint and jeweller through silver. These buildings are closed to them by the faction list.
- **Governor check.** It only follows the local player's selected settlement; the script sets it to 1 when the player ends the turn. Fixing it therefore tightens the player's building, not the AI's.

## The rewrite
Repeat every left-hand check after each `or`: `A and B and X or Y and A and B`.
- Cannon lines also repeat `event_counter gunpowder_discovered 1`.
- Forging and jeweller also repeat their required buildings.
- **mint_coin** ends in `gold or silver and mines+1`. I read that as "gold or silver, and mines+1", so both metals now need mines+1. This is the one line where I had to interpret the intent.
- Every rewrite was checked against all true/false combinations: correct left to right and with `and` first. Right to left it is never too loose, but lines with three or more alternatives would be too strict.
- The mines lines grow to about 1,400 characters. The longest live line is 1,250; Tsardoms ships active lines of 2,211.

## Remaining 20 lines (fixed by `patch_or.py`)
Line numbers are the live EDB's; they are the same in both Cultures EDBs.

| Line | Building level | Alternatives that bypass | Checks bypassed |
|---|---|---|---|
''')
rest = [r for r in rows if r['level'] not in CULTURES]; cul = [r for r in rows if r['level'] in CULTURES]
assert len(rest) == 20 and len(cul) == 14
alt = lambda r: '; '.join(a.replace('building_present_min_level ', '') for a in r['alts'][1:])
for r in rest: o.write(f"| {r['line']} | {r['chain']} / {r['level']} | {alt(r)} | {by(r)} |\n")
o.write('\n## The 14 lines Cultures already fixed\n| Line | Building level | Alternatives that bypass | Checks bypassed |\n|---|---|---|---|\n')
for r in cul: o.write(f"| {r['line']} | {r['chain']} / {r['level']} | {alt(r)} | {by(r)} |\n")
o.write('\n## Proposed text, remaining 20\n`' + F + '` stands for the full list above; the script writes it out in full.\n')
for r in rest: o.write(f"\n**{r['line']} {r['level']}**\n```\nold: {sh(r['old'])}\nnew: {sh(r['new'])}\n```\n")
o.write('''
## Patch script
- `py -3.13 -B patch_or.py`: report on the live EDB; writes nothing.
- `--src EDB --out NEW`: patch a copy.
- `--apply`: patch the live EDB. Only after Ian has picked a Cultures EDB, it is live, and he has typed approval. It refuses if the 14 Cultures lines are not live or the game is open, and it backs up first. `--rollback` undoes it.

**Tested on copies:** c570ea44 -> ffacc140 and d24ef654 -> d0f6c220, exactly 20 lines changed in each, and a second pass finds nothing. Run on today's live EDB, the script writes Cultures' 14 lines byte for byte. `--apply` and `--rollback` have not been run.

`exposure.py` and `gun_start.py` produced the start-position counts. The files in `test/` are test output, not an install stage.
''')
