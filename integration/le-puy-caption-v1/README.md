# Le Puy display captions, Imperial 1180

The internal keys `Le_Puy` and `Le_Puy_Province` are unchanged. In both campaign text mirrors, the displayed values are **Le Puy** and **Region of Le Puy** instead of internal identifiers. This avoids implying an unattested political title. The edit changes no province IDs, positions, geometry, ownership, scripts, or saves.

Preview the exact forward or inverse transformation of both mirrors without writing:

    python -B replay.py path/to/data/text
    python -B replay.py path/to/data/text --inverse
    python -B -m unittest -v

This opt-in replay only accepts the exact recorded caption files. It is not a replacement for the canonical source tables. Native evidence, when present, is recorded separately. No game table, runtime dump, or save is distributed.

