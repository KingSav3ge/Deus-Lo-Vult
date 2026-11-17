# Alpha 0.9 Campaigns — Novgorod chronology preview v1

Status: released-complete for the one offline fixture item; NOT an event implementation or native admission.
Base: e96e82b0108e099df3657edbe6884262c062cf0a
Tree: a49255f28b92663b9fbf606d27cf36aa2b9becbb
Origin ref: codex/alpha08-source-sync-20261117
Proposal target: validation/alpha09-novgorod-chronology-v1/{fixture.json,chronology.py,test_chronology.py,HANDOFF.md} only.
Local claim: the detached Novgorod chronology review namespace only. No repository checkout/branch edits or commits; the original checkout remains unchanged.

The existing pinned Systems fixed-quarter preview is reused unchanged. Opening is 14 April 1180 Julian, adapted index 0. Played turn 1 is [14 April,1 July), 78 days: Mstislav's historical death remains 14 June. Played turn 2 is [1 July,1 October), 92 days: invited Vladimir's historical seating remains 17 August. July/October boundary review points are arithmetic preview observations, not replacement historical days, authenticated native callbacks or implemented triggers. This supersedes the older illness-turn1/death-turn2 adaptation for this fixture only.

Evidence actually read: older-recension Synodal-list transcription, annal 6688, between folio markers 43 and 43 verso:
https://saintsofiavnovg.ru/Первая-летопись-ст-извода-2/
It records death, invitation to Svyatoslav for his son, seating, and Zavid-to-Mikhalko Stepanich posadnik turnover separately. No exact civic day or played turn is assigned. No appointed caretaker, inherited heir, illness date, invitation day or uninterrupted princely authority is invented.
Requested facsimile https://m.bigenc.ru/vault/18fe1418f64aebc14ef364a4bddcee89.pdf could not be read: web 502; executor tunnel 403; zero bytes received. Exact PDF collation remains HELD; the alternate transcription is not represented as PDF inspection. No new full chronicle payload is distributed.

Both campaign scenes and the old June opening reference are pinned, verified and unchanged. Main-scene Novgorod Aleksandr, leader age35 at 2682/1243, EE Bodyguard, remains an engine placeholder: no historical actor or slot binding. No scene, script, calendar config, troops, native assets or current Summer setup changed.

Receiving recipe (source-root is a verified materialization of the exact base, not the stale local checkout):

    PYTHONDONTWRITEBYTECODE=1 python chronology.py --source-root /exact/base/root
    DLVA_REVIEW_ROOT=/exact/base/root PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s . -v

14 offline tests pass: dates/windows/boundaries, wrong epoch/turn/day/order, heir/caretaker/civic conflation, placeholder binding, false execution/PDF claims, event cardinality, missing/tampered inputs, deterministic output and unchanged source bytes. Independently cold-applied transport repeats the same 14-test cohort, not 28 distinct tests. Reverse code-only patch restores an empty disposable receiving tree exactly. No active-source rollback is needed; none was changed.

Limitations: PDF collation, Factions actor/slot review, Systems native callback/delivery, calendar display/origin and save persistence remain unqualified. No Steam/MSI/install/launch/save/cache/push/upload/merge, new game copy or Alpha1.0 qualification. Integration alone may receive this inactive fixture. Wait for Integration; do not start another cycle item.
