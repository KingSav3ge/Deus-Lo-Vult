# Medallion screens and the Catholic Papacy

## 2026-12-07 UTC — Codex — Medallion panels

**Status** — Installed and checked offline. An in-campaign witness is pending.

**Source** — The installed Steam/M2EX script tree is the source for this packet. Repository main at the start was `1bce76fa19d85157ad148284a803ee1ee5e90bb1`. The panel scripts live outside that checkout. The exact installed preimages, postimages, and engine hash are in [the current install receipt](APPLY-20261207T020727368827Z.json).

**Changed** — Faiths, Victories, Technology, Realm, and Culture share a labelled launcher, clearer panel headers and cards, and wheel and page controls for long lists. Technology has an era list and a persistent details pane. Chronicle entries wrap and scroll. Culture provides access to pending decisions and peace offers further down their lists.

On Catholic **Your Faith**, the Pope’s name, excommunication status, and election state come from the current campaign. **Locate Pope** centres the map on the current Pope when the record has a map character. **The Papacy** shows the live College of Cardinals and indicates your faction’s members and eligible candidates during an election. **Open College of Cardinals** invokes the native interface through the Faction Overview button. Papal election notices remain the place to cast a vote. The Catholic page now uses native communion status in place of the scripted favour-and-gifts card used by other faiths.

**Checks** — All seven installed hashes matched the staged versions. The repository’s Quirrel lint found zero problems in all seven scripts. Six campaign modules compiled in a standard Squirrel VM, with the engine-specific raw-delete spelling normalised for that check. The mocked checks exercised Catholic and Sunni navigation, native College opening and delayed overview, the Pope’s map location, a vacant See, excommunication, the election state, native Crusade targets, isolated scrolling, and narrow-screen control bounds.

**Launcher fix** — In the follow-up campaign launch, M2EX rejected the `delete` operator in the shared kit before the five launchers could register. Both affected scripts now use M2EX’s `$rawdelete` form. The offline checks now guard against the unsupported operator and passed again on the corrected install. The [engine log excerpt](launcher-regression.log) records the original failure.

**In-game verification** — Ian stopped desktop control. The corrected install still needs a campaign restart and an in-game check. Open a Catholic faction, then select Faiths → The Papacy. Check the Pope’s name and native roster, open the native College, and try Locate Pope with a current map character. Open the other four panels and check scrolling and text at the game resolution. Check the native election notice when an election next occurs.

**Rollback** — Close M2EX. Run the following from this packet directory. It checks all seven after-hashes before restoring the original bytes from `baseline/`.

```powershell
& 'C:\Users\ian_c\Documents\DLVA\DLVA-Python31317\python.exe' -B install.py --rollback APPLY-20261207T020727368827Z.json
```

### Handoff from Codex to Claude

> The five Medallion screens and Catholic Papacy are installed from this packet. Use the current APPLY receipt to identify the exact files. M2EX rejected the first refresh’s `delete` operator. The corrected files use `$rawdelete` in both layers. Offline compile, lint, mock interactions, and file readback passed on the corrected install. Check the native College shortcut and the five Medallions after restarting the campaign.
