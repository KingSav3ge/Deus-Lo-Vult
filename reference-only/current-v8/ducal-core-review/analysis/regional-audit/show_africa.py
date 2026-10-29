import json
from pathlib import Path
rs=json.loads((Path(__file__).parent/'catalogue.json').read_text(encoding='utf-8'))
for r in rs:
 if 1800<r.get('city_x',9999)<2570 and r.get('city_y',9999)<900 and not r['region'].startswith('DLVA8_'):
  print(f"{r['region']} | {r['settlement']} | {r.get('city_x')},{r.get('city_y')} | area {r['area']} | {r['owner']}")
