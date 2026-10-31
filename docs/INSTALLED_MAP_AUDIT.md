# Installed map identity audit

Baseline: combined main `72bd500173a0ba7ca828a62d027c1e27ee9acbf6`, Source Edition
2026.10.30.2. Implements the read-only map audit in
[the current work order](work-orders/2026.10.30.2.md). Native map files, contracts,
crosswalk, ports and original ownership are unchanged.

First collect the actual Windows installation using
`tools/capture_runtime_identity.py`, following
[the runtime handoff](FACTION_STATUS_TEST_HANDOFF.md). Copy its
`runtime-identity.json` to an evidence location accessible to the hydrated source
checkout. Then run:

```sh
python -B tools/audit_installed_map.py --capture /path/to/runtime-identity.json
```

The auditor verifies the selected checkout's chained map receipts before comparing
all canonical `data/world/maps/base/` identities with the reported installed
inventory. It checks the capture inventory digest and distinguishes the current
successor's regions/features pair from the runtime predecessor, sealed V3, and
missing/mixed/unknown pairs. Other terrain, height or map-file differences still
produce DIFFERENCES even when that pair is current. Extra installed files are
outside this scoped comparison; review the collector's full report separately.

Exit 0 means all reported base-map byte counts and hashes match; exit 2 means
missing or differing map files. Invalid inputs or failed source verification
raise an error and exit nonzero. Output goes to stdout; redirect it to a new
external evidence file if needed. The tool does not change installed files or
regenerate a cache.

Reported identity is not authenticated installation evidence. A digest detects
internal inconsistency, not a deliberately fabricated report. Capture origin,
executable/configuration, cache freshness, actual loaded source and native
behavior require independent evidence. No runtime gate passes from this audit.

Validation for this addition: four fixture tests cover current identity, missing
height data, predecessor classification, sealed/mixed pairs and inconsistent
inventory rejection. A synthetic current-inventory command-line run exercises
source receipt verification and report generation; it is not a Windows capture.
Run the regression cases with:

```sh
python -B -m unittest discover -s tests -p test_installed_map_audit.py -v
```

The actual installed-control comparison remains blocked pending Windows evidence.
