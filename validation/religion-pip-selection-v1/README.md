# Prospective religion pip provider check

This offline check pins Alpha 1.4 and consumes the accepted 12-icon coverage
matrix. It rehashes the source `dlva.cfg` and checks the configured
`[io] file_first = true`. Integration supplied the selected M2EX and
configuration hashes with staged/live parity, plus the exact hash and
`SUPPLIED_METADATA_JOIN_ONLY` status of the five-member receiver output.
The M2EX binary and receiver output bytes were unavailable in cloud. Their
pins are producer-attributed and are included in the fixture identity.

For one exact request, `data/ui/pips/pip_catholic.tga`, the real coverage matrix
pins the PACK member from `packs/data_2.pack`. The synthetic baseline records
both loose paths absent. The synthetic comparator changes only the mod-loose
state and its body pin at the same logical path, holding the exact PACK
candidate and static configuration constant. The comparator's digest is
fabricated test metadata and has no associated asset. An identical body or an
unobserved loose state cannot distinguish the routes. The result records a
prospective packed or mod-loose candidate only. It records no engine lookup
or rendering result, and activation stays held.

From the isolated receiving tree with the pinned parent Git object:

```sh
python3 -I -S -B validation/religion-pip-selection-v1/probe.py --repo .
python3 -I -S -B -m unittest discover -s validation/religion-pip-selection-v1 -p test_probe.py -v
```

Use `DLVA_PIP_REPO` for tests replayed outside a Git worktree. No pack,
proprietary binary, icon body or native runtime is needed. The inverse of the
add-only handoff is `git apply -R add-only.patch`.

## Minimum future observation

Only during a separately approved isolated run, open a Catholic settlement's
**Settlement Details** scroll and capture the visible Catholic religion pip,
or record that the surface did not expose it. The manual identifies the
religion section on this screen. Actual use of this exact pip by DLVA is part
of the observation. [Medieval II manual](https://www.feralinteractive.com/en/manuals/medieval2/latest/linux/)

For that same screen and process, record a run ID, process identity, time,
M2EX and effective config hashes, mod-root identity and the descriptor hash.
Attach the successful exact pip lookup correlated with the screen. For a
pack route, the lookup must identify the exact container and member, with the
member digest or recorded range tied to the pinned container. For a loose
route, it must identify the resolved mod-loose file and match its readback
digest. A pack-open event alone or a visible icon alone leaves provider
attribution unresolved. The single observation can identify one selected
provider. A precedence comparison additionally needs an approved isolated
same-path, different-body case, with the same provider-level lookup evidence.
