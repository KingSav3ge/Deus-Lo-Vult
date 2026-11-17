# Source70 selectable/native declaration guard

This is the Factions contribution for Alpha 0.6, staged separately for Integration.
Baseline: `7a50fc21cf8b380b25a79ffa12e784ce2d4e4ad1` on
`codex/startup-reserved-native-current-owner-20261114-70`.
The coordinator now calls tested Source70 **Alpha 0.5**. Older BETA_HELD strings
remain historical source-contract names, not the present product label.

The complete frozen fixtures have 93 native declarations and an exact partition
of 65 playable, zero unlockable and 28 nonplayable entries. The existing roster
and ordering are preserved. This guard does not choose a political roster or
certify that all configured player factions are playable in the engine.

The public actor `independents` projects to literal native `slave`; that slot
must be declared once, carry `special_faction_type slave_faction` and remain
nonplayable. Public caption **Independent Sovereignties** is preserved as
contract metadata. This validator does **not** read or certify a localization
provider. `Slave`, `SLAVE`, public names and display captions are not accepted as
universal aliases for a native selector token.

The declaration reader recognizes only the witnessed header forms: bare,
`spawned_on_event`, `shadowing TOKEN`, `spawned_by TOKEN` and
`spawns_on_revolt TOKEN`. It checks exact operands of the latter three against
actual declarations; it does not assert native spawning behavior or preserve
all qualifier semantics. Descriptor order and all selector lists remain exact
to this versioned contract. A changed roster needs a separately reviewed
successor, not a repin of this historical fixture.

Run from the proposal/repository root:

```sh
python -B -m unittest discover -s tests -p test_selectable_factions.py -v
python -B tools/verify_selectable_factions.py --descriptor validation/selectable-factions-source70-v1/fixtures/descr_sm_factions.txt --scene validation/selectable-factions-source70-v1/fixtures/descr_strat.txt
```

For Integration's real candidate, replace the two explicit input paths with the
**selected materialized descriptor and scene** from its own manifest. No root
directory is guessed and no shadow root or fixture fallback exists. The tool
prints JSON, exits 0 for this bounded source contract, and exits 2 on refusal.
It writes no file. `--contract` can relocate the same pinned contract; different
contract bytes are refused.

`EXACT_SOURCE70_FIXTURE` means the two complete native bodies match the preserved
Source70 pins. `SELECTOR_COMPATIBLE_OTHER_BYTES_FULL_SOURCE_NOT_VALIDATED` means
the bounded declaration/header contract holds but one or both complete bodies
differ. This permits independent scene-body work without laundering it into a
Source70/full-source receipt. Campaign body, chronology, actors, ownership,
statistics, culture, descriptions, AI, installed files and runtime behavior
are outside this guard. The report records both actual complete-file hashes.

No current verifier/cohort or source manifest was modified. Integration alone
chooses how to call this guard and must review/test it against its actual
combined Alpha 0.6 inputs. No package deployment or native acceptance follows.

Fixture provenance records the published contract/catalogue/component pins.
The scene is the byte-exact two-span Source70 projection of its pinned main
preimage, created only as a separate fixture. All prior source and evidence
remain unchanged. The handoff preserves the first failed parser and its full
failure log separately; the final parser includes the actual additional forms.
