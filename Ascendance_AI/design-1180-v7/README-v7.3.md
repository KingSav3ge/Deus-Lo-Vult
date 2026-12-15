# AI personalities v7.3 (staged 2026-12-04, not installed)

## Problem
The 64 wave-2 realms borrow another faction's AI label, and that label carries the other faction's rivals.
- Kilwa (via Hejaz) and Ife, Benin, Kano and Ghana (via Makuria) were set up to treat Jerusalem or the Ayyubids as rivals.
- Gao (via the Berbers) was set up against the Almohads.
- All the Mixtec, Zapotec and Cholula lords shared Tlaxcala's targets.

## Fix
- **Own designs.** `design-wave2.json` gives each of the 64 realms its own behaviour type, rivals and partners, with a one-line historical reason. Examples: Ancona against Venice and friendly with Byzantium; Kish against Hormuz for the Gulf trade; Hainaut friendly with France; Qara Khitai against Khwarezm.
- **Generic labels.** Each realm's `ai_label` in descr_strat now points at the generic `asc_type_<type>` label. Those labels are already in the installed AI database and carry no borrowed rivals. The script adds each realm's own rivals during play.
- **Two-way relations.** Rivalry and partnership now run both ways. For example, the Cumans now count Chernihiv, Pereyaslavl, Alania, Derbent and Shirvan as rivals, and Khwarezm counts the Ghurids, Qara Khitai, Sultan Shah, Nishapur and the Bavandids.

## Files
- `dlva_ai_reigns.nut` (31bc5eaa) goes to `<game>\script\modules\`.
- `descr_strat.txt` (303a047b) is the live file 2b500d42 with only the 64 `ai_label` lines changed. If descr_strat changes before install, re-run `design-1180-v7/apply_wave2_labels.py` on the live file and rebuild the script.

## Checks
- Every referenced faction exists, and every `asc_type_` label is present in the installed database.
- Simulation with all 156 factions alive: 156 distinct behaviours at once.
- No real compile was possible here; the script code is unchanged from v7.2, only the data differs.
