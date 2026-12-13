# Traits and ancillaries stage, batches 2-5 (staged 2026-12-04, not installed)

Built on live EDCT 0f8deee9 / EDAN 89ea1bb9 -> stage EDCT f65e90e2 / EDAN 2a8c3720 / export_ancillaries ce0c4fca -> e3bcb261 (both copies) (stage-traits/).
`tools/apply_traits.py install` rebuilds from live, backs up, writes a RECEIPT; `rollback <backup dir>` restores.
Touches export_descr_character_traits.txt, export_descr_ancillaries.txt and both export_ancillaries.txt (no EDB, no script).

## Batch 2: triggers pointed at real cities (602 references, 85 names)
DLV triggers name cities by internal name. After the region merge and renames:
- 81 names were no longer on the map, so their triggers could never fire. These include crowns, Seats of Power,
  Reconciled to Nobility, relics, pilgrimages, the Hansa offices, and the per-city "lord of X" ancillaries.
- 4 names now belong to a **different city**. Norway's crown and Seat of Power fired at Kokemaki in Finland
  (internal "Oslo"). Riga was Drohiczyn, Minsk was Turku, and Tripoli was the Libyan Tarabulus instead of the County of Tripoli.
- 2 automatic matches were wrong: Santiago (Cape Verde instead of Compostela) and Southampton (Hudson Bay instead of Winchester).

Merged cities follow their keeper (Aarhus -> Viborg, Vienna -> Linz). Cities missing in 1180 use the nearest stand-in for the
same place: Stockholm -> Uppsala, Riga -> Koknese, Tallinn -> Tartu, Tenochtitlan -> Culhuacan, Nicosia -> Kyrenia,
Visby -> Kalmar, Oslo -> Bergen (Norway's royal seat). The full table is in tools/patch_cities.py.
The Hansa founder triggers (I_SettlementOwner, 340 lines) used Oslo and Riga too and now test Bergen and Koknese.
Result: every SettlementName and I_SettlementOwner in both files is a settlement on the live map.

## Batch 3: AI lords included where it fits
Once AI twins are counted, only 24 traits are still player-only. These stay player-only by design: the supply
system (Supplies, TimeInField, Turnsaway...), the school minigame and the dungeon events.
The change is to StrikeQ's field training, where a young lord learns Command, Chivalry, Dread, Piety or Loyalty from a skilled relative in the field:
- It now works for AI lords. A lord whose career v2 aptitude makes him a soldier starts the training window.
- The window was 6 turns (3 years at DLV's 2 turns a year). It is now 12 turns, which is still 3 years.

## Batch 4: text
Loseauthority pointed at 9 text keys that do not exist. They now point at the existing auth*_effects keys.

Checks: tools/validate.py (aging pass), stage against live: 9 fewer errors, nothing new.
Not seen in game.

## Batch 5: coronation, Seat of Power and the nobles for every faction
DLV's coronation chain works like this: an uncrowned king offends the nobles, which leads to disobedient lords and possibly civil war;
a crowned king can reconcile with them at the crown city, and a king in his seat gains Authority. That chain was written faction by faction
for only 26 of our 167 factions, so the rulers of the other 141 could never be crowned, never sat in a Seat of Power and never
had to deal with their nobles. DLV also tested "crowned" as Subterfuge 9 or more, using a hidden +9 on each crown, so any
leader with high Subterfuge from other traits counted as crowned.
- The 184 per-faction triggers are now 7 that work for every faction. The Seat of Power and reconciliation happen in the faction's
  **capital**, wherever it has moved to. "Crowned" now means holding royal regalia.
- Factions without one of DLV's 28 named crowns get regalia from their own tradition. The player's ruler receives it in the capital,
  and the AI's receives it as DLV's crowns did (50% a turn):

| Tradition | Regalia | Effects |
|---|---|---|
| Christian (Catholic, Orthodox, Oriental, heretic) | Crown of the Realm | +2 Authority, +1 Command, +1 Piety |
| Islamic (Sunni, Shia, Ibadi) | Seal of Investiture | +2 Authority, +1 Law, +1 Piety |
| Steppe | Tugh of the Ruling House | +2 Authority, +1 Command, +1 Troop Morale |
| Pagan | The High Seat | +2 Authority, +1 Command, +1 Troop Morale |
| African traditional | The Royal Drums | +2 Authority, +1 Popularity, +1 Law |
| Mesoamerican | The Turquoise Diadem | +2 Authority, +1 Piety, +1 Law |
| Native American | The Sacred Bundle | +2 Authority, +1 Popularity, +1 Piety |

DLV's named crowns (Saint Stephen's at Buda, Reims...) are unchanged. They use existing crown images; the art pass could add
proper ones. **Needs a launch check:** the "in the capital" test is DistanceCapital < 2 while in a settlement, and it has not been tested in game yet.

# Batch 6: court events (staged 2026-12-04, not installed)
campaign_script only: rebuilt at install on live (last check: 4b7dba23 -> see stage-events) (stage-events/). `tools/apply_events.py install | rollback <dir>`.
DLV's yes/no court events return for the player. Their text and their trait and ancillary rewards were still in DLVA, but nothing offered them:
- Royal Hunt (knights' stables), Tournament (barons' stables), Trade Fair (fairground), Banquet (town hall) and Royal Justice
  (council chambers). Each costs 2,000-3,000 and gives DLV's rewards to the king and nearby lords.
- Holy Council: offered to every faith with a major temple, not just the Catholic, Orthodox and Sunni faiths.
- Gambler (tavern), Money Lender (when the treasury is negative: 20,000 now, repaid over 10 years) and the Mercenary
  Trader, which reopens one of the 8 mercenary camp offers that 40 recruit lines are waiting on.
- Dungeon: a disobedient lord in a castle with a dungeon can be jailed or pardoned while the king holds his seat.
- Each event has a 3% chance a turn, which keeps DLV's yearly rate at 4 turns a year. DLV's points lines are dropped. Retire,
  Draft and Civil War are left out: aging and careers already handle retirement, and the other two ran on DLV's points system.

# Batch 7: the Hansa for every faction (staged 2026-12-04, not installed)
Live EDCT f65e90e2 / EDAN 2a8c3720 -> stage EDCT 62f9a5ca / EDAN 1597dad0 / export_ancillaries (both) e620fd2a (stage-hansa/).
`tools/apply_hansa.py install | rollback <dir>` rebuilds on live.
DLV made a leader Founder of the Hanse (+20 Trading, +2 Authority; his heirs inherit a share and one general becomes
Comes Hansae) when his faction held 4 of the 6 Hansa cities. It was written as 15 combinations for each of 17 factions, 255 triggers in all, so the
other 150 factions could never found it.
- Each Hansa city now has a **Kontor**: the governor of London, Flanders (Ghent), Hamburg, Stettin, Bergen or the Daugava (Koknese, for
  Riga) receives it if the city has a market (+10 Trading, +1 Popularity).
- A leader whose faction holds Kontors in 4 of the 6 cities founds the Hanse, whatever his faction. The 255 triggers are now 15.
Checks: validate.py shows no new errors.

# Batch 8: a royal banner for every faction (staged 2026-12-04, not installed)
Live EDAN 1597dad0 -> stage 51d55e41, export_ancillaries (both) e620fd2a -> b523c03c (stage-banners/, banners + balance). `tools/apply_banners.py install | rollback <dir>`.
DLV gives the faction leader and heir a royal banner (+3 or +4 Troop Morale, plus Popularity, or +50% movement for the eastern horse peoples).
It exists for only 28 factions, so the other 139 fight without one. They now get one from their tradition:
Royal Banner (+3 Troop Morale, +1 Popularity), Banner of the Dynasty for Islamic rulers (+3 Troop Morale, +1 Piety), and Standard
of the Horde for the steppe (+3 Troop Morale, +25% movement). The images are existing DLV banner art used as placeholders for the art pass.
Balance caps (tools/patch_balance.py), with each effects text corrected to match: movement at most +30% (10 ancillaries were at +40-50%,
including 7 eastern royal banners); general hit points at most +2 (6 relics and advisors gave +4 or +5); Venice crown trading +30 -> +20; three +4 morale banners -> +3.
