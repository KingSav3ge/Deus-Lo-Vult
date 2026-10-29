from pathlib import Path
import csv
S=Path(__file__).parent.parent/'source-v8/ascendance-geography-factions-v8'
for r in csv.DictReader((S/'HISTORICAL-FACTION-REGISTRY.csv').open(encoding='utf-8-sig')):
 if r['region'] in ['Asia outside core map','South Asia','Central and South Asia','Inner Asia','Oceania','Australia'] or r['record_scope'] not in ['political_entity','composite_framework','multi_polity_aggregate']:
  print(r['id'],r['canonical_name'],r['region'],r['record_scope'])
