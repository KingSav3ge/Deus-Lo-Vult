# Stage: text for all 157 factions, 2026-12-03 (NOT installed). Supersedes stage-sw.
Both expanded.txt mirrors, built on live (aa2c1ba3 / 8299e8cf) after batch 2:
  python tools/build_names.py <live> stage-names2/data ; python tools/build_sw.py stage-names2/data stage-text/data
- Names for the 42 batch-2 factions (they went live with no {ID}/{ST_ID}/EMT keys): names/faction-names-1180.txt rows 116-157.
- Picker strengths/weaknesses for all 157 (names/strengths-1180.txt), on Ian's rule.
expanded.txt aa2c1ba3 -> fb20ffe1; english 8299e8cf -> 823d8ead. campaign_descriptions unchanged.
Install (game closed): python tools/install_stage.py stage-text/data stage-text/BASE.json
