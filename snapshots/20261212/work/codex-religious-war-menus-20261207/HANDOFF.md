# DLVA Religious War front end

## 2026-12-07 — Codex — nine-faction menu recheck

The latest native screenshot shows the installed Imperial picker with its wheel and arrow hint, the old overlapping crest positions, and England's existing information panel. Its SHA-256 is `fcb6685f29820fe3c5be24c94d31d3f23e6629ad7955a1ab7ab1f492bd522e25`. Steam still matches the four patch preimages. [Installed picker screenshot](<C:/Users/ian_c/Pictures/Screenshots/Screenshot (143).png>)

The revised picker accommodates the 165 playable factions currently in the Imperial roster. At 21 slots per page, all nine community factions fall on page eight when ordered by the installed faction definitions.

| Projected slot | Faction |
| --- | --- |
| 10 | Upemba Communities |
| 11 | Mowachaht of Yuquot |
| 12 | Igbo-Ukwu Communities |
| 13 | Ntusi Communities |
| 14 | Haida Communities |
| 15 | Musqueam Communities |
| 16 | Aztalan Communities |
| 17 | Guayabo Communities |
| 18 | Upper Xingu Communities |

The verification now checks that each of the nine appears in the playable roster with a title, campaign description, strengths, weakness and unit label. It verifies dimensions, bit depth and alpha for all 72 installed crest and banner textures across normal, greyscale, hover and selected states. The four-file layout, texture and rollback checks passed again. The rebuilt layout and selection of these factions still need an in-game trial. [Offline verification](verify.py)

## 2026-12-07 — Codex — scrollable faction picker

**Status** — The revised four-file packet is staged and passed offline verification. This entry supersedes the Imperial picker grid described below.

The Imperial picker uses the controller and 21 reusable faction slots provided by the stock M2EX layout. DLVA places the full-size crests in two rows with room beneath them for navigation. The installed M2EX English strings describe mouse-wheel and arrow paging. The stock layout SHA-256 is `25ec4467b237902a77bdef8d791bc88c7c38a0172c5118f91307ee0159a7ba48`. The current campaign lists 165 playable factions, which fit across eight pages at that capacity. [Current manifest](manifest.json) · [Updated picker preview](faction-picker-preview.jpg)

The native menu-only trial should check both directions with the wheel and arrows, return to page one, then select a faction on the final page and verify its details. The previews illustrate the staged layout. The actual page transitions and selection still need an M2EX witness.

### Handoff from Codex to Claude

> Ian asked for scrolling. The staged front-end packet now uses the stock M2EX faction paging controller with 21 full-size positions. The dense grid has been removed from the candidate. The original install still matches all patch preimages. Test wheel and arrows on the main campaign picker, and confirm a faction near the end of the roster updates the information panel.

## 2026-12-07 — Codex — menu refresh

**Status** — Staged and verified offline. The active Steam install and repository main are at their pre-task state. Native trial approval is pending under the local DLVA launch handoff.

**Baseline** — Steam `mods/Deus_Lo_Vult_Ascendance_Beta_1180`, M2EX SHA-256 `21c5c38ae7933d3fd3de9bdfeaaf7af7904ab3724ce12d8d35eac8f245f79da3`. Local authoritative repository main was `1bce76fa19d85157ad148284a803ee1ee5e90bb1`. The current menu layout on Steam supplies the operative baseline. [Exact input and output hashes](manifest.json)

**Candidate** — The existing book image matches Ian's reference pixel for pixel. Main and New Game get individual bronze-edged buttons with distinct artwork for the primary campaign actions. New Game gets a native heading and loses the duplicate Custom Campaign label and the empty painted slot. The historical-battle action retains its native binding and has no painted slot. Custom Battle uses the same book image. Shared Back and Start artwork matches the new buttons.

The Imperial picker gets darker description, rules and strengths panels. Its first 156 faction controls previously occupied overlapping positions. The candidate arranges them in seven rows and adds controls through the installed maximum of 196. The preview uses the 165 factions listed in the playable block and their installed badges. The existing slot bindings, faction data and scenario rules require no edits.

**Verification** — TGA dimensions, alpha, atlas bounds, state names, layout references, unchanged bindings, nonoverlapping slot geometry, capacity and backdrop pixels passed. A four-file isolated rehearsal tested preimage refusal, apply, byte-for-byte readback and rollback. The live preimages still match. The previews use the staged textures with representative labels and portrait artwork. [Main menu](main-menu-preview.jpg) · [New Game](new-game-preview.jpg) · [Faction picker](faction-picker-preview.jpg)

**Native trial** — After Ian authorizes the Steam trial, apply with `install.py apply` against the pinned preimages. Follow the existing DLVA launch target and capture a menu-only witness for Main, New Game, Imperial picker and Custom Battle conditions. Check button enabled, hover and press artwork, Back navigation, and selection on the last populated crest row. Campaign launch and save loading are outside this trial. Use `install.py rollback` if the front end fails its checks. Rollback restores the three original files and removes the new atlas after verifying the expected installed bytes.

### Handoff from Codex to Claude

> A four-file Religious War front-end patch is staged at `work/codex-religious-war-menus-20261207`, against the exact Steam loadout in `manifest.json`. The main book matched Ian’s reference. The patch adds bronze-edged buttons, cleans up New Game, extends the book to Custom Battle, and replaces the overlapping Imperial picker slots with a 196-slot grid. Offline validation and a byte-exact apply/rollback rehearsal passed. Native rendering and access to the last populated faction row await the menu-only Steam trial. The repository checkout and live files are at their baseline state.
