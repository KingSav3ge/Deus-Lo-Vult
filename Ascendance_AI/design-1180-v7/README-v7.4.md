# AI personalities v7.4 (staged 2026-12-04, not installed)

## What v7.4 fixes
- **The 10 batch-3 realms get their own designs** in `design-batch3.json`: duklja, estonians, semigallians, prussians, perm,
  mordvins, damot, shewa, manden and djenne. Before this they borrowed asc_serbia, asc_lit, asc_makuria, asc_hedjaz or
  asc_berbers and inherited those factions' rivals: Damot and Manden against the Ayyubids, Shewa against Jerusalem, and the
  Baltic and Volga tribes against Poland as treacherous steppe raiders. Their ai_label now points at `asc_type_<type>`,
  their set_ai_personality tag matches the type, and rivalry and partnership run both ways.
- **Faith families.** The reigns script now treats shia and ibadi as islam, oriental as orthodox, and tengriism and african
  as pagan. It uses the family wherever it compares two realms' faiths, matches rel: eras, keys Hates/Fears-faith quirks,
  or picks the jihad and crusade switches. Shia and Ibadi rulers can now turn to jihad, and Hates-islam traits now
  reach Shia realms. A holy war against a sister sect gets half the holy weight.
- **Engine API fixes** (checked against M2EX api.d.nut):
  - `aiStats` is a method. v7.3 read it as a field, so the opportunism bonus for foes with 2+ wars never fired.
  - `isNeighbourFaction` takes a Faction object, not an id. v7.3 passed the id, so the neighbour fallback for rivals and
    partners, and the player-cares check, failed silently.
  - `game.religionName` returns "" rather than null for an unknown index. An empty name is now treated as unknown.
- **Byte-deterministic build** (`sort_keys`). Two builds give the same hash.
- **Batch 4 (optional).** `design-batch4.json` holds savoy, montferrat, brandenburg, champagne, burgundy, chimor, wanka
  and cajamarca. The builder and installer apply each design once its faction is in descr_strat, and skip it with a note until then.
- **Folded realms.** If leon is landless, its place in other realms' rivals and partners goes to castile.
- `apply_wave2_labels.py --design ... --optional ...` takes any design file. `build_reigns_v7.py` merges wave2 and batch3.

## Not changed
- AI database 6aaa6db8 (all asc_type_ labels already exist).
- No writable per-faction betrayal field exists in api.d.nut (only persona indices, aiLabel and aiFrozen).
  For ids above 30, the betrayal disposition is still emulated through invadePriority.
- The forest pagans keep their `balanced genghis` headers, and estonians did not get a sailor economy: no header tool exists yet.

## Install
`work\ai-personalities-v7-4\install_v74.py` rebuilds all three files on whatever is live at install time and checks every
diff (see INSTALL.md there).
