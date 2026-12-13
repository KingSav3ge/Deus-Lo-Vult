# Tech diffusion: units and buildings for Builds and Units

The tech module (`<game>/script/modules/dlva_tech.nut`, staged in stage-tech) gives a faction a unit by EDU ownership when it learns a tech, and takes retired units away. It only gates units that exist in the live EDU. The rows below have no unit or building yet, so their techs currently do nothing in game (they show `*` in the Technology panel). Ian's call: these go to Builds and Units.

When a unit lands, add its exact EDU type name to the tech's unlock column in `work/claude-wincond-20261203/tech/tech-1180.txt` and rerun `python tools/build_tech.py stage-tech` (or ask this thread). Give the unit to the factions that should eventually get it in the EDU `ownership` line: the module only removes and restores ownership for factions listed there.

## Units

| Tech (year) | Unit wanted | Sphere / who |
|---|---|---|
| tech_stern_post_rudder (1210) | Hulk (heavy cog) | Europe, northern ports |
| tech_counterweight_siege (1190) | Heavy Mangonel (counterweight, MENA) | MENA |
| tech_early_gunpowder (1245) | Early Midfa Gunners | MENA |
| woodland_confederacy_archery (1290) | Recurve / Sinew-Backed Archers | Woodland natives |
| woodland_confederacy_archery (1290) | War Chief Guard | Woodland natives |
| woodland_ambush_tactics (1380) | Woodland Stalkers | Woodland natives |
| meso_chinampa_agro (1190) | Heavy Atlatl Warriors | Mesoamerica |
| meso_bronze_metallurgy (1375) | Bronze Axe Nobles | Mesoamerica |
| andes_vertical_terraces (1190) | Waraka Slingers | Andes (no Andean faction yet) |
| andes_qhapaq_nan (1310) | Bolas Throwers | Andes |
| americas_contact_adaptation (1450) | Native Lancers | All Americas |
| americas_contact_adaptation (1450) | Native Arquebusiers | All Americas |
| americas_contact_adaptation (1450) | Captured Field Cannon | All Americas |

Jaguar and Eagle Warriors exist and are now gated to meso_warrior_orders (1280).

## Buildings

The module can check a building as a gate (`chain:level`) and can create or destroy buildings, but M2EX has no per-faction building availability switch. So a tech building is best gated in the EDB with an event counter or hidden resource the module sets.

| Tech | Building |
|---|---|
| tech_blast_furnace_metallurgy | blast_furnace (smith add-on) |
| woodland_three_sisters | three sisters fields (farm line) |
| woodland_confederacy_archery | palisade council hall |
| meso_chinampa_agro | chinampa (farm line) |
| andes_vertical_terraces | terraces (farm line) |
| andes_qhapaq_nan | qullqa storehouses |
| andes_qhapaq_nan | royal highway (road line) |

## Also open

- The virgin-soil epidemic uses a hidden resource `virgin_soil` on stricken regions. It needs an EDB `hidden_resource` declaration (59 of 64 slots used) and an effect (for example negative population growth and law). Until then the module still kills garrison men and logs the outbreak.
- Andes techs have no faction to own them: Peru and Amazon are DLVA8/DLVA9 rebel placeholders. Inca, Mexica and Haudenosaunee factions are requests for the Factions thread.
