# 1180 genealogy life-status admission and stable binding gate

Baseline: `4775755c619785198c7e727b5dd943c3b48de4da`. This is research/tooling source, with zero native character, family, personality, label or calendar changes.

The admitted readable-name package remains exact at its 93 display bindings. Its external-editor prefix and active-label application holds remain. All 109 current authored personalities and 92 canonical mappings are byte-identical to their 4421d89c predecessor. No accepted names, AI preferences, Pécs repair or runtime work is replayed.

The prior genealogy reconciliation was not admitted into Main. This standalone successor includes its four verified research/held inputs byte-exact: six complete-ancestry role cases, 27 people, 26 parentage edges and ten held cases. It adds one new life-status admission and a portable validator. Use this successor instead of applying the older 8bd33e47 packet as well; neither package is a native-family adapter. Existing null vitals, original source rows and stable IDs remain.

## New classification

`william_x_aquitaine` changes from life status unresolved to deceased ancestor only. The [BnF authority notice](https://catalogue.bnf.fr/ark:/12148/cb16938162x) identifies Guillaume X, duke of Aquitaine, and indexes death in 1137. The chronological inference is limited to death before summer 1180. The catalogue's day is recorded as source wording; only year precision is used for this decision. This is institutional authority metadata, not a new reading of a medieval chronicle or independent primary corroboration. No birth, death, age or location is filled into the original person schema.

The existing [Epistolae Eleanor biography](https://epistolae.ctl.columbia.edu/woman/24.html) supports parent identity. It does not establish Aenor's death in this readset. `aenor_chatellerault` therefore remains unresolved and cannot be converted into a living actor. The resulting classification contains 17 deceased ancestors, eight living/living-role cases, one phase-conditional Louis VII and one unresolved life status. The other ten qualified family cases and 57 unreviewed selectable commands remain outside complete-family admission.

## Implemented validator

`tools/verify_1180_genealogy_life.py` validates exact packet fingerprints, source references, six ancestry positions, unique identities, a deduplicated acyclic parent graph, the single allowed classification delta and all native-materialization=false gates. It joins the five command contexts to Main's admitted display keys, canonical personality mapping, actual profile definitions and the explicit current 1180 source scene. A readable name or renamed Ireland ID cannot substitute for a technical key. The command-context join does not select any historical person as a native ruler or certify territorial ownership.

The tool reads only its named packet and four nominated source inputs. It writes no files and emits no engine records. It does not need donor assets, network, UI, a full build or a deployed game. Exit 0 means offline research/binding consistency only; source claims and native observation remain separately qualified.

```powershell
python -I -B tools/verify_1180_genealogy_life.py --root .
python -I -B tests/test_1180_genealogy_life.py -v
```

26 focused regressions cover the current data, preserved Aenor hold, dead/living/unknown actor activation, invented ages/vitals, technical-ID renames, display-as-ID substitution, duplicate people/cases/bindings, qualified/missing parents, unread/missing death evidence, later death bounds, erased unknowns, superseded start retiming, role-to-native-leader promotion, backdated marriage and native AI/profile mismatch.

## Integration boundary

Apply the additive patch to an isolated checkout of the stated baseline and run the two commands. The new source directory is not present in that baseline. No existing validator gate or frozen historical receipt is weakened. This validator is a separate explicit command; wiring it into a default release gate is the integrator's follow-on choice.

Before admission, recheck current Main and the nine named receiving files against the handoff receipt. If they changed, rejoin the packet to those exact current inputs instead of copying native postimages. No runtime, root Data, current profile payload, labels, source library, executable, installation or UI is modified. No native test was performed by this workstream. The external editor and engine genealogy/aging adapter, exact current ruler actor selection, and historical ownership/balance remain open. Canonical years remain 1060/1100/1180, 1225/1280/1330, 1380/1428/1444.

## R2 integration-review correction

Parentage edges now require a nonempty list of citation IDs. Every citation ID must resolve, and at least one cited source must have admitted access: relevant text read, relevant PDF text read or public extract read. Empty citations no longer pass through `all(...)`. Qualified/index-only citations may remain alongside a fully admitted citation; they cannot independently qualify the edge. The existing Louis VII father edge cites fully read E05 plus index-only E07. E05 supports admission; E07 is preserved without promoting its access status. An initial all-citations-admitted trial correctly exposed that mixed provenance and was retained separately; it is not the delivered gate.

Two negative regressions check empty citation IDs and a separate unread edge-only source, so the latter reaches the edge check without an earlier ancestry-position check masking it.

This revision changes only future-input validation, its tests and this README. All research/classification JSON, William X ancestor-only status, Aenor hold, stable IDs and native nonmaterialization boundaries are byte-identical to R1. Major/minor authority for selection-list enforcement remains unresolved and is not inferred from these data. Native/UI tests remain unrun.
