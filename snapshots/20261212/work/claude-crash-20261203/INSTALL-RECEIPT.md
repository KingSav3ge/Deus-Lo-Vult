# Install receipt: M2EX.exe stack reserve

- Time: 2026-12-03 00:15 local, approved by Ian ("approve")
- Process check: no M2EX.exe running (checked by stack_patch.py)
- M2EX.exe sha256 891b2436 -> 659b96f3; SizeOfStackReserve 0x100000 -> 0x1000000 (8 header bytes)
- Backup: backup\M2EX.exe (891b2436)
- Rollback (game closed): python stack_patch.py rollback
- 2026-12-03 08:21 local: script fixes installed (backups in script-fixes\backup) and stack patch rolled back (M2EX.exe back to 891b2436), approved by Ian ("install").
- 2026-12-03 16:22 local: dlva_faiths.nut line 438-439 w->war fix installed (backup script-fixes-2\backup), approved by Ian ("install").
