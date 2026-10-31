**Morning readiness addendum — Steam loose BASE files are not a clean control.**

This appends new verified read-only Windows evidence relayed by Benni. The coordinator has not inspected Windows or rerun those static checks. No exact observation time was supplied for this new evidence. The scope is `C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\data`, separate from `mods\dlv_ascendance` Source Edition2026.10.30.3 and the qualified source candidate2026.10.31.2.

| Loose base artifact | Reported identity |
| --- | --- |
| `map_regions.tga` | **295 ×189**, SHA-256 `16CCD0333348E8023FE2D17AB5920A239FC0CD0CDDB27A6CA8274DABACD1581A` |
| `descr_regions.txt` | SHA-256 `BABFF1C64A90C7665D6858725A7FB9EBCBEA64D6AC15368A5E8FAC57F6882979` |
| Imperial campaign `descr_strat.txt` | SHA-256 `D61F16A31AAC2F3544BAFFAFA61103E905E8BE700D7810856058D8C9DFD95257` |

Reported static checks reproduce:

- Undefined RGB **(127,87,67)** at **top-origin image(69,76)**.
- A settlement marker at **bottom-origin game(82,105)** surrounded on **all eight sides** by undefined RGB **(224,144,104)**. The coordinate origins are distinct; no conversion or engine-ID inference is added here.
- **112 region definitions and111 scenario ownership assignments**. `Durazzo_Province` has map pixels but no scenario assignment.
- Old engine region **ID65 is not established by definition order alone**. These facts do not assign that engine ID to a province or establish crash causality.

The existing **October27 log** contains related errors but predates Source Edition`.3`. It does not reliably identify the selected human faction or prove a terminal crash. **Do not attribute these base-file findings or that log to the`.3` mod or the latest Castile failure.** The earlier surviving-installation locator was presence/identity evidence, not clean-control qualification.

**Do not propose an unchanged-control launch until a clean-baseline/restoration plan has been reviewed.** Such a plan remains unresolved. This addendum proposes no repair, pack unpacking, cache deletion, launch or runtime change. The physical-Escape pause remains respected; no native activation, main merge or automatic PR approval is authorized.

The qualified`.2` package and original morning archive stay byte-identical, retaining their original hashes and receipts. This is an appended readiness correction, not a replacement source edition. J04 remains **OPTIONAL REVIEW**, `promotable=false`, exact6142260baseline only/once, never applied to`.2` or stacked. Existing guard/native/metadata/Library holds remain.

Machine-readable facts are in `READINESS-ADDENDUM.json`. The small portable addendum archive adds only new readiness documents alongside the original47-file handoff; it does not replace or extract any game/source files. The current addendum takes precedence over any earlier suggestion that an unchanged loose-base control could be attempted.
