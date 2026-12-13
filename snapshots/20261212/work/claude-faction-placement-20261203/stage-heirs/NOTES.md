# Heir family-tree fix (2026-12-04)
Launch log 16:38 local warned that 5 heirs are not in their family tree. One gets a fix, four are non-kin successors by design.
- jerusalem: Guy of Lusignan married Sibylla at Easter 1180, so he is put in the tree as her husband
  (relative Guy of_Lusignan, Sibylle, Baudouin of_Montferrat). The dead Guillaume of Montferrat record is dropped, so
  Baldwin V shows as Guy's stepson-in-tree. Live strat 781833e0 -> 58b76f3c.
- antioch (Renaud Masoir), cumans (Gzak), norway (Orm Ivarsson), novgorod (Vladimir Svyatoslavich): the real heirs are
  minors or the succession was elective or tribal, so a non-kin adult heir is the designed fallback (same as Shewa).
Install: python tools/install_combined.py stage-heirs stage-heirs-BASE.json   (rollback: --rollback <backup dir>)

HOLD: map thread stage8 (tile crash fix) lands in descr_strat first. Rebuild this stage on the new live strat after it (same 2-line edit); the installer hash guard refuses a stale base anyway.

SUPERSEDED by stage-paradox1 (same heir edit included).
