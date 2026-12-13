# Factions on the globe map (12-10, plan, nothing staged)

This plan checks Map's 'removed' list (100 regions, work/claude-globe-20261210/markers.json) against live strat ownership.
98 of the regions are owned in live strat: 87 are rebel and 11 belong to 8 factions, and each of those 8 loses all its land.

| Faction | Land lost | Recommendation |
|---|---|---|
| northern_plains_communities | Northern Plains, Peace-Athabasca South, Upper Saskatchewan | **Re-home** to Middle Missouri (DLVA8_Assiniboine_Interior_South_District_Region, rebel now). Its leader is Sheheke (Mandan) and its pool is Mandan/Hidatsa: the Middle Missouri villages are its real homeland. |
| kilwa | 2 Tanzania-Mozambique coast towns | **Re-home** to Pemba (DLVA8_EA_Horn_11_Region, rebel now). Pemba had Shirazi-era Swahili towns (the Shirazi founding tradition joins Kilwa, Pemba and Mombasa). Lamu stays for Shanga in the new-factions stage, so the Swahili coast keeps two factions. |
| wanka | Mantaro | Hold the slot. No Wanka land survives, and Kuelap goes to the Chachapoya in the new-factions stage. |
| upemba_communities | Upemba | Hold the slot. Ntusi stays as the Great Lakes community. |
| upper_xingu_communities | Kuhikugu | Hold the slot. |
| haida_communities, mowachaht_yuquot, musqueam_communities | Pacific Northwest | Hold the slots. |

**Held slot:** the faction stays in descr_sm_factions with all its art, AI and rosters. Its strat block becomes
`dead_until_resurrected`, a denari line, and no settlements or characters, the same form as the breakaway slots.
That frees 6 slots for future eastern factions without touching the 21 files each id appears in.

**Re-home:** the faction keeps its id, names, logo and AI. Its settlement block, leader and garrison move to the new
region, using Map's converted coordinates. The new region leaves the rebels.

## Order of work, after Map's globe stage installs
1. Rebuild on the converted strat: apply the held slots and the 2 re-homes, run fix_stacks, and check the leaders and heirs.
2. Rerun the Greenland creator fix (rule-based, 28 lines).
3. Rebuild newfac4 (Shanga at Lamu, Calos, Kuelap, Alwa), checking Calos and Kuelap are still on the map, and run the move above diplomacy.
4. Ping Mod Features to rebuild the win file on that strat, then install it on Ian's approval.

## The eastern strip (added 12-10 after Map's correction: the east edge is at column 2994)

The 100 landless regions now sit on the strip past the old edge. I placed each one with Map's globe.inv on its
markers.json city position and gave it a 1180 owner. The full list is strip_owners.tsv, with region, lon, lat,
owner and reason.

| Owner | Regions | Area |
|---|---|---|
| ghurids | 4 (rechecked on the final 3400x1750 seats, strip_regions.tsv) | Ghazni, Kabul and Bamiyan (Ghurid since 1173); Multan and Uch (taken by Mu'izz al-Din in 1175-76) |
| qara_khitai | 18 | Fergana, Talas, Balasagun (the gurkhan's capital) and Semirechye; Kashgar, Yarkand and Khotan (Eastern Karakhanid vassals) |
| rebels | 74 (96 seated rows after Map rebuild 03:17Z) | Sindh, Kutch and Gujarat (Soomras, Chaulukyas); Makran; Punjab and Lahore (the last Ghaznavid, Khusrau Malik, until 1186); Kashmir (Lohara) and Ladakh; Badakhshan, Pamir and Wakhan; Uyghur Qocho, Naimans and Kyrgyz; Kazakh steppe (Kipchaks, Kangly, Kimeks) |

Peshawar sits on the band edge, so check it against Map's final cells.

**Recommendation for the 6 held slots:** the strip's rebel blocks are exactly where 1180 had real states that DLVA lacks.
Use the six freed slots (wanka, upemba, upper_xingu, haida, mowachaht, musqueam) for **Ghaznavids of Lahore,
Soomras of Sindh, Chaulukyas of Gujarat, Kashmir (Lohara), Qocho Uyghurs and Naimans**. They'd be built later with the
Codex builder (names, rosters, logos, AI), one batch, after the map is in game.

**Caveats:**
- The strip regions still carry American internal names (Kauai, Yukon and so on). Display names and labels need Map or Labels to rename them before players see them.
- The owner bands are drawn on longitude and latitude, so a cell straddling a line could fall on the wrong side. Recheck against Map's final region shapes.
