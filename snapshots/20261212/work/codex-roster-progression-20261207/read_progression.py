exec((O_placeholder:=__import__('pathlib').Path(__file__).parent.parent/'codex-full-rosters-20261207'/'full_roster.py').read_text().split('\nwith_open=')[0].replace('assert len(active)==len(set(active))==156 and set(active)<=set(F)','assert len(active)==len(set(active)) and set(active)<=set(F); print(len(active), list(set(active)-set(F)))'))
def render(f,u):
 pool=[r for r in eligible_pools(f) if r[2]==u]
 return "|".join('/'.join(r[1])+':'+str(r[0]+1) for r in pool[:9])
def alias(f,u):
 donor=u.split(' ',2)[-1]
 return donor if donor in U else ''
def shortasset(x):return x or 'OK'
for f in active:
 for u,k in U.items():
  if not u.startswith('DLVA '+f+' '):continue
  donor=alias(f,u)
  print(f,u,canon_unit(u),roles(u),cost(u),render(f,u),render(f,donor) if donor else '',shortasset(assets(f,u)),sep=' | ')
print('--- Meso candidates ---')
for f in ['mixtec','tututepec','zapotecs','culhuacan','cholula','alania','perm','mordvins']:
 for u in ['Americas Spear Warriors','Aztec Spearmen','Aztec Spear Throwers','Heavy Atlatl Warriors','Native Warriors','Woodsmen','Kartlian Spearmen','Georgian Mercenaries','Baltic Spearmen']:
  if own(f,u):print(f,u,render(f,u),shortasset(assets(f,u)),sep=' | ')
print('--- hashes ---')
print({p:sha(b) for p,b in inputs.items()})

