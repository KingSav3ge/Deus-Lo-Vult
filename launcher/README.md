# Deus Lo Vult: Ascendance launcher

A T!DEMARCH Studios revival project. A window that starts DLVA the way `DLVA.bat` does, in the mod's gold Religious War look.

![Play](screenshots/play.png)

![Options](screenshots/options.png)

![AI presets](screenshots/presets.png)

![Logs and bug report](screenshots/logs.png)

## Install

Copy `DLVA_Launcher.exe` and `DLVA_Launcher.exe.config` into the Medieval II Total War folder, next to `M2EX.exe` and
`DLVA.bat`, and double-click it. It needs the .NET Framework 4.5 or later, which Windows 10 and 11 already have.
`DLVA.bat` keeps working.

## What it does

- **Play:** checks that `M2EX.exe` and the mod folder are there and the game isn't already open, then starts
  `M2EX.exe --features.mod=mods/Deus_Lo_Vult_Ascendance_Beta_1180` (DLVA.bat's command) plus the Settings below, through
  the Windows shell. It watches the start for 20 seconds and, if the game closes, shows why from `system.log.txt`.
  The start, clock, settlements and playable realms are read from the mod's `descr_strat.txt`.
  Under the checks it lists what differs from DLVA as it comes (systems off, an AI preset, settings changed), with a
  **Back to DLVA as it comes** button that turns every system on, puts DLVA's own AI files back and resets the settings.
  A failed last start stays in red there until a start goes through.
- **Settings:** play in a window, skip intro videos, auto-save, HDR lighting, bloom, anti-aliasing, detailed game log,
  keep the last 10 game logs, close the launcher once the game runs. HDR, bloom and anti-aliasing On leave the game's own
  setting; Off passes `--video.hdr=0`, `--video.bloom=0` or `--video.antialiasing=0`. They go on M2EX's command line for each start only; no mod file changes. Saved in
  `%APPDATA%\TIDEMARCH\DLVA Launcher\settings.ini`.
- **Saves:** the mod's saves, newest first; open the folder or back them all up into `mods\<mod>\saves_backup\`.
- **Logs and bug report:** the end of the game's last log and a box for the player to write what happened;
  **Make bug report** zips that note, the game's log and the 10 copies before it, `launcher.log`, the settings, the
  versions and the newest save onto the Desktop. The Windows user name and user folder are replaced with `<user>` and
  `<home>` in every text file and the note; the save is left as is. **Rebuild the map** moves
  `map.rwm` to `map.rwm.bak`.
- **Options:** all 57 of DLVA's script systems in `<game>\script\modules`, each with an On/Off switch, in six groups.
  Off moves the module to `<game>\script\dlva_modules_off` and On moves it back. Systems that call into each other switch
  together (turning Technology off also turns off Ventures, Trade and war, and Historical windows); the panel kit, event
  engine and in-game options are always on. Recruitment order, Raze settlement and Avoid growth (marked *) also run in
  other M2EX mods. The nine in-game switches (Ledger > Options) stay in the game. A row of presets at the top sets every
  system at once: Full Ascendance, Living history, Open world, Fast turns and Medieval II classic.
- **AI presets:** campaign AI (DLVA personalities, Gentle rivals, Iron rivals, Age of war, Age of peace, Holy wars, Safe
  realm) and battle AI (DLVA's own, Steady lines, Bold commanders, Stubborn garrisons, M2EX defaults). A preset replaces
  `data\descr_campaign_ai_db_ex.xml` or `data\config_ai_battle.xml`; the mod's own file is kept as `.dlva_own` and comes
  back when DLVA's own is picked. Every preset keeps each realm's own personality and moves it as a play modifier.
  The AI and options presets come from the DLVA TWEX pass (`integration/twex-pass-20261220/`, TWEX 0.8.1; Holy wars retuned with 0.8.2), packed into
  `presets.dat` (a zip built into the exe) by `art-tools/pack_presets.py`. They haven't been played yet. The first 1.1
  presets (Balanced, Expansionist and the rest) and the first Holy wars build are replaced; the launcher still recognises their files, never keeps one
  as `.dlva_own`, and DLVA's own puts the mod's file back. Before installing the TWEX pass, set both AI presets to DLVA's
  own.
- **Credits:** every mod and team DLVA draws on, in a list that scrolls with the mouse wheel, and the game and mod folders.

The window is borderless but keeps a system menu, so Windows shows the DLVA icon (`art/dlva.ico`, 16 to 256 px) on the
taskbar and minimises it from there. Button text shrinks to fit. The Play summary, Reset, bug report note and scrubbing,
graphics switches and failed-start line follow AWiTW's launcher 2.0.

Like DLVA.bat, it copies the previous `system.log.txt` to `logs\DLVA` in the game folder (newest 10 kept);
`launcher.log` is there too. `DLVA_Launcher.exe --launch` starts the game with no window; `--game "<folder>"` picks the
Medieval II folder.

## Build

- Windows: `build_launcher.bat` (uses the C# compiler that ships with the .NET Framework 4; the code is C# 5).
- Linux: `build.sh` (Mono `mcs`).

The exe is not kept in the repository.

## Not yet checked

Built with Mono and tested on Linux with a stand-in `M2EX.exe` and DLVA's real files from `snapshots/20261215`
(campaign facts, switching systems with their links, applying and undoing each kind of preset). Not yet run on Windows or with the real game. Whether M2EX takes `--video.windowed=1/0`,
`--video.movies=0`, `--video.intro_movies=0` (AWiTW's launcher passes those two), `--game.auto_save=1/0`,
`--video.hdr=0`, `--video.bloom=0`, `--video.antialiasing=0` and
`"--log.level=* trace"` on its command line is unverified; `--features.mod` is DLVA.bat's own.
