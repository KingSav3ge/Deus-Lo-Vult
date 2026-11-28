# Schwerin 1180 castle garrison

Replace the sole Peasants company under Elberhard at Schwerin (2468,1163) with the already defined `DLVA 1180 Mail Spearmen Proxy`, displayed as **Mail Spearmen** in both English text mirrors. This is a one-for-one company replacement. The authored nominal count changes from 80 to 72, with one officer in the new definition. The existing spearmen combat profile and conditional free-upkeep eligibility come with the unit. Experience, armour and weapons stay zero. The Holy Roman Empire owner, region ID, actor record, village-level castle, population 400, motte-and-bailey, and all recruitment rules are preserved. Rostock stays the nearby Peasants control.

The A31 picker positively identified the Holy Roman Empire in its third slot. B38's diagnostic log SHA-256 `b38a318e8e4ea822665668eaa7e3bc35554e5d6da6816760405d8910f50026e1` attaches region 301 to the Empire at line 51113 and Elberhard's army to it at 51333. Lines 51111 and 51327 establish the Rostock control, region 292. The raw settlement markers and four cardinal neighbours independently match the installed region colours. Schwerin's documented fortress at the site predates the 1180 opening. [Schwerin municipal castle history](https://cms.schwerin.de/en/visit-schwerin/facts-and-history/)

## Exact inputs and output

Main baseline `1d4a321232238faefa8899104364f881ee11dd89`, selected Imperial scene blob `f2b245714d03fb0310b1bed18e5b16fcb7c31ef5`. Apply to `data/world/maps/campaign/imperial_campaign/descr_strat.txt`, under `authoring/current-source36/` for Main. The receiver profile includes installed Lincoln.

| Profile | Before bytes / SHA-256 | Candidate bytes / SHA-256 | Token offset / line |
| --- | --- | --- | --- |
| Main selected | 536304 / `9d8abcdda65b9242aa9e8742cddcaba9b6596988fb5b92f42ae57798b0851dc5` | 536325 / `4290e341e2547d8d87beb4d4c038e8789004f0ef1f2d31cff6f85781311383d8` | 64303 / 4379 |
| MSI receiver | 536894 / `4f85f41d794583fc367c147eac45e7d5c1b8e1a0f32a00a8864b208e304519c4` | 536915 / `30c006d8d97517a9675094c47f2623c82934d8a7555a63176be5f08c2d6d8660` | 64509 / 4384 |

The live EDU already grants `holy_roman_empire` explicit ownership. The soldier, officer and sole armour model use the same mod-local model record. Its Empire material and attachment rows explicitly name the texture pair, shield materials and sprite. The palette and filename of the explicit sprite route come from the model record. The file named `france_Dummy_EN_Spearmen_ug2_sprite.spr` and both associated pages are physically present inside this mod, as are all four model meshes, both Empire cards, and the body and shield textures. The faction banner and crusade banner resolve from exact Empire XML rows to meshes and textures also present inside this mod. All 19 visual asset files and 10 descriptor/map/localization inputs were hashed directly under the mod root. No stock search, missing-art substitution, new art or runtime lookup assertion is involved.

## Replay and acceptance

```powershell
py -3 -B replay.py --profile $Profile --source-root $InputRoot
py -3 -B replay.py --profile $Profile --source-root $InputRoot --output-new $Staged
py -3 -B replay.py --profile $Profile --source-root $Staged --inverse --output-new $Restored
```

Use profile `main` or `msi` and fresh scratch output directories. Set `DLVA_MAIN_FIXTURE` to the exact source fixture and `DLVA_MSI_READONLY` to the exact installed mod root for `py -3 -B -m unittest -v test_replay`. Six tests passed. Both profile inverses restored the input bytes from scratch outputs. The receiver was opened only for reads.

For native acceptance, compare matched fresh Holy Roman Empire starts with the same unit scale. At Schwerin require one Peasants company on A and one Mail Spearmen company on B, with both correct cards and the authored 72 rank-and-file plus its officer accounted for. Rostock should remain one Peasants company. Check Schwerin's castle tier, owner and company through one ordinary round and a disposable save/reload. Check the company in the settlement independently of the engine's lesser-general teardown. Any wrong host, missing company or card, or unrelated roster change fails. A43 and B44 both used the intended signed HGT and the same complete compiled cache. Native A43 showed one 200 Peasants company at Schwerin and one at Rostock. B44 showed the correct Mail Spearmen cards and 181 personnel at the chosen unit scale, retained the Motte and Bailey and the unchanged Rostock control through a full campaign round, and reloaded a disposable save in the same process. Existing saves were untouched. No independent cross-process reload is claimed. Native report SHA-256: cfe1408072c8d193ff202cb809afe57b92ebe2e1dffeb21c98c2903043d1d47f.
