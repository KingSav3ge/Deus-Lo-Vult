# Deus Lo Vult: Ascendance launcher

A T!DEMARCH Studios revival project. A window that starts DLVA the way `DLVA.bat` does, in the mod's gold Religious War look.

![Play](screenshots/play.png)

## Install

Copy `DLVA_Launcher.exe` and `DLVA_Launcher.exe.config` into the Medieval II Total War folder, next to `M2EX.exe` and
`DLVA.bat`, and double-click it. It needs the .NET Framework 4.5 or later, which Windows 10 and 11 already have.
`DLVA.bat` keeps working.

## What it does

- **Play:** checks that `M2EX.exe` and the mod folder are there and the game isn't already open, then starts
  `M2EX.exe --features.mod=mods/Deus_Lo_Vult_Ascendance_Beta_1180` (DLVA.bat's command) plus the Settings below, through
  the Windows shell. It watches the start for 20 seconds and, if the game closes, shows why from `system.log.txt`.
  The start, clock, settlements and playable realms are read from the mod's `descr_strat.txt`.
- **Settings:** play in a window, skip intro videos, auto-save, detailed game log, keep the last 10 game logs, close the
  launcher once the game runs. They go on M2EX's command line for each start only; no mod file changes. Saved in
  `%APPDATA%\TIDEMARCH\DLVA Launcher\settings.ini`.
- **Saves:** the mod's saves, newest first; open the folder or back them all up into `mods\<mod>\saves_backup\`.
- **Logs and bug report:** the end of the game's last log; **Make bug report** zips the game's log and the 10 copies
  before it, `launcher.log`, the settings, the versions and the newest save onto the Desktop. **Rebuild the map** moves
  `map.rwm` to `map.rwm.bak`.
- **About:** credits and the game and mod folders.

Like DLVA.bat, it copies the previous `system.log.txt` to `logs\DLVA` in the game folder (newest 10 kept);
`launcher.log` is there too. `DLVA_Launcher.exe --launch` starts the game with no window; `--game "<folder>"` picks the
Medieval II folder.

## Build

- Windows: `build_launcher.bat` (uses the C# compiler that ships with the .NET Framework 4; the code is C# 5).
- Linux: `build.sh` (Mono `mcs`).

The exe is not kept in the repository.

## Not yet checked

Built with Mono and tested on Linux with a stand-in `M2EX.exe` and the real `descr_strat.txt` from
`snapshots/20261215`. Not yet run on Windows or with the real game. Whether M2EX takes `--video.windowed=1/0`,
`--video.movies=0`, `--video.intro_movies=0` (AWiTW's launcher passes those two), `--game.auto_save=1/0` and
`"--log.level=* trace"` on its command line is unverified; `--features.mod` is DLVA.bat's own.
