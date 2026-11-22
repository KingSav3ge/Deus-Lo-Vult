# Summer 1180 artwork source sync through 08:01 UTC, 2026-11-22

The art slice of the private authoring branch now matches the exact corresponding
installed files: nine original settlement cards, one original Brittany unit
information card, and `descr_cultures.txt`. No vendor art, save or cache is
part of this change. Original lower-tier European cards fill already-referenced
paths without changing their routes.

The existing descriptor Git blob `c2900758e0cf6cac5e45c83f1001395eb0092fd2`
was byte-identical to the earlier installed reference
`a44550e5876af8bdbb494c21ecf960adbf232767f76fa0dce73d7674af8aee53`.
The three bridge stages, the two European city changes, and the Middle Eastern
large-town change were checked against their installed intermediate pins. The
final file is 21,842 bytes, SHA-256
`63a4e3a1538b1a39d907a0952be3b0eb72ef383cc0690c840ea59f8cef922d84`.
Only card-reference rows 44, 124, 174, 379, 384, 389 and 399 differ. There are
no model or settlement-tier gameplay changes.

This is source parity for these eleven files only. The repository and
installed build are not otherwise asserted identical. Native UI loading and the
launch test have not been run; there is no version bump or release.
