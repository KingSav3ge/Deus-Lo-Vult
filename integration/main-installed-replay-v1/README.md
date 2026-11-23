# Verified MSI replay sources

The existing MSI install received the Yonne and Luxey height corrections, the
guild duplicate-credit and Aarhus changes, the original HRE selector crest,
and later the Guadalcanal ground-class correction. The receipts describe
those bounded changes. They do not qualify every campaign, later MSI fixes
or whole-world geography.

## Default source export

Run the usual source exporter from a hydrated checkout:

```sh
python -B tools/export_current_authoring_source.py --root . --output-new ABSENT_DIRECTORY
```

The exporter preserves the selected ground-source body and renders the
161 reviewed Guadalcanal BGR words into a separate
`runtime-delta/data/world/maps/base/map_ground_types.tga`. Its receipt gives
the complete input and output hashes. The selected source LFS object is
`3b008c4ad368fc80cfa67d5377d9a5925c835244f99004591423728de92f80be`.
The output is
`da124766f480222f769ef63ccf4b911936acf7beb689e6a9c9328034a7640795`.
The isolated, separately measured MSI ground output is
`0be4ccae978d1cc08da31a57b64559e8785b46222572843ac8273b4d8b9a432f`.
The two receivers have different raster inputs. The Guadalcanal operation
was observed in a cold compile and a fresh Portugal campaign, including the
test edge in both directions and an unchanged nearby route control.

The inventory pins the byte-exact coordination ledger already present on
main after PR #28. The ledger itself keeps its current bytes. Source input
and inverse hash checks still apply.

## Optional replay

```sh
python -B height.py PATH_TO_EXACT_LOCAL_HGT
python -B aarhus.py PATH_TO_EXACT_GUILD_INPUT
python -B hre_crest.py --new-scratch-output ABSENT_DIRECTORY
```

Height and guild commands verify in memory by default. Add
`--output-new ABSENT_FILE` for a scratch output or `--reverse` against the
exact final postimage. The HGT chain preserves the Yonne word when applying
Luxey. Its input is the exact 83,815,532-byte pre-Yonne HGT
`511ad7797945ef16fe4f440e44d09af7a9d93cea9d2373e0fb9a23542f3962f8`.
The repository's legacy and observed-profile HGT bodies are different.
The guild replay consumes the original 69,600-byte table
`05f9ffa7fa6f242585166f61c06bb16cf2f41798bcaa4d666ca05ccaeba3d83c`
and reproduces the verified Batch 2 postimage. Later guild changes may have
different bytes. The HRE generator writes only four original selector
images to a fresh scratch directory. The operator's native HRE comparison
confirmed normal visibility and selection. The disabled state was unobserved.

The operator's verified Batch 1 combined MSI receipt is
`fb188d92787830f6f100c630161b295aaa512bbb19e91dafdcf29dbe08ed0152`.
The corresponding Batch 2 receipt is
`d47215d61001cf23fc3378a40e644192d697cfd36f7f65679c9f917bc547f32a`.
This handoff contains recipes for the bounded scope above. It does not
assemble those full overlays or modify any local installation.

See [the dated deployment evidence](DEPLOYMENT-EVIDENCE.json) for the
installed height pin and the distinction from the earlier draft plan.
