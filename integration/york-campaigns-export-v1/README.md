# Optional York source replay

This add-only proposal is pinned to private staging dea21c1adfe71d323aa28ad8c5159e7e0834e002, tree 8a4a774b8841a0f04ce54b55ef8a005369a2ff15. The staging tree has the generic Campaigns-scene hook. Its older synthetic hook test, six-company recipe and installed replay packets have no exact York-plus-sovereign composition on the selected scene.

The command checks 18 exact input bodies and invokes the existing render_opening_delta hook in tools/export_current_authoring_source.py with the reviewed York scene and pin. The selected Imperial provider, proofs, Alpha contracts, sovereign component and installed replay packets remain in place. The hook's 1180-06-14 value is the selected authoring reference for this replay. The scene still uses Summer 1180. York keeps Roger, one Peasants company, two total companies and 160 nominal men. Only the second York company changes to armour-0 Town Militia.

From this directory, run against a hydrated private source checkout at the exact staging revision.

    python -B replay.py /path/to/source
    python -B replay.py /path/to/source --output-new /path/to/new-scratch

The default prints the receipt and makes no writes. The optional new, disjoint scratch directory receives york-only.scene, york-and-sovereign.scene and OUTPUT-PINS.json. The outputs are offline evidence for Integration.

| Output | Bytes | SHA-256 |
| --- | ---: | --- |
| york-only.scene | 536,294 | 70dc62a6145862995e8c9e4268625849cf4c61a1a26b7efba6edd07447259fd5 |
| york-and-sovereign.scene | 536,302 | 2da983a8ba9acd7ee25a7c60224210e64378f66c5575d3fd8d71b599f598371c |
| Default sovereign-only reference | 536,298 | 05923d70db2c455d5b973ba5fc5a87b7862d032773112f26aacfaeb6f1287f22 |

Run python -B test_replay.py with DLVA_YORK_EXACT_ROOT pointing to the exact checkout and DLVA_LONDON_0655_PREIMAGE to the retained 536,937-byte post-Rouen scene (8fb8375271dfae03ffb5a4227f51ebec75ad4bf2fc8569a11c2761621e488706). The tests use the real hook and London splice, compare the default exporter before and after, check the unchanged sovereign actor span and exact inverses, and refuse a stale scene, wrong company and changed sovereign actor. The test material stays local. This packet contains authored code, pins and instructions. Native testing and source admission remain separate.
