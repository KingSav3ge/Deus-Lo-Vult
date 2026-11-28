# Gloucester 1180 starting Town Militia

Scratch-only proposal from private Main `49ec247aba88353adac646d1cc58736301117593` and the exact installed Spring 1180 scene. The only runtime target is `data/world/maps/campaign/imperial_campaign/descr_strat.txt`. The Main profile uses the selected copy under `authoring/current-source36/`. The Canterbury candidate remains held for Atlas's Kent correction.

Replace the sole Peasants company type in John's existing England army at Gloucester, (2317,1119), with Town Militia. The company retains experience, armour and weapon level zero. The two exact EDU records grant England ownership and both list nominal soldier count 80 and free-upkeep eligibility. Gloucester remains a village with population 400, a wooden palisade, and its existing owner and actor. The Town Watch recruitment floor, governor requirement and religion threshold stay exact.

## Placement and active dependencies

Gloucestershire's installed region row gives Gloucester and RGB 189/215/101. All four tiles adjoining the black marker at (2317,1119) carry that RGB. A four-neighbor walk over recognized province colors within x2250–2400, y1060–1210 reaches London in 21 land-mask steps and York in 64. The Kent marker is in a different component in that window. This is a static placement check. It does not certify movement rules, provincial boundaries or exact geographic scale. The royal castle recorded at Gloucester from 1155 supports the choice of a local garrison. It does not establish a specific 1180 soldier count or authenticate the existing game actor. [Gloucestershire Historic Environment Record](https://historicengland.org.uk/listing/heritage-gateway/results/record/e69ad6e1-bf9b-47ba-a9e7-09ef69119b25/MGC34585)

The completed Cranborne A23/B24 comparison uses this same Gloucester starting coordinate. Its measured routes and 200-man Peasants company remain historical controls for the tested build. Do not carry unit-specific mobility observations over to the candidate. The current installed ground matches the later accepted Cranborne B output. This proposal changes neither ground nor ownership, and the active map work reviewed shows no outstanding Gloucester placement or ownership correction. [Cranborne native review](https://github.com/KingSav3ge/Deus-Lo-Vult/blob/49ec247aba88353adac646d1cc58736301117593/integration/cranborne-ground-replay-v1/NATIVE-REVIEW.json)

The MSI forward guard rechecks 29 England Town Militia art hashes and nine descriptor, localization and map hashes. Both English mirrors contain the exact Town Militia display key. The known English art route covers the small and large unit cards, officer, meshes, sprite files and banners. Previous England Town Militia campaign placements at London, York and Rouen and the Scottish Glen battle evidence are existing controls. No new assets are included or copied.

| Profile | Input and exact inverse | Candidate |
| --- | --- | --- |
| MSI | 536886 bytes, `03530ffdba35deb8ada8e126df8ce5767930a0b7a757accee3b6495e9d9c0d70` | 536890 bytes, `00b1e0f2ead21db38bbecbfbfaf254a4608bc3f9b02b4e87028dfb1f10f9f96d` |
| Main selected | 536304 bytes, `9d8abcdda65b9242aa9e8742cddcaba9b6596988fb5b92f42ae57798b0851dc5` | 536308 bytes, `288b39c8078d743ed60aa54d035ee2dff841a9d32eb4776098732726652de0a2` |

The exact MSI token begins at zero-based offset 41353 on line 2844. It is at offset 41203 on line 2840 in Main. All other scene bytes, including the Kent army and each previous England substitution, are preserved.

## Reproduction

Run from the packet directory with `$Profile` set to `main` or `msi`. Set `$InputRoot` to the exact receiving root. Scratch outputs must be fresh, outside Steam and disjoint from the input. Main's historical selected manifest remains authoritative until Integration admits a successor.

```powershell
py -3 -B replay.py --profile $Profile --source-root $InputRoot
py -3 -B replay.py --profile $Profile --source-root $InputRoot --output-new $Staged
py -3 -B replay.py --profile $Profile --source-root $Staged --inverse --output-new $Restored
```

Set `DLVA_MAIN_FIXTURE` to the selected-source fixture and `DLVA_MSI_READONLY` to the exact MSI root for `py -3 -B -m unittest -v test_replay`. All eight checks passed, including the 38 input pins, precise patch and inverse, static land connection, stale-scene and duplicate-apply refusals, actor and town guards, and missing and changed provider refusals. MSI was read only.

The native acceptance gate is matched fresh England starts at the same season, unit scale and build. A should display one Gloucester Peasants company and B one Town Militia company of the same size with both English cards. Require the company to remain through one full round and one restart and isolated save reload, with Gloucester tier, owner, recruitment availability and other starting rosters held constant. Captain identity and the previous Peasants route receipt are separate from company persistence. No native acceptance run occurred in this work.
