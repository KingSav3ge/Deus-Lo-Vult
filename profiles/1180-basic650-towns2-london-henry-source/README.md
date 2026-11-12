# London identity source layer: Henry II, summer 1180

This is a distinct source-only profile over the immutable BASIC650/towns2 source snapshot. It changes one existing London named-leader header from Alan, age 35 to Henry of_Normandy, age 47. The native faction england, leader flag, class, sex, coordinates and all 1,624 unit lines remain exact. No new character, family, heir, bodyguard or native title attribute is added. York and Rouen are unchanged.

The source scene is a9d5f612466c03a04115053b576dee80645b1c6cd8c1230c2603fa4e19dd35a4. Henry II's identity and completed age use the cited Factions evidence. The surname is an existing technical disambiguator, and London remains a gameplay host. Existing English name-pool spelling of Normandy corresponds to lookup/localization token of_Normandy; no provider bytes are changed. This is not proof of native name parsing or display.

Run from the source checkout with an existing parent for the new output:

```powershell
python -B tools/build_1180_london_identity_source.py --output-new C:\path\to\new-source-overlay
```

The builder reads only this profile and the exact parent source snapshot. It uses the unchanged merge_1180_beta_components.py parser/composer and verifies the exact inverse. Output contains only one changed scene and a source receipt, with references to the five unchanged parent native postimages and the same 222 asset pins. It is not a runnable mod, full build receipt or activation plan. No provider discovery or installation is performed.

The component is additive to the already-produced BASIC650/towns2 scene. Apply the parent cumulative net-BASE component first, then this identity layer against its exact postimage. Do not co-select the parent and identity components in one same-baseline merge; their scene preimages differ and the merger must reject that combination. The parent profile, frozen plan and all old receipts remain unchanged.

The separately pinned ACTOR-NAME-CONSUMERS.json records the accepted bounded review of the exact selected name providers, inherited traits, ancillaries, character definition and campaign script. That source review found no actor-name literal dependency on Alan, Henry or of_Normandy; it does not certify global consumers, engine provider precedence or native behavior.

Age 47 intentionally selects the existing older-start age branch (>35 rather than <=35), so this is not a mechanics-identical rename of Alan/35. Rule files stay unchanged and actual progression still needs native observation.

Native parser/localization, persistence, succession/family behavior, age-driven trait progression, 503-type capacity, gameplay, save compatibility and compiled localization remain unrun or held. The two non-village persistent commander gaps at York and Rouen are unchanged. No Yorkshire/Rouen proposal, optional village unit or minimap change is part of this layer. Use a fresh campaign for any separately authorized future test; this source work does not upgrade existing saves or authorize a launch.
