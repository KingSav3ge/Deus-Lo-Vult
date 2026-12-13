# BCBuff story events for DLVA (merge plan, step 4)
Idea, dates and prices from **BCBuff 3.0** (Broken Crescent); script and text written new for DLVA. 20 pictures are BCBuff's own
(renamed dlva_story_*). No licence was found: private use only until the BCBuff team agrees, and credit them in any release.
- New: script/modules/dlva_stories.nut, 20 pictures in 11 culture folders. Changed: dlva_baptism.nut (one line; the religion command
  had its two faiths swapped). campaign_script.txt, historic_events.txt and descr_strat.txt are not touched.
- Build/check: `py -3.13 tools/build.py`. Install: `py -3.13 tools/install_stories.py [--dry]`, undo with `--rollback DIR`.
- In game: `sq ::dlva_stories_probe()` (0 bad names expected), log tag `[STORY]`.
- Never run in game: army spawning, Bulgaria waking, the Georgia/Alania vassal bond.
- Left out: Rus unification and the restored empire (dlva_formables has them), India beyond notices (off the map), Damascus (Saladin
  already has it), BCBuff captain/governor/tolerance rules (plan step 7), start letters (Factions thread).
