# Alpha 1.0 held two-default-stream updater candidate

This is the Integration item's original transaction core and synthetic refusal
suite, based on exact Alpha09 `2d20676e20f20d507ce82625e42cc7b79613b60a`
/tree `213e8d80dbca9ca111170e2c86c791e9b7d77b31`. It does not yet supply
an executable Windows deployment method. All real CLI modes refuse before input
I/O; the Windows primitive also refuses before decoding a path or handle.
Do not flip the guard as an operational shortcut.

The exact two retained table prefixes each append the reviewed 42-byte atom.
No new selected native, calendar, actor, map, audio, cfg, engine or provider bytes
are selected. No full game copy is needed. Original Source70 default-map
`4b57ca481ec45d143a3f7904b96541f621c60ce1acb4ff1863ddbb54e6603aaa`
would become `cf81d72ae698a8366137dbac8aae9b3481eb37490f2c16b0d2b02a80e2f6f6a9`.
These remain expected maps, not physical/ADS/engine/native qualification.

## What was exercised

The 40 synthetic tests use two tiny, distinct, artificial UTF-16LE prefixes and
in-memory file/journal adapters. They exercise both full preimage checks before
writes, exact append/inverse, observed raw integer metadata, original identities,
ACL/attributes/stream comparison, mixed interruption and short-write DRIFT,
failed evidence/flush operations, no retry, separate inverse authority and
preimage pin checks. Path tests are lexical; they do not prove physical Windows
containment, short names, reparse/hardlink absence, permissions or stream locks.
No actual receipt, protected path or table body is bundled in this component.

```sh
python -I -S -B integration/alpha10-wasteland-update-v1/updater.py describe
python -I -S -B -m unittest discover -s integration/alpha10-wasteland-update-v1 -p test_updater.py -v
```

`dry-run`, `apply`, and `rollback` exit 2 with `REFUSED_BEFORE_INPUT_IO`.
The Python interpreter above is a source-test example, not an established Windows
interpreter choice. Neither Windows nor PowerShell/.NET/Wine was available here.
The original Win32 handle/volume/stream/ACL and bounded disk-journal implementations
are unexecuted review code, not an accepted backend. `FixtureJournal` is only a
durability model. Neither the Windows journal nor its flush/locking behavior was
exercised. No real local-context loader or invocation is released.

## First implementation blocker and later local gates

The first missing release dependency is independent Windows review/fixture
qualification and a reviewed authenticated local-context caller. The included
original handle and journal implementations are held; they must bind approved inputs
and keep both default handles, each named-stream handle and parent/root identities
stable, enumerate streams again, hash every stream, compare original volume/file
IDs and owner/group/DACL/attributes, and enforce fresh disjoint job/protection-root
closure. Default-stream sharing does not lock named streams. Replace/rename may
change identity and cannot implement this method. The SACL is not proved by the
owner/group/DACL obligation; no privilege elevation is proposed.

The five lexical fixture role names are model labels, not authoritative local
protection-role mappings. The actual complete Root-approved local role/fence
inventory, including any prior receipts/inputs, must be bound explicitly.
Full installed before/readback and every protected non-target stream/member remain
separate fresh obligations. Historical seeds or authored maps cannot supply them.
Capacity must include allocation/journal/reserve under the existing fences.
No workaround for a device/tool denial is specified.

After completing that caller and independently reviewing the implementation on disposable Windows
fixtures, Root must nominate exact code/schema/hash, receiver, interpreter and
fresh context, then authorize the update at action time. Both BEFORE targets must
be exact before either write. A STARTED event must already be durable before each
single append; any short/error write stops without a write loop, cleanup, automatic
retry or implicit inverse. Mixed exact pairs remain partial; DRIFT/UNKNOWN refuse
inverse. Separately authorized inverse may only truncate journaled exact AFTER
files by 42 bytes, then verify their BEFORE identities and full protected readback.
Mtime is observed and can change; it is not silently restored.

A byte-pair PASS still needs independent complete AFTER map/streams/protection and
engine/config readback. Three-way source sync, deployment release and native-test
release are distinct. Systems' five human capabilities use one identified save;
reloading its pre-turn state is not proof of persistence of the later turn.
Every native result is NOT_RUN. The installed Alpha05, current game and all saves
and caches were untouched.

Source rollback is non-selection or exact removal of these five additions after
checking their pins. This never rewinds Git or authorizes a runtime rollback.
