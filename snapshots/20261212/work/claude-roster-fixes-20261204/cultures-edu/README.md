# EDU companion for the cultures stage (2026-12-04, NOT installed)
Live EDU 88ebfdea -> staged **81b858af**; only ownership lines change.
Problem: 17 units are owned through the culture token `middle_eastern` (16 mercenary types such as Turkomans Mercs, Ghazis,
Armenian Cavalry, Cuman Horse Archers, and the dhow). The stage's EDB already adds african/steppe beside middle_eastern on recruit lines,
but without EDU ownership the 15 african and 5 steppe factions would lose all 17 (recruit lines that the EDU doesn't back).
Fix: tools edu_culture_fix.py adds `african, steppe` to every ownership line that has `middle_eastern` (17 lines). Idempotent; rerun on live EDU at install.
Other moves checked (cult_check.py / cult_check.json, staged EDB 98438914 vs live EDB): no units lost except intended culture-ship swaps.
- aragon, toulouse -> southern_european: lose carrack and gun holk (late northern ships), gain war galley.
- bohemia -> eastern_european: loses gun holk, gains EE siege engines.
- georgia, alania -> greek: gain dromon, fire ship, lanternas and GR siege engines.
- nativeindian (18): no culture-gated units before or after (all lines name the factions), so nothing changes.
