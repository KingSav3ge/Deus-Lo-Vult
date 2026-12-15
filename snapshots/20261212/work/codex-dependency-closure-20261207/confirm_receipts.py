from pathlib import Path
import sys,json
w=Path(sys.argv[1]); groups=[w,w/'compressed-companions']
receipt=[json.loads((p/'INSTALL-RECEIPT.json').read_text()) for p in groups]; paths=set()
for p,r in zip(groups,receipt):
 plan={x['path'].casefold():x for x in json.loads((p/'COPY-PLAN.json').read_text())}
 journal={x['path'].casefold():x for x in (json.loads(q) for q in (p/'INSTALLED-FILES.jsonl').read_text().splitlines())}
 assert set(plan)==set(journal) and not paths&set(journal) and all(plan[k]['sha256']==v['sha256'] for k,v in journal.items())
 assert r['status']=='installed' and r['files']==len(journal) and r['save_hashes_unchanged'] and r['documents_unchanged']
 paths.update(journal)
r=dict(files=len(paths),folders=sum(r['new_directories'] for r in receipt),bytes=sum(r['bytes'] for r in receipt),runtime_test='not run',deferred_inherited_videos=24,conflicting_exact_path_donors=12,batches=receipt)
(w/'COMBINED-INSTALL-RECEIPT.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in r.items() if k!='batches'}))
