# Cycle 15 Factions review · Anatolia and Cilicia

This source review adds 13 previously unreviewed stable IDs. Five current seat owners have enough evidence to retain at the seat. Six seats have a historical candidate for later review, and two have unresolved opening custody. Coverage across the six batches is 93 of 1,618 stable IDs, with 1,525 outside these batches. The counts describe review coverage.

The exact Alpha 1.14 base is `a75606ad37b6bacf5382d691c06d0d5a9691d5fb`, tree `2b2ea2e9473003699ca5ab83058390ebf110feec`. The historical assessment uses the offline design opening of 14 April 1180 Julian. The separate 14 June 1180 reference and the actual Summer 1180 native scene are retained as distinct fields. All conclusions apply to named seats or the noted island regime. Regional boundaries, capitals in the engine and changes to territory remain held.

## Dispositions

| Stable seat | Current Imperial owner and actor | Evidence-only disposition |
| --- | --- | --- |
| 329 Ankara | `rum` · Abi, faction leader with ME Bodyguard | Retain Rûm at the seat after the 1164 incorporation. Historical Konya supplies no authority to move Abi. [TDV Ankara](https://islamansiklopedisi.org.tr/ankara) |
| 331 Kayseri | `rum` · Atilla | Retain Rûm after the 1169 takeover. [TDV Kayseri](https://islamansiklopedisi.org.tr/kayseri) |
| 333 Tarsus | `slave` · Ali, Rûm sub-faction | Hold custody. Mleh took Tarsus in 1172–73, Byzantine possession is reported in 1181 and Roupen's acquisition followed in 1183. The handover date remains unresolved for April 1180. [Der Nersessian](https://www.attalus.org/armenian/KCA2.htm) |
| 335 Silifke | `slave` · Atilla, Rûm sub-faction | Hold custody. Armenian possession is attested by 1190, with a proposed capture around 1188. [Der Nersessian](https://www.attalus.org/armenian/KCA2.htm) |
| 336 Sinop | `slave` · Aybak, Rûm sub-faction | Review Byzantine continuity. Early episodes and the later Trapezuntine and Seljuk phases leave exact opening tenure uncertain. [TDV Sinop](https://islamansiklopedisi.org.tr/sinop) |
| 337 Famagusta | `byzantine_empire` · Davatinos | Retain Byzantine island authority. Town size and local footprint remain uncertain. [Papacostas, pp. 29–31](https://www.academia.edu/26669363/Byzantine_Famagusta) |
| 340 Antalya | `slave` · Baraka, Rûm sub-faction | Review Byzantine continuity, supported indirectly by Rûm's failed attack in 1181. [TDV Antalya](https://islamansiklopedisi.org.tr/antalya) |
| 352 Amasya | `slave` · Baybars, Rûm sub-faction | Review Rûm. The local source credits Kılıç Arslan II with annexation and leaves the precise date open. [TDV Amasya](https://islamansiklopedisi.org.tr/amasya) · [Danishmendid chronology](https://islamansiklopedisi.org.tr/danismendliler) |
| 353 Tokat | `slave` · Baydara, Rûm sub-faction | Review Rûm after the 1175 takeover. A separate Baydara already exists in the Rûm section at Sivas. [TDV Tokat](https://islamansiklopedisi.org.tr/tokat) · [Danishmendid chronology](https://islamansiklopedisi.org.tr/danismendliler) |
| 355 Sivas | `rum` · Baydara | Retain Rûm after the 1175 takeover. The earlier restored Danishmendid authority is a distinct phase. [Danishmendid chronology](https://islamansiklopedisi.org.tr/danismendliler) |
| 358 Konya | `rum` · Ali | Retain Rûm. Historical capital evidence is available, and the engine's capital assignment is outside this review. [TDV Konya](https://islamansiklopedisi.org.tr/konya) · [Manuel's 1176 letter in Howden](https://elfinspell.com/Hoveden31.html) |
| 364 Trebizond | `slave` · Aemilianos, Byzantine sub-faction | Review the Byzantine seat before the distinct 1204 polity. Exact local office and the reach of local autonomy remain uncertain. [TDV Trabzon](https://islamansiklopedisi.org.tr/trabzon) |
| 366 Malatya | `slave` · Cerrah, Rûm sub-faction | Review Rûm after the documented 25 October 1178 takeover, following an earlier phase under a dependent Danishmendid prince. [Danishmendid chronology](https://islamansiklopedisi.org.tr/danismendliler) |

All eight held seats are in the native `slave` owner section (public Independent Sovereignties), have blank crosswalk ownership, and lack a settlement record in Editing. The five retain dispositions have matching ownership in both scenes. The Imperial scene has exactly one actor at each seat marker. The Editing scene has none at these markers. Each Imperial actor and its original army span have separate byte pins in `REVIEW.json`. Creator fields and resident sub-faction tags are recorded as source context. The current actors are game records whose historical identity has not been established.

Roupen's succession at Sis in 1175 supports a distinct Armenian barony with local rivals. The native `cilicia` entry is flagged `spawned_on_event`, has no holdings and is nonplayable in both selectors. The Imperial copy also has `dead_until_resurrected`. No opening startup or port custody follows from the slot declaration. [Smbat, §§86–87](https://www.attalus.org/armenian/css13.htm)

## Actor prerequisites for a later proposal

Tokat and Malatya are the strongest historically dated Rûm seats in the held set. Review Malatya first if receiver simplicity is the tie-breaker. No same-name Cerrah appears in the receiving Rûm section under the checked snapshot. Tokat's two Baydara records must be tracked separately by their existing owner section, site, coordinate and exact bytes. Any selected change still requires the height gate, receiver approval and actor and troop reference closure. Preserve each actor and original unit stack unless separately reviewed. The existing declaration of an active receiving faction establishes source availability only.

As a distinct addendum, Cirta 627 Attab at (2502,861) and Saldae 628 Attiyah at (2478,869) each have a separate same-name actor in the active Almohad section, at Seville 119 (2327,865) and Carteia 851 (2315,882), respectively. The machine review pins all four exact actors and their army spans and rejoins the two Independents spans with the prior Maghreb docket. These IDs are already counted in the prior 80.

One later no-merge option would assign distinct, unused pool names only after checking the actual visible-name provider, typed references, complete receiving identity and native behavior. `Mahbub` and `Majlad` each occur once in the selected Almohad men's name pool and neither appears as a token in either scene. They are unassigned, with visible spelling and engine use still unqualified. The safe default retains all four records in their separate current contexts while decisions are open. The packet makes no binding, name selection, merger or historical identification.

## Replay and inverse

The packet adds three original-authored files under this directory. It bundles no native source bodies. From the exact review base, check and apply the extracted UTF-8 patch with `git apply --check "$patch"` and `git apply "$patch"`, then run `python3 -I -B reports/dlva-cycle15/factions-anatolia-cilicia-v1/verify.py --root .`. The checker reads the exact 13 source paths pinned by the docket. Expected result is `MATCH_SOURCE_ONLY` and 13 rows. Check the inverse with `git apply --reverse --check "$patch"` and use `git apply --reverse "$patch"` in an isolated receiver. Native tests and any source or runtime admission remain pending.
