# Consolidated English faction names

This is the complete versioned naming profile for all **93 current editor
entries**, **526 current pool records** and **364 latest campaign actor
references**. It replaces inconsistent presentation with one English convention;
it creates no new native slots and merges no historical entities.

Use **basic English name - full English title or description**. Examples are
`England - Kingdom of England`, `Burgundy - Duchy of Burgundy` and
`Byzantium - Byzantine Empire`. Complete names such as `Holy Roman Empire`,
`Papal States`, `Teutonic Order` and `Kalmar Union` appear once. The technical
independent-force category likewise remains a complete category name.

No preferred human label has a DLVA prefix. Technical IDs and all source names
remain unchanged. Familiar English place forms are consistent across the tables,
while names such as Purépecha, Taíno, Zenú and Māori retain their diacritics.
English titles are presentation translations or descriptions, not a blanket
claim of attested official wording or eligibility in every year.

## Tables

|File|Contents|
|---|---|
|`NAME-CATALOGUE.csv` / `.json`|One searchable catalogue of983 naming references, identified by editor/pool/campaign domain. These are not983 playable factions.|
|`EDITOR-93.csv` / `EDITOR-NAMES.json`|All93 technical editor IDs, preferred labels, previous labels and review context.62 display labels change;31 retain their display.|
|`POOL-526.csv` / `POOL-NAMES.json`|All526 source keys, preferred names, original names, inherited date bounds, scope and review qualifications.|
|`CAMPAIGN-ACTORS-364.csv` / `.json`|All364 latest actor IDs, their pool links and original proposed years.|
|`ALIASES.csv`|4,429 source, former-display and preferred search aliases. An alias is not proof that two entities are identical.|
|`SHARED-NAMES.json`|365 shared-label groups with their distinct source references retained.|
|`DATED-NAMES.json`|All17 directly accessible Italian dated naming decisions and19 source metadata entries, with original qualifications intact.|
|`V2-EXTENSIONS.json`|Chalco, Coyoacan and Xochimilco references missing from the older361-actor crosswalk. They are retained as research references, not silently allocated slots or replacement pool IDs.|

The current pool's526 IDs and source metadata are preserved exactly. The latest
364 campaign IDs include three references beyond its older361-actor crosswalk;
that difference is explicit. No count is presented as a native faction limit.
The original51keep/21duplicate/21defer review is not replaced by this naming pass.

## Historical distinctions retained

Burgundy's Duchy, Free County and composite State retain separate IDs and labels.
The two Sicilian kingdom scopes can share display text while keeping distinct
source records and qualifications. Kingdom, crown, constituent territory,
community, coalition and governing-phase records remain different kinds of
identity. Important duchies are not pruned because they have an overlord.

The current1180 native `milan` slot retains its Lombard League presentation
context, now with the full description `League of Lombard Communes`. The pool's
Commune, Lordship, Duchy and Ambrosian Republic of Milan remain separate. The
researched dated snapshots are explicit alternatives and do not annex league
members to Milan or automatically bind the slot to another entity.

Likewise `timurids` still labels Georgia, `russia` still labels Novgorod and the
formed Timurid/Russian slots retain their own names. No translation is inferred
from the literal technical ID when the known actor meaning differs.

Communities with uncertain centralized institutions retain community descriptions
rather than invented royal titles. Existing identity/date holds remain visible
in the full JSON and source records. Every name has
`valid_for_all_bookmarks=false`; no default label is a universal dated selector.

The17 Italian rows preserve early Sicilian/Apulian distinctions, Milan's changing
institutions and qualified early Genoese city labels. The source's1378
co-lordship/succession discrepancy and1415 recognition limits remain. No automatic
event, ruler, army, territory or profile assignment is created.

The selected years remain1066,1096,1185,1220,1280,1337,1378,1415,1444, with exact
dates unresolved. Original1428 research remains separately labelled in its source
metadata; it is never relabelled1415. The1180 summer editor fixture remains a
different context. Ireland and Suidinum ownership holds are unaffected.

## Exact native and roster staging

`staged-files/` contains byte-preserving proposed replacements for the two native
localization texts, their two runtime English mirrors and three roster CSVs.
Native primary values contain only the full title/description; the ST short values
contain the basic name. This avoids composing the basic prefix twice. An editor
that displays immutable technical IDs can still show those IDs; none are renamed.

Each staged file has an exact inverse to the selected source: localization keys,
other text, source aliases, roster IDs, non-display fields, UTF-16LE BOMs and CSV
BOM/CRLF bytes survive. The profile's local attributes preserve these bytes under
Git. The full before/after hash and old-value contract is in
`ACTIVATION-CONTRACT.json`.

This directory is an additive naming profile. It does not replace the active
legacy `config/faction-display-names.json` or weaken its frozen exact-name guard.
The sole integrator can use the staged replacements in a coordinated successor
with a matching naming contract and current-build receipts. Activation must retain
the source/date/identity protections demonstrated here. No live native tree,
active candidate, profile, scenario, geography, shared library or deployment was
modified by this author.

## Source and validation

Source pin: `0fb3d0a5c06e45babf970cca3dd37efda298ad5f`.
`SOURCE-RECEIPT.json` records32 named Git and existing Research inputs. The new
catalogue was built from these accessible bytes, not by reconstructing the old
held cloud patches. Their transfer holds remain unchanged. No global consumer
inventory was performed.

The task handoff provides11 corpus checks,11 semantic/adversarial regressions,
the exact patch, application replay and file hashes. Validation covers complete
coverage, alias retention, source metadata equality, dated holds, native prefix
format, encoding and exact value-only reversal. It is not a new historical audit,
editor observation or native gameplay test.
