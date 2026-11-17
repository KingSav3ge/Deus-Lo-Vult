"""Held Alpha 1.0 two-stream transaction candidate. CLI never opens real inputs.

Original standard-library code. Synthetic tests exercise the transaction core;
Windows handle code is source review only and physically disabled before I/O.
"""
import argparse
import copy
import hashlib
import json
import ntpath
import os
import re

BASE = '2d20676e20f20d507ce82625e42cc7b79613b60a'
TREE = '213e8d80dbca9ca111170e2c86c791e9b7d77b31'
PHYSICAL_ENABLED = False
ATOM = '{Wasteland}Wasteland\n'.encode('utf-16-le')
TARGETS = (
    {'path': 'data/text/imperial_campaign_regions_and_settlement_names.txt',
     'before': {'bytes': 488708, 'sha256': '73acc459a574a790c1495e9a11230dedbad598c76b9c20bcb6efc6ba1aa018bd'},
     'after': {'bytes': 488750, 'sha256': '041722ba2f5180ff623d2aa45241bfaddc43f3073bfc8f414d0990356dfbae37'}},
    {'path': 'data/text/english/imperial_campaign_regions_and_settlement_names.txt',
     'before': {'bytes': 488120, 'sha256': 'f4129d4b8a0b01ab1cac2ee5b4e3be327e794ac3241e5e99b9bac33cb6faec0e'},
     'after': {'bytes': 488162, 'sha256': '337ee8d41b944c7f2d7d692107545eb3c22705db0ce3f74a467415f98e253080'}},
)
RAW = ('attributes', 'birthtime_ns', 'bytes', 'dev', 'ino', 'links', 'mtime_ns')
# Mutable mtime/size are recorded, not assumed invariant. Birthtime is invariant.
STABLE = ('attributes', 'birthtime_ns', 'dev', 'ino', 'links', 'acl', 'streams', 'path')


class Refusal(ValueError):
    pass


class Partial(Refusal):
    """Evidence must be retained. No retry or implicit inverse is permitted."""


def need(ok, reason):
    if not ok:
        raise Refusal(reason)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def canon(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def parse(raw):
    need(len(raw) <= 1024 * 1024, 'BOUNDED_JSON')
    def unique(pairs):
        out = {}
        for k, v in pairs:
            need(k not in out, 'DUPLICATE_JSON_KEY')
            out[k] = v
        return out
    def bad(_):
        raise Refusal('NONFINITE_JSON')
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique, parse_constant=bad)


def win_path(value):
    """Lexical prerequisite only; handle ancestry/aliases still need local proof."""
    need(type(value) is str and re.match(r'^[Cc]:\\', value) is not None, 'C_ABSOLUTE_PATH')
    need('/' not in value and len(value) < 248, 'LONG_FORM_STANDARD_PATH')
    parts = value[3:].split('\\')
    need(parts and all(parts), 'EMPTY_COMPONENT')
    for part in parts:
        need(part not in ('.', '..') and not part.endswith((' ', '.')) and
             not any(c in part for c in '<>:"/\\|?*') and
             all(ord(c) >= 32 for c in part) and '~' not in part, 'PATH_COMPONENT')
        stem = part.split('.')[0].rstrip(' .').upper()
        need(stem not in {'CON', 'PRN', 'AUX', 'NUL', 'CONIN$', 'CONOUT$'} and
             re.fullmatch(r'(COM|LPT)[0-9¹²³]', stem) is None, 'DOS_DEVICE_COMPONENT')
    return ntpath.normcase(value)


def contains(parent, child):
    return child == parent or child.startswith(parent + '\\')


def job_scope(job, mod, protected, inputs):
    need(type(protected) is dict and set(protected) ==
         {'steam', 'installed_beta', 'saves', 'cache', 'current_game'}, 'FIVE_PROTECTION_ROLES')
    need(all(type(v) is list and v for v in protected.values()) and
         type(inputs) is list and inputs, 'EXPLICIT_ROOT_CLOSURE')
    j, m = win_path(job), win_path(mod)
    roots = [m] + [win_path(x) for v in protected.values() for x in v] + [win_path(x) for x in inputs]
    need(all(not contains(r, j) and not contains(j, r) for r in roots), 'JOB_ROOT_OVERLAP')
    return j


def observation(value):
    need(type(value) is dict and set(value) == set(RAW) | {'path', 'acl', 'streams'}, 'OBSERVATION_FIELDS')
    for k in RAW:
        need(type(value[k]) is int and value[k] >= 0, 'RAW_INTEGER_' + k)
    attrs = value['attributes']
    need(attrs <= 0xffffffff and attrs & 0x20 and not attrs & (0x1 | 0x10 | 0x200 | 0x400 | 0x800 | 0x1000 | 0x4000), 'REGULAR_WRITABLE_FILE_ATTRIBUTES')
    need(value['links'] == 1 and value['ino'] > 0, 'SINGLE_FILE_ID')
    win_path(value['path'])
    need(type(value['acl']) is str and re.fullmatch('[0-9a-f]{64}', value['acl']) is not None, 'OWNER_GROUP_DACL_PIN')
    streams = value['streams']
    need(type(streams) is dict, 'EXPLICIT_STREAM_MAP')
    for name, p in streams.items():
        need(type(name) is str and re.fullmatch(r':[A-Za-z0-9_. -]+:\$DATA', name) is not None and name != '::$DATA', 'NAMED_STREAM_NAME')
        need(type(p) is dict and set(p) == {'bytes', 'sha256'} and type(p['bytes']) is int and p['bytes'] >= 0 and
             type(p['sha256']) is str and re.fullmatch('[0-9a-f]{64}', p['sha256']) is not None, 'STREAM_PIN')
    need(len({n.casefold() for n in streams}) == len(streams), 'STREAM_CASE_ALIAS')
    return copy.deepcopy(value)


def preserved(before, after):
    observation(before); observation(after)
    need(all(before[k] == after[k] for k in STABLE), 'IDENTITY_ACL_ATTRIBUTE_OR_STREAM_DRIFT')


def pair_state(rows, bodies):
    need(len(rows) == len(bodies) == 2, 'TWO_TARGETS')
    return ['BEFORE' if pin(b) == r['before'] else 'AFTER' if pin(b) == r['after'] else 'DRIFT'
            for r, b in zip(rows, bodies)]


def checked_plan(rows, atom):
    need(type(atom) is bytes and len(atom) == 42 and atom == ATOM, 'EXACT_ATOM')
    need(type(rows) in (tuple, list) and len(rows) == 2 and [r['path'] for r in rows] == [r['path'] for r in TARGETS], 'EXACT_TARGET_ORDER')
    for row in rows:
        need(set(row) == {'path', 'before', 'after'}, 'TARGET_FIELDS')
        for role in ('before', 'after'):
            p = row[role]
            need(set(p) == {'bytes', 'sha256'} and type(p['bytes']) is int and p['bytes'] > 0 and
                 re.fullmatch('[0-9a-f]{64}', p['sha256']) is not None, 'TARGET_PIN')
        need(row['after']['bytes'] == row['before']['bytes'] + 42, 'EXACT_APPEND_SIZE')


class FixtureJournal:
    """Synthetic durable-event model; NOT a production journal or disk receipt."""
    fixture_only = True

    def __init__(self):
        self.events = []
        self.preimages = None

    def prepare(self, value, bodies):
        need(not self.events, 'FRESH_JOURNAL_ONLY')
        self.preimages = list(bodies)
        self.event('PREPARED', value)

    def event(self, kind, value):
        self.events.append({'event': kind, 'value': copy.deepcopy(value)})


def dry_run(handles, rows=TARGETS, atom=ATOM):
    """No journal creation and no writes. Handles must already be locked/approved."""
    checked_plan(rows, atom)
    need(len(handles) == 2, 'TWO_HANDLES')
    snapshots = [observation(h.observe()) for h in handles]
    roots = []
    for s, row in zip(snapshots, rows):
        suffix = '\\' + row['path'].replace('/', '\\')
        need(s['path'].endswith(suffix), 'TARGET_PATH_CASE_OR_ASSOCIATION')
        roots.append(s['path'][:-len(suffix)])
    need(roots[0] == roots[1] and roots[0], 'SAME_APPROVED_MOD_ROOT')
    need(len({(s['dev'], s['ino']) for s in snapshots}) == 2, 'CROSSED_FILE_IDENTITIES')
    bodies = [h.read() for h in handles]
    states = pair_state(rows, bodies)
    need(states == ['BEFORE', 'BEFORE'], 'FORWARD_REQUIRES_BOTH_BEFORE:' + ','.join(states))
    for h, row, b, s in zip(handles, rows, bodies, snapshots):
        need(s['bytes'] == len(b), 'BODY_SIZE_METADATA')
        need(pin(b + atom) == row['after'], 'EXACT_DERIVATION')
        # Refuse concurrent default/ADS/ACL/identity mutation during first read.
        need(h.read() == b and h.observe() == s, 'INPUT_CHANGED_DURING_PREFLIGHT')
    return {'schema': 'dlva-alpha10-two-stream-dry-run/1', 'states': states,
            'targets': copy.deepcopy(list(rows)), 'before_observations': snapshots,
            'writes': 0, 'native_result': 'NOT_RUN'}


def apply(handles, journal, rows=TARGETS, atom=ATOM):
    """Candidate core; both durable preimages + PREPARED precede the first append."""
    need(PHYSICAL_ENABLED or (getattr(journal, 'fixture_only', False) is True and
         all(getattr(h, 'fixture_only', False) is True for h in handles)), 'PHYSICAL_MODE_HELD')
    proof = dry_run(handles, rows, atom)
    bodies = [h.read() for h in handles]
    need(pair_state(rows, bodies) == ['BEFORE', 'BEFORE'], 'RECHECK_BEFORE_JOURNAL')
    journal.prepare(proof, bodies)
    try:
        # Recheck the complete pair after preparing evidence, still before writes.
        for i, h in enumerate(handles):
            need(h.read() == bodies[i] and h.observe() == proof['before_observations'][i], 'PREWRITE_DRIFT')
        for i, (h, row) in enumerate(zip(handles, rows)):
            need(pin(h.read()) == row['before'], 'TARGET_RECHECK')
            preserved(proof['before_observations'][i], h.observe())
            journal.event('STARTED', {'index': i, 'operation': 'APPEND_DEFAULT', 'offset': row['before']['bytes']})
            count = h.append_once(atom)  # exactly one call; a short write never loops
            need(type(count) is int and count == 42, 'SHORT_WRITE_DRIFT')
            h.flush()
            need(pin(h.read()) == row['after'], 'AFTER_BODY_DRIFT')
            preserved(proof['before_observations'][i], h.observe())
            journal.event('COMPLETED', {'index': i, 'after': row['after'], 'observation': h.observe()})
        journal.event('PAIR_AFTER_PENDING_INDEPENDENT_READBACK', {'states': ['AFTER', 'AFTER']})
        return {'status': 'PAIR_AFTER_PENDING_INDEPENDENT_READBACK', 'native_result': 'NOT_RUN'}
    except Exception as exc:
        # Journal failure must not trigger further mutations or mask the failure.
        try:
            journal.event('STOP_PARTIAL_NO_RETRY', {'reason': type(exc).__name__})
        except Exception:
            pass
        raise Partial('STOP_PARTIAL_NO_RETRY') from exc


def rollback(handles, journal, authorization, rows=TARGETS, atom=ATOM):
    """Separately authorized exact inverse. DRIFT anywhere refuses before writes."""
    need(PHYSICAL_ENABLED or (getattr(journal, 'fixture_only', False) is True and
         all(getattr(h, 'fixture_only', False) is True for h in handles)), 'PHYSICAL_ROLLBACK_HELD')
    checked_plan(rows, atom)
    need(type(authorization) is dict and set(authorization) == {'action', 'journal_sha256', 'touched'} and
         authorization['action'] == 'SEPARATE_EXACT_INVERSE' and
         authorization['journal_sha256'] == hashlib.sha256(canon(journal.events)).hexdigest(), 'SEPARATE_INVERSE_AUTHORIZATION')
    touched = authorization['touched']
    need(type(touched) is list and touched and len(set(touched)) == len(touched) and
         all(type(i) is int and i in (0, 1) for i in touched), 'EXPLICIT_TOUCHED_SET')
    need(journal.preimages is not None and len(journal.preimages) == 2, 'ORIGINAL_PREIMAGES')
    starts = {e['value']['index'] for e in journal.events if e['event'] == 'STARTED'}
    need(set(touched) <= starts, 'NOT_JOURNALED_TOUCHED')
    bodies = [h.read() for h in handles]; states = pair_state(rows, bodies)
    need(all(s in ('BEFORE', 'AFTER') for s in states), 'DRIFT_NO_INVERSE')
    need({i for i, s in enumerate(states) if s == 'AFTER'} == set(touched), 'TOUCHED_EXACT_AFTER_SET')
    original = journal.events[0]['value']['before_observations']
    for i, h in enumerate(handles):
        preserved(original[i], h.observe())
        need(pin(journal.preimages[i]) == rows[i]['before'], 'PREIMAGE_PIN')
        if i in touched:
            need(bodies[i] == journal.preimages[i] + atom, 'EXACT_SUFFIX_INVERSE')
    journal.event('INVERSE_PREPARED', {'touched': touched, 'authorization': authorization})
    try:
        for i in touched:
            h = handles[i]
            need(h.read() == bodies[i], 'INVERSE_PREWRITE_DRIFT')
            preserved(original[i], h.observe())
            journal.event('INVERSE_STARTED', {'index': i})
            h.truncate_once(rows[i]['before']['bytes']); h.flush()
            need(pin(h.read()) == rows[i]['before'], 'INVERSE_BODY_DRIFT')
            preserved(original[i], h.observe())
            journal.event('INVERSE_COMPLETED', {'index': i})
        journal.event('PAIR_BEFORE_PENDING_INDEPENDENT_READBACK', {'states': ['BEFORE', 'BEFORE']})
    except Exception as exc:
        raise Partial('INVERSE_STOP_PARTIAL_NO_RETRY') from exc
    return {'status': 'PAIR_BEFORE_PENDING_INDEPENDENT_READBACK', 'native_result': 'NOT_RUN'}


class WindowsIO:
    """Original unqualified Win32 implementation, disabled before all input I/O.

    External authenticated context and separate independent full-map/fence proofs
    remain mandatory. This code requests no privileges and provides no fallbacks.
    """
    def __init__(self):
        need(PHYSICAL_ENABLED, 'WINDOWS_IMPLEMENTATION_HELD_FOR_REVIEW')
        need(os.name == 'nt', 'WINDOWS_ONLY')
        import ctypes as c
        from ctypes import wintypes as w
        self.c, self.w = c, w
        self.k = c.WinDLL('kernel32', use_last_error=True)
        self.a = c.WinDLL('advapi32', use_last_error=True)
        signatures = {
            'CreateFileW': ([w.LPCWSTR,w.DWORD,w.DWORD,c.c_void_p,w.DWORD,w.DWORD,w.HANDLE],w.HANDLE),
            'CloseHandle': ([w.HANDLE],w.BOOL),
            'ReadFile': ([w.HANDLE,c.c_void_p,w.DWORD,c.POINTER(w.DWORD),c.c_void_p],w.BOOL),
            'WriteFile': ([w.HANDLE,c.c_void_p,w.DWORD,c.POINTER(w.DWORD),c.c_void_p],w.BOOL),
            'SetFilePointerEx': ([w.HANDLE,c.c_longlong,c.POINTER(c.c_longlong),w.DWORD],w.BOOL),
            'SetEndOfFile': ([w.HANDLE],w.BOOL), 'FlushFileBuffers': ([w.HANDLE],w.BOOL),
            'GetFileInformationByHandle': ([w.HANDLE,c.c_void_p],w.BOOL),
            'GetFinalPathNameByHandleW': ([w.HANDLE,w.LPWSTR,w.DWORD,w.DWORD],w.DWORD),
            'FindFirstStreamW': ([w.LPCWSTR,c.c_int,c.c_void_p,w.DWORD],w.HANDLE),
            'FindNextStreamW': ([w.HANDLE,c.c_void_p],w.BOOL), 'FindClose': ([w.HANDLE],w.BOOL),
            'GetVolumeInformationW': ([w.LPCWSTR,w.LPWSTR,w.DWORD,c.POINTER(w.DWORD),c.POINTER(w.DWORD),c.POINTER(w.DWORD),w.LPWSTR,w.DWORD],w.BOOL),
            'GetVolumeNameForVolumeMountPointW': ([w.LPCWSTR,w.LPWSTR,w.DWORD],w.BOOL),
            'GetDriveTypeW': ([w.LPCWSTR],w.UINT),
            'GetDiskFreeSpaceExW': ([w.LPCWSTR,c.POINTER(c.c_ulonglong),c.POINTER(c.c_ulonglong),c.POINTER(c.c_ulonglong)],w.BOOL),
            'LocalFree': ([c.c_void_p],c.c_void_p),
        }
        for name,(args,result) in signatures.items():
            fn=getattr(self.k,name);fn.argtypes=args;fn.restype=result
        self.a.GetSecurityInfo.argtypes=[w.HANDLE,w.DWORD,w.DWORD,c.c_void_p,c.c_void_p,c.c_void_p,c.c_void_p,c.POINTER(c.c_void_p)]
        self.a.GetSecurityInfo.restype=w.DWORD
        self.a.GetSecurityDescriptorLength.argtypes=[c.c_void_p];self.a.GetSecurityDescriptorLength.restype=w.DWORD
        class Info(c.Structure):
            _fields_=[('attrs',w.DWORD),('create',w.FILETIME),('access',w.FILETIME),('write',w.FILETIME),('volume',w.DWORD),('high',w.DWORD),('low',w.DWORD),('links',w.DWORD),('id_high',w.DWORD),('id_low',w.DWORD)]
        class Stream(c.Structure):
            _fields_=[('size',c.c_longlong),('name',w.WCHAR*296)]
        self.Info,self.Stream=Info,Stream
        self.handles=[]

    def close(self):
        for h in reversed(self.handles):self.k.CloseHandle(h)
        self.handles=[]

    def open(self,path,write=False,new=False,directory=False):
        # OPEN_REPARSE_POINT never follows a junction at this component.
        flags=0x200000 | (0x2000000 if directory else 0)
        access=0x80000000 | 0x20000 | (0x40000000 if write else 0)
        h=self.k.CreateFileW(path,access,1,None,1 if new else 3,flags,None)
        need(h not in (None,self.c.c_void_p(-1).value), 'WINDOWS_OPEN_REFUSED')
        self.handles.append(h)
        info=self.info(h)
        need(not info['attributes'] & 0x400,'WINDOWS_REPARSE_REFUSED')
        need(bool(info['attributes']&0x10)==directory,'WINDOWS_COMPONENT_TYPE')
        buf=self.c.create_unicode_buffer(32768)
        n=self.k.GetFinalPathNameByHandleW(h,buf,len(buf),0)
        need(0<n<len(buf) and buf.value=='\\\\?\\'+path,'WINDOWS_FINAL_LONG_PATH_CASE_OR_ALIAS')
        return h

    def info(self,h):
        s=self.Info();need(bool(self.k.GetFileInformationByHandle(h,self.c.byref(s))),'WINDOWS_FILE_INFORMATION_REFUSED')
        def ns(t):return (((t.dwHighDateTime<<32)|t.dwLowDateTime)-116444736000000000)*100
        return dict(attributes=int(s.attrs),birthtime_ns=ns(s.create),bytes=(s.high<<32)|s.low,
                    dev=int(s.volume),ino=(s.id_high<<32)|s.id_low,links=int(s.links),mtime_ns=ns(s.write))

    def acl(self,h):
        p=self.c.c_void_p()
        need(self.a.GetSecurityInfo(h,1,7,None,None,None,None,self.c.byref(p))==0,'WINDOWS_OWNER_GROUP_DACL_REFUSED')
        try:
            size=self.a.GetSecurityDescriptorLength(p);need(0<size<=65536,'ACL_BOUND')
            return hashlib.sha256(self.c.string_at(p,size)).hexdigest()
        finally:self.k.LocalFree(p)

    def read(self,h,expected_size):
        need(type(expected_size) is int and 0<=expected_size<=16*1024*1024,'STREAM_READ_BOUND')
        need(bool(self.k.SetFilePointerEx(h,0,None,0)),'SEEK_READ')
        parts=[];remaining=expected_size+1
        while remaining:
            n=min(remaining,65536);buf=self.c.create_string_buffer(n);got=self.w.DWORD()
            need(bool(self.k.ReadFile(h,buf,n,self.c.byref(got),None)),'WINDOWS_READ_REFUSED')
            if not got.value:break
            parts.append(buf.raw[:got.value]);remaining-=got.value
        raw=b''.join(parts);need(len(raw)==expected_size,'STREAM_SIZE_CHANGED')
        return raw

    def streams(self,path):
        s=self.Stream();h=self.k.FindFirstStreamW(path,0,self.c.byref(s),0)
        need(h not in (None,self.c.c_void_p(-1).value),'WINDOWS_STREAM_ENUMERATION_REFUSED')
        result={}
        try:
            while True:
                name=s.name;need(name not in result and s.size>=0 and len(result)<4096,'STREAM_ENUMERATION_INVALID')
                result[name]=int(s.size)
                if not self.k.FindNextStreamW(h,self.c.byref(s)):
                    need(self.c.get_last_error()==38,'STREAM_ENUMERATION_INCOMPLETE');break
        finally:self.k.FindClose(h)
        need('::$DATA' in result,'DEFAULT_STREAM_MISSING')
        return result

    def write_once(self,h,raw):
        need(len(raw)<=1024*1024,'WRITE_BOUND')
        written=self.w.DWORD();buf=self.c.create_string_buffer(raw)
        ok=self.k.WriteFile(h,buf,len(raw),self.c.byref(written),None)
        need(bool(ok),'WINDOWS_WRITE_FAILED_PRESERVE_PARTIAL')
        return int(written.value)

    def flush(self,h):
        need(bool(self.k.FlushFileBuffers(h)),'WINDOWS_FLUSH_FAILED_PRESERVE_PARTIAL')

    def volume(self,expected):
        serial=self.w.DWORD();flags=self.w.DWORD();max_name=self.w.DWORD();fs=self.c.create_unicode_buffer(64);guid=self.c.create_unicode_buffer(64)
        need(self.k.GetDriveTypeW('C:\\')==3,'FIXED_C_VOLUME_REQUIRED')
        need(bool(self.k.GetVolumeInformationW('C:\\',None,0,self.c.byref(serial),self.c.byref(max_name),self.c.byref(flags),fs,len(fs))),'VOLUME_CAPABILITY_READ_REFUSED')
        need(bool(self.k.GetVolumeNameForVolumeMountPointW('C:\\',guid,len(guid))),'VOLUME_GUID_REFUSED')
        need(fs.value=='NTFS' and flags.value&0x40000 and flags.value&8,'NTFS_STREAMS_PERSISTENT_ACLS_REQUIRED')
        need(expected=={'guid':guid.value,'serial':int(serial.value),'filesystem':fs.value,'capability_flags':int(flags.value)},'FRESH_VOLUME_IDENTITY_OR_CAPABILITY_MISMATCH')

    def capacity(self,required):
        need(type(required) is int and required>=1953740,'EXISTING_CAPACITY_FENCE_REQUIRED')
        available=self.c.c_ulonglong()
        need(bool(self.k.GetDiskFreeSpaceExW('C:\\',self.c.byref(available),None,None)) and available.value>=required,'FRESH_CAPACITY_FENCE_REFUSED')
        return available.value


class WindowsDefaultStream:
    fixture_only=False
    def __init__(self,io,path,expected,parent_observations):
        # Constructor's guard precedes examining any supplied object.
        need(PHYSICAL_ENABLED,'WINDOWS_IMPLEMENTATION_HELD_FOR_REVIEW')
        win_path(path);self.io,self.path=io,path;self.parents=[]
        chain=[];parent=ntpath.dirname(path)
        while parent!='C:\\':chain.append(parent);parent=ntpath.dirname(parent)
        need(set(parent_observations)==set(chain)|{'C:\\'},'COMPLETE_PARENT_IDENTITY_MEMBERSHIP')
        for parent in ['C:\\']+list(reversed(chain)):
            h=io.open(parent,directory=True);self.parents.append((parent,h,parent_observations[parent]))
        self.h=io.open(path,write=True);self.expected=observation(expected)
        initial=io.streams(path);need(initial==dict({'::$DATA':expected['bytes']},**{n:p['bytes'] for n,p in expected['streams'].items()}),'EXACT_STREAM_MEMBERSHIP')
        self.named={n:io.open(path+n) for n in expected['streams']}
        need(self.observe()==expected,'EXACT_TARGET_PREIMAGE_METADATA')

    def observe(self):
        for path,h,p in self.parents:
            observed=self.io.info(h)
            need(observed==p and observed['attributes']&0x10 and not observed['attributes']&0x400,'PARENT_IDENTITY_OR_METADATA_DRIFT')
        info=self.io.info(self.h)
        observed=self.io.streams(self.path)
        wanted={'::$DATA':info['bytes'],**{n:p['bytes'] for n,p in self.expected['streams'].items()}}
        need(observed==wanted,'STREAM_MEMBERSHIP_OR_LENGTH_DRIFT')
        streams={n:pin(self.io.read(h,self.expected['streams'][n]['bytes'])) for n,h in self.named.items()}
        return observation(dict(info,path=self.path,acl=self.io.acl(self.h),streams=streams))

    def read(self):return self.io.read(self.h,self.io.info(self.h)['bytes'])
    def append_once(self,raw):
        need(raw==ATOM,'EXACT_ATOM')
        need(bool(self.io.k.SetFilePointerEx(self.h,0,None,2)),'SEEK_APPEND')
        return self.io.write_once(self.h,raw)
    def truncate_once(self,size):
        need(type(size) is int and 0<=size<=1024*1024,'INVERSE_OFFSET_BOUND')
        need(bool(self.io.k.SetFilePointerEx(self.h,size,None,0)),'SEEK_INVERSE')
        need(bool(self.io.k.SetEndOfFile(self.h)),'TRUNCATE_FAILED_PRESERVE_PARTIAL')
    def flush(self):self.io.flush(self.h)


class WindowsJournal:
    """Fresh exclusive bounded preimages + flushed append-only JSONL. Not qualified.

    The reviewed caller must first hold/verify the approved job's complete ancestry,
    prove it disjoint from ALL actual protected/input roots, and supply a fresh
    empty normal job directory. No caller/real CLI is released by this candidate.
    """
    fixture_only=False
    def __init__(self,io,job):
        need(PHYSICAL_ENABLED,'WINDOWS_IMPLEMENTATION_HELD_FOR_REVIEW')
        win_path(job);self.io,self.job=io,job;self.events=[];self.preimages=None;self.used=0
        self.handle=io.open(ntpath.join(job,'journal.jsonl'),write=True,new=True)
    def event(self,kind,value):
        record={'event':kind,'value':copy.deepcopy(value)};raw=canon(record)+b'\n'
        need(self.used+len(raw)<=1024*1024,'JOURNAL_BUDGET_PRESERVE_PARTIAL')
        need(self.io.write_once(self.handle,raw)==len(raw),'JOURNAL_SHORT_WRITE_PRESERVE_PARTIAL')
        self.io.flush(self.handle);self.used+=len(raw);self.events.append(record)
    def prepare(self,value,bodies):
        need(not self.events and len(bodies)==2,'FRESH_JOURNAL_ONLY')
        need([pin(b) for b in bodies]==[r['before'] for r in TARGETS],'EXACT_PRODUCTION_PREIMAGES')
        for i,body in enumerate(bodies):
            h=self.io.open(ntpath.join(self.job,'preimage-'+str(i)+'.bin'),write=True,new=True)
            need(self.io.write_once(h,body)==len(body),'PREIMAGE_SHORT_WRITE')
            self.io.flush(h);need(self.io.read(h,len(body))==body,'DURABLE_PREIMAGE_READBACK')
        self.preimages=list(bodies);self.event('PREPARED',value)


class WindowsInverseJournal:
    """Held recovery wrapper: retain old evidence; write a distinct new journal.

    Input bodies are supplied by the unreleased authenticated read-only local
    context caller. The recorded digest must come from the separate inverse
    authorization, not be accepted from the input being authenticated itself.
    """
    fixture_only=False
    def __init__(self,io,fresh_job,old_events,preimages,authorized_event_sha256):
        need(PHYSICAL_ENABLED,'WINDOWS_IMPLEMENTATION_HELD_FOR_REVIEW')
        need(type(old_events) is list and old_events and len(canon(old_events))<=1024*1024 and
             hashlib.sha256(canon(old_events)).hexdigest()==authorized_event_sha256,'AUTHENTICATED_PRIOR_JOURNAL')
        need(old_events[0]['event']=='PREPARED' and
             old_events[0]['value']['targets']==list(TARGETS),'EXACT_ORIGINAL_TRANSACTION')
        need(type(preimages) is list and len(preimages)==2 and
             all(type(b) is bytes and pin(b)==r['before'] for b,r in zip(preimages,TARGETS)), 'AUTHENTICATED_PRIOR_PREIMAGES')
        self.events=copy.deepcopy(old_events);self.preimages=list(preimages)
        self.output=WindowsJournal(io,fresh_job)
    def event(self,kind,value):
        self.output.event(kind,value)
        self.events.append(copy.deepcopy(self.output.events[-1]))

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['describe', 'dry-run', 'apply', 'rollback'])
    # Deliberately do not accept/parse local receipt/target paths in held modes.
    args = parser.parse_args(argv)
    if args.mode != 'describe':
        print(json.dumps({'status': 'REFUSED_BEFORE_INPUT_IO', 'reason': 'PHYSICAL_CONTEXT_AND_JOURNAL_NOT_RELEASED', 'native_result': 'NOT_RUN'}))
        return 2
    print(json.dumps({'schema': 'dlva-alpha10-updater-candidate/1', 'base': BASE, 'tree': TREE,
                      'physical_enabled': False, 'windows_qualified': False, 'targets': TARGETS,
                      'atom': pin(ATOM), 'native_result': 'NOT_RUN'}, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
