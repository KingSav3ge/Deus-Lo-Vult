from pathlib import Path
import re,sys
g=Path(sys.argv[1]); m=Path(sys.argv[2])
for kind,ext in [('unit_sprites','.spr'),('models_strat','.cas'),('models_strat','.texture')]:
 for p in list((g/'data'/kind).glob('*'+ext))[:1]:
  print(p.name,re.findall(rb'[ -~]{6,}',p.read_bytes())[:70])
