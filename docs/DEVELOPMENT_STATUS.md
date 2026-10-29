# Current development status — V8

The repository's current tree is the V8 editor checkpoint with current supporting data and documentation. Older split source archives, the standalone AI overlay, older-version catalogues and copied legacy provenance directories are absent from `main`. The previous tree remains in Git history; reference branches remain available.

The default dataset is the validated V8 Ife/Benin core revision: 377 active data files, a 2762 × 1520 canvas, 93 faction entries, 109 personality profiles, 1803 region definitions, 1781 city markers, 547 assignments and 608 physical ports. There are 482 geographic districts in the catalogue. Eight active region/definition/localization files changed; physical layers, scenario ownership and personality definitions remain exact to the pinned baseline.

The standalone package is repackaged from this clean tree. Its checksum includes the approved Ife/Benin map changes, reconciled manifests and three current workstream handoffs. The two new editing districts remain unassigned.

Fifty-eight independent checks passed for the current integration. The forty source data checks and sixteen original source-package checks refer to the original pre-split V8 baseline. The current repository/package has its own portable verifier. Windows GUI, M2EX capacity, game loading, units/buildings and long-term movement balance remain untested.

Major-content cutoff: 1780. Limited event-support scope: January 1, 1800. Continued play is intended. The four round-number dates are registry research snapshots; future playable bookmarks will be selected around significant events. The modular event simulation remains development work.

Workstream ownership, retained feature requirements, feasibility gates and the Anatolia–Byzantine prototype plan are in [DLVA_PROJECT_HANDOFF.md](DLVA_PROJECT_HANDOFF.md). Machine-readable routing and requirements are in `config/project-workstreams.json` and `config/dlva-feature-backlog.json`.

The historical registry is now 0.2.0: 351 records, 21 added stable IDs, 33 behavioural phases, 89 sources and explicit field-level review. All 109 current profiles remain exact. The actor registry supplement and personality matrix describe the pinned baseline, whose actor ownership and profiles are unchanged in the current core map revision. See `historical-registry/import-receipt.json` and the registry README.

Current evidence: `validation/workstream-handoffs-integration.json` and `reports/workstream-handoff-receipt.json`. The original packets are retained as reference exports; their prose and reproduction scripts are not independent instructions.
