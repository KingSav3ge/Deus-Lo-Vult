# Retiring the three west-coast communities after the re-projection (12-09, plan, nothing staged)

Map's whole-map re-projection, approved by Ian at 22:29Z, cuts the Americas at 110°W. Three factions lose all their land:
haida_communities, mowachaht_yuquot and musqueam_communities. Northern Plains also loses its two westernmost towns.

## Approach: hold the slots, don't delete

The faction ids stay in descr_sm_factions, so the slot count, logos, banners, AI, rosters and every script table
keep working without edits. Each one is referenced in 21 files (sm_factions, banners, AI db, character, model_strat,
names, accents, EDA, EDB, EDU, modeldb, campaign_script, win conditions and 8 nuts). Deleting the ids would mean
editing all 21 and would free nothing the engine cares about.

In descr_strat, after Map's converted strat lands:
- Each of the three faction blocks becomes an empty held slot: `dead_until_resurrected`, a denari line, and no
  settlements, armies or characters. This is the same form as the 12 breakaway and colony slots.
- Their character_records and relatives go too.
- The block stays above the diplomacy section (the engine stops reading faction blocks after faction_relationships).
- Northern Plains: its two west towns are handled by Map's conversion. I'll check the faction keeps a leader at a
  surviving settlement and that one army per settlement tile still holds (fix_stacks.py).

Later, when a future eastern faction claims a held slot, it gets renamed. The rename touches the 21 files listed
above, which is the same job as any new faction (the Codex builder handles most of it).

## What else to check after Map's stage
- descr_win_conditions: entries for held slots are harmless, but holds naming deleted regions would break parsing
  (world.cpp 3145 stops at the first bad entry). That's the Victory thread's file, so flag any region holds that
  fall west of the cut.
- dlva_community_homelands.nut and dlva_local_names.nut list homeland regions for these three. Region names that
  no longer exist need to be dropped by those nuts' owners, or guarded.
- newfac4 (Shanga, Calos, Kuelap, Alwa) carries map coordinates. Rebuild it on the converted strat and tell Map
  before installing.
- The stage-greenland creator fix carries no coordinates. Rerun tools/greenland_creator.py on the converted strat.
