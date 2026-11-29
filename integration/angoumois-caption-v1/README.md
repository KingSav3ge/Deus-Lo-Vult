# Angoumois region caption

For 1180 Angouleme, replace the visible region caption `Angoumois_Province` with `Angoumois` without renaming the internal key or changing ownership, terrain, routes or population. Both source mirrors must change in lockstep. Angouleme and the Perigord/Perigueux control keys and spellings are preserved.

    python -B integration/angoumois-caption-v1/replay.py <source-root>
    python -B integration/angoumois-caption-v1/replay.py <source-root> --output-new <fresh-separate-directory>

The default is a read-only check. The second command emits only the two changed locale tables, their updated overlay manifest and a proof in a new private directory. It will not overwrite a destination or write inside the source checkout. It verifies exact hashes before staging and an exact inverse for both tables and manifest. The two runtime locale copies in the playable install have different full-file pins and require the separately tested installed overlay transaction. Never substitute these source tables wholesale for the installed runtime files.
