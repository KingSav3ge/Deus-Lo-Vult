# DLVA faction logo style (Ian, 12-05): Battle Balance (DLV BB 4.36)

- No round frame or ring behind the logo.
- Big logo (FACTION_LOGO_<ID>, strat page): a heraldic shield on the left, overlapping a hanging banner on the right.
  The banner hangs from a dark rod with gold finials, shows the faction's arms or a second emblem, and has a pointed (three-point) hem.
  BB art is 70x60. DLVA pages use a 68x76 sprite with the art centred.
- Small logo (SMALL_FACTION_LOGO_<ID>, shared page): the shield alone, 32x32, transparent background.
- Glossy, lit from the top left, a thin metallic rim, and a soft drop shadow. Saturated heraldic colours.
- References: bbstyle/bb/*_big.png (31 BB originals), bbstyle/ref_bb_teutons.png, bbstyle/ref_restyle_khwarezm.png (a circle logo converted).
- Tool: tools/bb_restyle.py converts circle-framed logos (inner shield cut from the ring + a generated banner).
