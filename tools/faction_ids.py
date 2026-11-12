"""Explicit authoring-ID aliases. No engine mutation, file renaming or fuzzy lookup."""
from pathlib import Path
import hashlib
import json
import re

SCHEMA='dlva-faction-id-aliases/1'
VALID=re.compile(r'[a-z][a-z0-9]*(?:_[a-z0-9]+)*\Z')

class NamespaceRequired(ValueError):pass
class ContextRequired(ValueError):pass

def record_digest(record):
    return hashlib.sha256(json.dumps(record,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

class FactionIds:
    def __init__(self,data):
        if data.get('schema')!=SCHEMA:raise ValueError('Unsupported faction ID schema')
        self.context=data['native_alias_context']
        if not isinstance(self.context,str) or not VALID.fullmatch(self.context):raise ValueError('Invalid native alias context')
        self.project={};self.native={};self.pool={};self.pool_legacy={}
        for row in data['factions']:
            project,native=row['project_id'],row['native_slot_key']
            if not isinstance(project,str) or not VALID.fullmatch(project) or len(project)>96:
                raise ValueError('Invalid standardized faction ID')
            if not isinstance(native,str) or not VALID.fullmatch(native):raise ValueError('Invalid legacy native key')
            if project in self.project or native in self.native:raise ValueError('Duplicate faction ID or native alias')
            if row['source_record']['canonical_id']!=native:raise ValueError('Alias lost its original source identity')
            if record_digest(row['source_record'])!=row['source_record_sha256']:raise ValueError('Original actor metadata changed')
            self.project[project]=native;self.native[native]=project
        for row in data['pool_records']:
            canonical,legacy=row['pool_id'],row['legacy_research_key']
            if not isinstance(canonical,str) or not VALID.fullmatch(canonical) or len(canonical)>96:
                raise ValueError('Invalid standardized pool record ID')
            if canonical in self.pool or legacy in self.pool_legacy:raise ValueError('Duplicate pool record ID or alias')
            if row['source_record']['research_key']!=legacy:raise ValueError('Pool source identity changed')
            if record_digest(row['source_record'])!=row['source_record_sha256']:raise ValueError('Original pool metadata changed')
            if row['native_slot'] is not None:raise ValueError('Naming cannot allocate a native slot')
            self.pool[canonical]=legacy;self.pool_legacy[legacy]=canonical
        if len(self.project)!=data['counts']['factions'] or len(self.pool)!=data['counts']['pool_records']:
            raise ValueError('Incomplete faction naming catalogue')

    @classmethod
    def from_path(cls,path):return cls(json.loads(Path(path).read_bytes()))

    def _context(self,context):
        if context!=self.context:raise ContextRequired('Native aliases require the exact declared source context')

    def resolve(self,value,*,namespace=None,context=None):
        if namespace is None:raise NamespaceRequired('Specify project, native, pool or pool_legacy')
        if not isinstance(value,str):raise ValueError('Identifier must be a string')
        if namespace=='project':
            if value not in self.project:raise KeyError(value)
            return value
        if namespace=='native':
            self._context(context)
            return self.native[value]
        if namespace=='pool':
            if value not in self.pool:raise KeyError(value)
            return value
        if namespace=='pool_legacy':return self.pool_legacy[value]
        raise NamespaceRequired('Unsupported identifier namespace')

    def to_native(self,project_id,*,context=None):
        self._context(context)
        return self.project[project_id]

    def to_legacy_research(self,pool_id):return self.pool[pool_id]

def check_source_pins(data,root):
    """Explicit receiving-source admission check; not a global consumer search."""
    root=Path(root).resolve()
    for row in data['baseline_file_pins']:
        path=(root/row['repository_path']).resolve()
        if not path.is_relative_to(root):raise ValueError('Source path escapes root')
        raw=path.read_bytes()
        if len(raw)!=row['bytes'] or hashlib.sha256(raw).hexdigest()!=row['sha256']:
            raise ValueError('Receiving source differs: '+row['repository_path'])
    return True

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument('--catalogue',type=Path,default=Path(__file__).resolve().parents[1]/'config/faction-id-aliases-v1.json')
    ap.add_argument('--check-source',type=Path)
    args=ap.parse_args();data=json.loads(args.catalogue.read_bytes());ids=FactionIds(data)
    if args.check_source:check_source_pins(data,args.check_source)
    print(json.dumps(dict(status='PASS_SOURCE_ONLY',factions=len(ids.project),pool_records=len(ids.pool),
                          native_alias_context=ids.context,native_or_installed_changes=False),indent=2))
