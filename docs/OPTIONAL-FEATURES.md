# Default-off development feature options

This is the retained **developer review layer**. It is superseded as shipping
product configuration by [the seven required base systems](REQUIRED-BASE-SYSTEMS.md).
Do not use these review switches to disable mandatory mod content. The product
entrypoint is `tools/build_base_mod_systems.py`; advanced optional gameplay systems
remain unavailable until their native adapters are qualified.

The integrated source includes four selectable **build-time** slices. Every
boolean in `config/dlva-feature-options.json` is false. No loader, native feature,
runtime setting or in-game options menu is activated by adding these modules.

| Option | Candidate output when separately selected |
| --- | --- |
| `dlv_royal_references` | 27 existing royal-family trait reference corrections |
| `dlv_player_ai_context` | Inactive player/AI context fragment for 35 building rules |
| `bb_player_bonus_cleanup` | Two gradual AI-bonus cleanup triggers for characters joining the player |
| `gr_inflation_core` | Pure treasury calculations and policy; no runtime cost effects |

`tools/build_feature_options.py` reads the saved profile and writes a new external
candidate directory. A default-off invocation produces one `FEATURE-RECEIPT.json`
and zero payloads; it needs no donor/native fixture files. Use normal platform
quoting for explicit paths:

```text
python -I -S -B tools/build_feature_options.py --profile config/dlva-feature-options.json --source-root . --tool-root tools --bundle-root explicit-bundle-directory --output new-external-candidate
```

The output must not already exist. Rebuild each selection from the clean pinned
baseline; never apply an option over a previous feature result. Turning an option
off does not uninstall a previous stage. Source and output containment checks,
strict booleans, component hashes, input hashes and declared writer conflicts
remain enforced.

Selected outputs require the exact reviewed Python components and applicable
native baseline files, source bundles (`campaign-donors.json`,
`character-dependencies.json`, `gr-script-sources.json`) and caller-supplied writer
inventory. A compact source-library metadata handoff is not one of those raw
source bundles. Do not pass the merged library's root as an implicit bundle or
assume pooled assets establish compatible definitions. Missing or changed inputs
must fail; they are not replaced by a fallback. The writer inventory is a caller
assertion, not an authenticated global runtime audit.

The source tools are `restore_dlv_native_features.py`,
`stage_other_mod_features.py`, `dlva_treasury_inflation.py` and the option builder,
alongside two unchanged admitted helpers. Components execute their verified byte
buffers; a cached module cannot silently replace them. Source candidates do not
execute donor Squirrel/native scripts or install anything in the game.

Ordinary fixture-absent discovery of the three delivered test modules runs
**65 cases: 41 pass, 24 explicitly skip their missing external fixtures**. The
test-only receiving amendment preserves every original function body and all
production pins. Two regressions check absent variables and explicitly missing
paths rather than failing at module import. Donor-backed cases remain unrun by
the integration admission. The actual default-off CLI also passed with one
receipt, zero payloads and no activation.

Real selected-feature execution, M2EX event bindings, dependency/writer closure,
save compatibility and gameplay remain separate gates. GR cost writes and restore
boundaries, WotN battle control, CRPFR legacy Hanseatic bindings and the old DLV
alternating calendar are held choices. KU/RoC follow-on modules remain separate
owner deliveries for later admission. None is silently added to the successful
R13 baseline. [Exact admission and patch lineage](../integration/features/DEFAULT-OFF-OPTIONS-ADMISSION.json)
record the eight source postimages.
