from pathlib import Path
import csv,re,json,collections,zipfile,hashlib
W=Path(__file__).parent
def rows(p):
 with (W/p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(p,r):
 with (W/p).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,list(r[0]));w.writeheader();w.writerows(r)
M=Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data')
C=json.loads((W/'COUNTS.json').read_text(encoding='utf-8-sig'))
for p,h in C['inputs'].items():assert hashlib.sha256((M/p).read_bytes()).hexdigest()==h,(p,'changed during audit')
sheet=rows('UNIT-ART-TEXT-COVERAGE.csv')
d={r['dictionary']:r for r in sheet}
d['Ghulams']['description']=re.search(r'(?m)^\{Ghulams_descr\}\s*\r?\n([^\r\n]+)',(M/'text/english/export_units.txt').read_text(encoding='utf-16')).group(1)
write('UNIT-ART-TEXT-COVERAGE.csv',sheet)
flags=[r for r in rows('TEXT-AND-IDENTITY-FLAGS.csv') if r['dictionary']!='Ghulams']
write('TEXT-AND-IDENTITY-FLAGS.csv',flags)
unresolved=[r for r in rows('NON-EXACT-ART-SLOTS.csv') if r['state']=='unresolved-local']
sig=[r for r in unresolved if r['dictionary'].startswith('DLVA_Sig_')]
for r in unresolved:r['priority']='known intended runtime base-alias family; callback not verified' if r['dictionary'].startswith('DLVA_Sig_') else 'mod-local exact/culture/generic named candidate absent'
write('UNRESOLVED-PRIORITIES.csv',unresolved)
targets=rows('TARGET-19-DISPOSITIONS.csv')
for row in targets:
 live=d[row['dictionary']]
 row.update(live_title=live['title'],live_description=live['description'],live_short=live['short'],snapshot_EDU='verified basics' if row['stat_pri']==live['primary'] and row['soldier'].split(',')[0].strip()==live['model'] and (row['mount'] or '')==live['mount'] else 'review')
write('TARGET-19-DISPOSITIONS.csv',targets)
C.update(text_flag_rows=len(flags),text_entries_nonempty=sum(bool(x['title'] and x['description'] and x['short']) for x in sheet),unresolved_dictionaries=len({r['dictionary'] for r in unresolved}),signature_runtime_alias_unresolved=len(sig),signature_runtime_alias_dictionaries=len({r['dictionary'] for r in sig}),non_signature_unresolved=len(unresolved)-len(sig),sample_target_EDU_verified=sum(r['snapshot_EDU']=='verified basics' for r in targets),prior_art_receipt_sha_matched=1036,prior_art_receipt_total=1036)
(W/'COUNTS.json').write_text(json.dumps(C,indent=2),encoding='utf-8')
doc=f"""# DLVA 1180 unit cards and descriptors

Read-only scan of the current MSI Steam mod, no live writes or runtime testing. The 187 faction definitions include dormant factions; these counts cover defined ownership, not necessarily playable campaign slots.

| Artwork | Mod-local exact faction | Same-key culture candidate | No searched same-key candidate |
|---|---:|---:|---:|
| Cards | 7,051 | 217 | 70 |
| Info images | 7,026 | 217 | 95 |

- 552 EDU entries, 551 dictionaries, and 19,777 distinct mod-local named TGA slots; no invalid basic TGA headers. All 1,036 art-receipt file hashes match.
- 165 unresolved owner/kind slots across {C['unresolved_dictionaries']} dictionaries include 72 slots across 34 intended signature runtime base aliases. The remaining 93 slots lack mod-local same-key candidates outside that group. Candidate means faction, culture or a searched local generic directory; none proves what the engine actually renders and some slots are dormant.
- 3,880 owner/kind rows have matching SHA-256 art under another dictionary. Byte-identical art means reuse, not a mismatch by itself. No declared signature alias was found among these file duplicates, because the 34 signature aliases use intended non-file bindings and have no own-card candidates here.
- All 552 entries have nonempty title, short and long values in the English source. Ghulams uses valid physical multiline storage. {len(flags)} rows have strict identity/owner/title flags, including conflicting or duplicate English keys for Armenian Cavalry, ME Spear Militia, Armen Gunners and Ruthenian Archers, shared Norse Swordsmen EDU keys, and entries with no expanded ownership. Exact severity is in the CSV; do not treat no EDU owner as proof of no mercenary or scripted availability.

## Action order

1. Replace Teulu as a matching pair. Its Welsh info file is a 432×172 mounted-figures banner, not an image of the live foot swordsman. The card also uses crusader-style markings.
2. Add Monaspa Lancers info art. Three exact known card paths exist and no exact known info file exists. Confirm the live Georgian lancer armour before approving the copy's steel-plate wording.
3. Keep Woodland Stalkers and Heavy Atlatl Warriors distinct in art if their opposing regional identities matter. Their sampled card and info files are byte-identical. The live EDU also shares an Aztec spear-thrower model and javelin/mace weapons. Woodland's forest and long-grass identity has gameplay support; a materially different visual should line up with a model/texture variant.
4. Check Bronze Axe Nobles against its battle mesh before replacing the sampled club-like card: both the title and EDU specify an axe. Secondary visual checks: Sinew-Backed Archers info bow visibility and Abbysini Tribesmen armour consistency.

The 19-target CSV gives exact known paths, source descriptions and one visual disposition each. The visual sheet is representative only, arranged card then info for each unit, four pairs per row in CSV order. The broad joins use case-insensitive Windows art paths and exact source localization keys; no fallback or runtime claims were inferred. TGA checks beyond the sampled images are header-only.

## Source fingerprints (SHA-256)
"""
for p,h in C['inputs'].items():doc+=f'- {p}: {h}\n'
(W/'UNIT-CARD-AUDIT.md').write_text(doc,encoding='utf-8')
files=['UNIT-CARD-AUDIT.md','COUNTS.json','UNIT-ART-TEXT-COVERAGE.csv','NON-EXACT-ART-SLOTS.csv','UNRESOLVED-PRIORITIES.csv','IDENTICAL-CROSS-DICTIONARY-ASSETS.csv','TEXT-AND-IDENTITY-FLAGS.csv','TARGET-19-DISPOSITIONS.csv','TARGET-19-VISUAL-SHEET.png','PRIOR-ART-RECEIPT-READBACK.csv']
zpath=W/'DLVA-UNIT-CARD-AUDIT.zip'
with zipfile.ZipFile(zpath,'w',compression=zipfile.ZIP_DEFLATED) as z:
 for f in files:z.write(W/f,f)
with zipfile.ZipFile(zpath) as z: assert z.testzip() is None and len(z.namelist())==len(files)
print(zpath,zpath.stat().st_size,hashlib.sha256(zpath.read_bytes()).hexdigest(),len(flags),len(sig),C['unresolved_dictionaries'],C['sample_target_EDU_verified'])

