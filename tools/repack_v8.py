"""Refresh the one current V8 standalone package and its integrity metadata."""
import json,os,tempfile,zipfile
from pathlib import Path
from verify_v8 import ROOT,payload_files,sha,run

def build_inventory(root=ROOT):
 return {p.relative_to(root).as_posix():{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(payload_files(root)) if p!=root/'PACKAGE-CONTENTS.json'}

def main():
 manifest=json.loads((ROOT/'manifest-standalone.json').read_text());actual={p.relative_to(ROOT/'data').as_posix():sha(p) for p in (ROOT/'data').rglob('*') if p.is_file()}
 if actual!=manifest['active_data_sha256']:raise ValueError('Active data does not match the current manifest. Resolve intended changes or run git lfs pull before packaging.')
 files=build_inventory()
 (ROOT/'PACKAGE-CONTENTS.json').write_text(json.dumps({'files':files,'excludes_self':True,'excludes_downloads_and_git':True},indent=2)+'\n')
 folder=ROOT/'downloads';folder.mkdir(exist_ok=True);archive=folder/'ascendance-geography-factions-v8.zip';fd,path=tempfile.mkstemp(prefix='v8-build-',suffix='.tmp',dir=folder);os.close(fd);temp=Path(path)
 try:
  with zipfile.ZipFile(temp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
   for p in sorted(payload_files()):z.write(p,'ascendance-geography-factions-v8/'+p.relative_to(ROOT).as_posix())
  with zipfile.ZipFile(temp) as z:
   if z.testzip() is not None:raise ValueError('Generated ZIP CRC failure')
  temp.replace(archive);archive.chmod(0o644)
 finally:
  temp.unlink(missing_ok=True)
 digest=sha(archive);archive.with_suffix('.zip.sha256').write_text(digest+'  '+archive.name+'\n');repo=json.loads((ROOT/'repository-manifest.json').read_text());registry=json.loads((ROOT/'historical-registry/faction-registry.json').read_text())
 receipt={'checkpoint':'V8','map_revision':manifest.get('map_revision'),'counts':manifest['counts'],'registry_version':registry['registry_version'],'registry_records':len(registry['records']),'sha256':digest,'bytes':archive.stat().st_size,'payload_files':len(files)+1,'active_data_files':len(actual),'active_data_identical_to_original_V8':repo['active_data_unchanged'],'source_v8_archive_sha256':repo['source_v8_archive_sha256'],'reason_for_new_package_hash':'V8 native data retained; this branch adds the isolated systems-integration kit and documentation. The separately named systems candidate contains native gameplay changes.'}
 archive.with_suffix('.zip.receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');result=run()
 if result['status']!='PASS':raise AssertionError([k for k,v in result['checks'].items() if not v])
 result.update(root='repository_root',standalone_package_sha256=digest);archive.with_suffix('.zip.validation.json').write_text(json.dumps(result,indent=2)+'\n');print('Current standalone V8:',digest,archive.stat().st_size,'bytes')

if __name__=='__main__':
 if (ROOT/'CURRENT-BUILD.json').exists():
  raise SystemExit('Use python tools/package_current.py for the current consolidated tree; V8 repacking requires its pinned historical checkout.')
 main()
