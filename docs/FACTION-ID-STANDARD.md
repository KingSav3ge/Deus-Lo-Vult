# Standardized faction IDs and native aliases

Ian selected **standardized IDs with aliases first**. New authoring code uses meaningful ASCII lowercase `snake_case` IDs. Existing native keys, display labels, registry IDs, character records, units, families, scripts, portraits and symbols remain unchanged. This is an authoring compatibility layer; the engine does not read or implement these aliases itself.

The catalogue covers all 93 declared faction slots and all 526 research-pool records at published source `fd8265efb6c470f3bb40b5c726ec745ebc43dc29`. It changes 44 authoring spellings; 49 already conform. Examples:

| Existing native key | Standard authoring ID |
| --- | --- |
| `spain` | `castile` |
| `milan` | `lombard_league` |
| `russia` | `novgorod` |
| `timurids` | `georgia` |
| `hre` | `holy_roman_empire` |
| `elo` | `jerusalem` |
| `lit` | `lithuania` |
| `kingdom_of_leon` | `leon` |
| `kingdom_of_navarre` | `navarre` |
| `dlva_spain_formed` | `spain` |

These aliases preserve the declared current source associations. They do not independently certify historical identities, starting availability, independence or validity at other bookmarks. In particular, a key meaningful in one source mod must not be interpreted globally across donor mods or dates.

## Required namespaces

Use `project` for the 93 authoring faction IDs, `native` for retained current native slot keys, `pool` for normalized research-record IDs, and `pool_legacy` for retained research keys such as `DLVA-0001` or `roster:...`. A missing namespace is an error, even for an apparently unique token. Native conversion additionally requires the exact `declared_1180_catalogue_v1` source context.

```python
from tools.faction_ids import FactionIds

ids = FactionIds.from_path("config/faction-id-aliases-v1.json")
context = "declared_1180_catalogue_v1"
assert ids.resolve("spain", namespace="native", context=context) == "castile"
assert ids.resolve("spain", namespace="project") == "spain"
assert ids.to_native("spain", context=context) == "dlva_spain_formed"
assert ids.to_native("castile", context=context) == "spain"
```

The same boundary prevents `russia` from confusing Novgorod with formed Russia, and `timurids` from confusing Georgia with the separate Timurid slot. There is no automatic namespace fallback, case folding, display-label parsing, fuzzy resolution or global string replacement. At an explicitly reviewed native serialization boundary, call `to_native`; do not write a new project ID into existing engine fields directly.

## Pool and source identity

Pool IDs are normalized record names, preserving supplied polity/phase qualifiers. Their original research keys remain exact aliases. Pool records occupy a separate namespace and receive no native slot or runtime allocation. This preserves separate dynastic/constitutional phases and overlapping names without quietly merging political entities. The constructor has deterministic source-key suffix handling for a future exact-name collision; no current full source-name collision requires it.

Once admitted, IDs are frozen identifiers. A later presentation edit must not regenerate IDs from a new label. A deliberate ID change needs an explicit alias revision and source review. The source construction tool refuses to overwrite its catalogue. All original actor and pool source records, chronology, review holds and references are retained unchanged inside the catalogue and are tested against the pinned originals.

Donor inheritance is provenance. A generic-looking name, age 35, or absence of an authored `relative` line alone does not establish that an inherited character is a placeholder or historically false. Before an identity correction, join the actual source-mod file, hash, original faction/character and reassignment decision. This naming layer invents none of those joins and changes no personal name or family.

## Adoption and remaining gates

This additive increment introduces only the catalogue, resolver, focused tests and this document. It patches no existing native or naming file and changes no installed mod, save, editor or game process. Existing authoring consumers are not silently switched. Integrator may opt a source consumer into these explicit lookups, verify its exact emitted native keys and then integrate separately.

`python -B tools/faction_ids.py --check-source .` validates this catalogue and its five nominated source pins. The source check is an explicit receiver-admission check, not a global consumer inventory. A changed pinned input requires a new scoped review; it does not authorize refreshing the old contract automatically. Existing display-name guards remain untouched.

The prior Ireland editor transaction showed why internal key changes need full binding coverage. This aliases-first phase avoids replaying it: the old key remains the serialized native key. Actual native-key migration, editor dropdown changes, other source-mod namespace bindings and native observation remain separate work. No claim is made that old saves accept rewritten native IDs.
