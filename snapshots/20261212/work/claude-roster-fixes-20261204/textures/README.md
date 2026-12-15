# Missing unit textures fix (staged 2026-12-04, NOT installed)
Live battle_models.modeldb bc6dc4b8 -> staged 672fde6d. Only adds texture + attachment entries; no model added or removed.
The assessment counted 16 pairs; a full check of the live EDU 861bd21b against modeldb found 89 land unit/owner rows (86 distinct model/faction gaps) with no texture
(each one can crash a battle that spawns that unit). Every pair now copies a neighbour faction's texture. List: TEXTURE-FIXES.tsv (unit, model, faction, donor).
Groups: Woodsmen (poland, novgorod, kyiv, lithuania, rebels); EE siege crews for the 8 new Rus principalities; GR siege crews for serbia;
Cilician and Hejazi uniques; Dismounted Halbbruder (teutonic_order, HRE); Pike Militia (norway); Byzantine mercenary units for rebels (slave).
Ships were skipped: their soldier line is never drawn.
Install: copy stage/data/unit_models/battle_models.modeldb over the mod's, game closed. Rollback: backup-live/.
If live modeldb changes first: python tools/tex_gaps.py EDU modeldb descr_sm_factions > gaps.tsv (drop ship rows), then python tools/fix_textures.py modeldb gaps.tsv out.
