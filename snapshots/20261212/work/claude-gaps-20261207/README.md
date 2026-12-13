# Codex feature gaps, 2026-12-07 (Mod Features thread)

Source: work/codex-validation-20261207/FEATURE-GAPS.md, rows 16, 26, 27, 29, 32.

Build: `py -3.13 tools/build_gaps.py` (reads live, writes stage/ + BASE.json).
Install, game closed and with Ian's typed approval: `py -3.13 tools/install_gaps.py [--dry]`. Rollback: `--rollback backup-gaps-*`.

| Row | Finding | Result |
|---|---|---|
| 26 gunpowder | Codex's text scan saw `gunpowder_discovered` never set | **Not a gap.** dlva_tech.nut sets it when the first faction learns early gunpowder (1245+ Islamic/steppe) or European bombards (1310+). Units stay per-faction by unit ownership. Staged hardening: the documented `::game.setEventCounter` is tried first; the counter is re-asserted on load and every player round; Calivermen, Mounted Calivermen and Reiters now wait for Matchlock/Pike-and-Shot (1475); Lithuanian Gunmans wait for European bombards. Before this, those four became recruitable by their owners the moment anyone learned powder. |
| 29 DLVA counters | 7 counters not set by any text script | **All OK.** americas_contact: dlva_tech. defense_3/4/5: dlva_realm (player only). teutonic_founded, nizari_end: dlva_orders. landmark_never: intentionally never set (locks landmark levels that exist only from the start). |
| 16 campaign_db | 8 "tag not found" warnings | 6 identified from the M2EX docstrings (co.txt): characters/max_number_of_ancillaries, crusades/merchant_min_survival_acquire, misc/enable_banana_republic_cheat, revolt/shadow_authority_modifier(_sett), settlement/destroy_empty_forts_turns; plus alt_sett_order_colours (section unsure). Staged the 3 with known values (20, 75, false). The rest keep engine defaults: no documented default to copy. |
| 32 royal yes/no events | "no events installed" | **Already installed** 12-04 (campaign_script COURT-EVENTS block: hunt, tournament, fair, banquet, justice, council, gambler, dungeon, money lender, mercenary trader; trait rewards in EDCT). Codex's scan only looked at descr_events. |
| 27 Tokus | 15 counters never set | Staged. Random economy (agriculture, market, harbour, mines, roads) as a campaign_script TOKUS-ECONOMY block: player-turn draws as in DLV, halved chances for 4 turns a year, outcomes last 6 turns then a 4-turn rest, bad outcomes cost 500. DLV's economy/unit-limit points are not carried (DLVA cut that system). 87 dated DLV historic events in descr_events.txt (Magna Carta 1215, friars 1217/1223, Divine Comedy 1294, Decameron 1348, ...). Left out: gunpowder, the 4 already in campaign_script, Templar arrest (dlva_orders owns it), vanilla America/Mongol notices, DLV-position quakes and plagues. 143 pictures added for the 13 events DLVA lacked art for (4 from ROCSS, Muzza from DLV, 8 stand-ins of the same subject). |

Live base hashes: tech 97ce427d, campaign_db 696791bd, descr_events f81be0bc, campaign_script 5aa03861.
