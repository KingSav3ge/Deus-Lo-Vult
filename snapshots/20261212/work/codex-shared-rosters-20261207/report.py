from pathlib import Path
import csv,zipfile,hashlib,collections,re
W=Path(__file__).parent
def grab(n):return list(csv.DictReader((W/n).open(encoding='utf-8-sig',newline='')))
world=grab('WORLD-COVERAGE-SUMMARY.csv')
rows=grab('WESTERN-TEMPLATE.csv')
asset=grab('WORLD-ROLE-CANDIDATES.csv')
md="""# Shared basic roster baseline, DLVA 1180

Read-only MSI verification of recruitment, EDU, English text, art candidates and battle model references. No installed files or repo changed. **No EDU/EDB diff is justified for the first seven western factions:** apparent generic gaps are covered by existing signatures or by faction-appropriate alternatives. Adding the generic entries would duplicate pools and may flatten regional identities. No assumptions of automatic signature-art resolution or campaign recruitability.

| Faction | Civic infantry | Shared spear | Town ranged role |
|---|---|---|---|
| England | Town Militia | Spear Militia | Archer Militia |
| France | Town Militia | Spear Militia | Crossbow Militia |
| Castile | Town Militia, already also owns León signature | Spear Militia | Crossbow Militia |
| Portugal | Town Militia | Spear Militia | Portugal signature Crossbow Militia |
| Aragon | Town Militia | Spear Militia | Aragon signature Crossbow Militia |
| León | León signature Town Militia | Spear Militia | Crossbow Militia |
| Navarre | Town Militia | Spear Militia | Crossbow Militia |

- All seven have defensible body, spear and ranged role slots in EDB. Preserve England's shire bowmen and Levy Spearmen, France's Sergeant Spearmen, Iberian signature bodies and crossbows, and each faction's existing castle/military specialist units. Do not start peasant archers as routine guards; keep these as existing recruitment or siege-event options.
- León's generic Town Militia has EDU ownership but no EDB pool for León. The signature Town Militia has seven applicable pools. Aragon/Portugal signatures have the five same city barracks tiers as ordinary Crossbow Militia. England already has five Archer Militia and four explicit shire bowmen lines; no foreign crossbow grant needed.
- Keep existing faith/tech/event requirements, town tiers, ownership, EDU era fields, armour tiers and recharge/pool caps. An EDB row match is not proof a particular settlement or date passes those requirements; CSVs include exact first conditions. The audit does not assert historical accuracy of arbitrary pre-existing game units or their captions.
- **Asset priority, before new ranged garrison placements or roster expansion:** Crossbow Militia and the Aragon/Portugal aliases share the same 3 model records. Those records call 12 distinct mod-local LOD meshes missing at exact paths and use absent named distant sprites, while the six Iberian/French texture pairs sampled are present. England Archer Militia has its base LOD meshes and its exact card/info, but missing base distant sprite and both upgrade LOD/sprite sets. Verify provenance for exact recovery and then confirm near/far draw in a battle. Do not paper over this by changing unit stats, labels or ownership. A missing mod-local file does not guarantee what M2EX or archives render.
- **Civic first:** England Town Militia base/upgrade model and art paths check out; French and Iberian Town Militia base model refs resolve on sampled exact assignments, with some upgrade sprite gaps. Use the live owned base unit for existing tier-0 garrisons where applicable. For nonwestern placements use owner/local texture/base path filters, then preserve cultures' own silhouettes. Generic Town Militia is not a blanket landmass donor.
- **Worldwide:** Historical role templates should map to regional models; read candidates only as a shortlist, not a grant. Use Italian Militia and Italian Spear Militia where owned; EE Town/EE Spear or specific Baltic/Kartlian types where owned; Greek/Cilician SE Spear and Armenian Militia only in own regions; Middle Eastern or African use the owned ME/Ahdath/Saracen/other local choices, with local visual review. Mesoamerican spear or woodland skirmishers only where existing owner variants fit, not as automatic proper town defenses. Empty matrix cells require further search of locally named units or an explicitly approved regional militia authoring task, not auto-importing a Western unit. Use unit art/model verification first.

## World candidate-family coverage

A count indicates at least one audited EDU-owned candidate in the listed family, not a claim every role is recruitable. Overseas factions outside the 1180 opening are included separately by identity in the CSV.

| Culture | Factions | Civic family | Spear family | Missile family |
|---|---:|---:|---:|---:|
"""
for c in sorted({r['culture'] for r in world}):
 group=[r for r in world if r['culture']==c]
 md+=f"| {c} | {len(group)} | "+' | '.join(str(sum(bool(r[k]) for r in group)) for k in ('civic','spear','missile'))+' |\n'
md+="""
## Evidence files

- WESTERN-TEMPLATE.csv: 35 faction-unit choices including Spanish/English signature exceptions and French/English specialists.
- WORLD-ROLE-CANDIDATES.csv: 574 already-owned regional candidate rows, localized keys, exact/culture cards and info, EDB candidate lines/conditions, and modeldb text/mesh/sprite evidence. Sprite references are audited as named file paths, not a full M2EX resource load test.
- WORLD-COVERAGE-SUMMARY.csv: 187 faction dispositions by role.
- SOURCE-SHA256.json: source fingerprints, including EDU/EDB, factions, modeldb, and English unit localization.
"""
(W/'SHARED-ROSTER-READBACK.md').write_text(md,encoding='utf-8')
z=W/'DLVA-SHARED-ROSTER-READBACK.zip'
files=['SHARED-ROSTER-READBACK.md','WESTERN-TEMPLATE.csv','WORLD-ROLE-CANDIDATES.csv','WORLD-COVERAGE-SUMMARY.csv','SOURCE-SHA256.json']
with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED) as a:
 for x in files:a.write(W/x,x)
with zipfile.ZipFile(z) as a:assert a.testzip() is None
print(z,z.stat().st_size,hashlib.sha256(z.read_bytes()).hexdigest())

