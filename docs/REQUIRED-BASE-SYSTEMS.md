# Required default feature layer

The mod's source builder now requires seven groups with no player switches:

1. DLV royal-relation reference repairs.
2. Player/AI context for existing building rules.
3. Cleanup of AI-only bonuses after player ownership.
4. KU diplomat language practice.
5. RoCSS fortification-loyalty rules, replacing three counterparts rather than stacking them.
6. DLV title ancillaries.
7. DLV education and progression programs.

This follows the latest Features requirement: Vanilla++ content belongs in the
base mod, while larger new systems can become optional only after qualification.
`config/dlva-mod-features.json` contains only `optional_features`; adding a core
identifier with either true or false is rejected. The previous four-option file
remains unchanged for developer regression fixtures, not shipping player choices.

```text
python -I -S -B tools/build_base_mod_systems.py --config config/dlva-mod-features.json --inputs REVIEWED_LOCAL_INPUTS.json --core-builder tools/build_mod_feature_policy.py --output NEW_EXTERNAL_BASE_LAYER
```

The explicit input object identifies the clean source, pinned components, raw
source bundles, KU/RoCSS trait inputs and a reviewed ownership inventory. Component
and source hashes must match. Never substitute a combined metadata index for raw
bundles or copy an older whole-file candidate over newer runtime amendments.
Output must be a new external directory. Missing, changed or conflicting required
inputs block the build; there is no partial-core fallback.

Root ran this actual CLI against the admitted canonical tools and the owner's
explicit offline review inputs. It emitted a candidate containing all seven
groups, the combined character source, all 700 existing ancillary definitions
and the context fragment. Fifteen education programs and title text references
were checked. This was an **offline composition using a synthetic owner inventory**,
not a newly performed global writer audit or native activation. No donor payload
is published in the authored source patch.

Native title geography/faction/image bindings, assignment/transfer uniqueness,
context loading, education/aging under the requested calendar and save/reload
remain required gates. The original ancillary content and its three known duplicate
trigger identities remain exact. No title/statistic was fabricated or deleted.
The successful R13 game baseline was not modified by this source admission.

With the explicit review fixture paths, the policy/base tests exercise composed
payloads. Without them, pure configuration/pin tests still run and donor-backed
cases explicitly skip; missing environment variables no longer break discovery.
The test-only receiving amendment preserves every original function body and all
production pins. [Exact source and patch lineage](../integration/features/MANDATORY-BASE-ROOT-ADMISSION.json)
records the seven new files and native holds.

GR inflation calculation remains an internal helper. Economy/logistics, WotN
battle control and realm-transform systems are beyond-core categories with
unqualified adapters, not available gameplay checkboxes. Mandatory title or
education systems cannot be demoted to optional switches to bypass their gates.
