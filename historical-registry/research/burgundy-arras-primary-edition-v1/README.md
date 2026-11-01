# Arras, 1435: printed treaty terms and remaining ratification hold

This research successor starts at immutable Arras review
`dbd334d250792cdf4dba6fa96ed160dd4eafc201`. It adds four field-scoped claims from
E. Cosneau's **1889 printed edition** of the treaty, with page-image inspection.
The [BnF catalogue](https://catalogue.bnf.fr/ark:/12148/cb302751986) identifies
the book; the consulted public-domain scan is on
[Internet Archive](https://archive.org/details/bub_gb_4rUfBnQ1AHYC).
Gallica returned 403 and the web PDF reader failed on the Archive redirect;
ordinary HTTPS access to the public Archive PDF succeeded. Those limits remain
in `source-access.json`; no restricted route was bypassed.

The pinned PDF has 206 pages, while Archive metadata reports 207 images.
**PDF page positions are one-based, not BookReader leaf numbers.** Printed
pp.118, 139, 143, 144, 151 correspond to PDF positions 129, 150, 154, 155, 162.
Those five printed page images were visually inspected; OCR was a finding aid.
No original medieval manuscript image was inspected. Full books, OCR bodies and
rendered images remain in scratch; repository receipts preserve their identities.

## Findings for faction identity and relationships

- **Somme reservation, printed p.139:** the edition reads `fors` and reserves
  royal faith/homage, ressort and sovereignty within the specified grant. This
  qualifies the reservation reading; it does not establish a waiver of French
  rights across Burgundy. The earlier October transcription's `sors` is retained
  exactly in the separately pinned packet. Different instruments and witnesses
  prevent claiming that the original manuscript letters were independently settled.
- **Personal homage exemption, articles 28–29, pp.143–144:** the specified
  French-kingdom lands receive Philip's personal privilege. If the French king
  dies first, Philip owes the due obligations to the crown successor; if Philip
  dies first, his heirs owe them to the king. The exemption is neither hereditary
  nor perpetual. Recognition of the king as sovereign lord is expressly compatible
  with the personal exemption and limited to lands within that kingdom.
- **County, duchy and composite remain distinct:** the clauses cannot make the
  imperial County of Burgundy a French fief or give the entire composite one
  overlord. `DLVA-0044`, `DLVA-0057` and `DLVA-0045` retain their existing IDs and
  separately sourced identity context. This packet assigns no owner or territory.
- **Ratification is still a source hold:** Cosneau's introduction and p.151 note 2
  report 10 December 1435 and refer to Olivier de La Marche, volume I, p.210. They
  distinguish the ratified charter from the delegates instrument printed here.
  That referral and the royal instrument have not been inspected in this batch;
  the editorial report cannot certify its exact clauses or close the hold.

Cosneau reports a BnF original, galerie des Chartes 406 / Chartes de Colbert 203.
The earlier `BUR-06` modern edition instead establishes its text from copy B at
ADN and describes a BnF original numbered 203. Shelfmark equivalence has not been
independently established. These editions are not counted as independent
manuscript corroboration. The printed treaty and its editorial notes also remain
different evidence layers, even when they appear on the same page.

The dated personality rationale is historical inference: bargaining can preserve
personal privileges alongside legal obligations. It supplies no measured
temperament, native AI controls or blanket loyal/disloyal persona for every member.
The authoring guard stays pinned at `d0e168ae25cadc385c213a5578f062c117f628c6`;
the identity/guard PR22 head stays at `ea51362ceab224f0817c75e0dd50f7f9aec75adf`.

## Checks and integration boundary

Run from this directory:

```sh
python -B verify.py
python -B -m unittest discover -s . -p test_scope.py -v
```

The verifier checks source/field joins, page locators, legal scope, both succession
branches, source layers and exact bytes of nine independently enumerated protected
inputs. Negative controls exercise hereditary or single-ruler exemption readings,
blanket French allegiance, editorial ratification promoted to a consulted
instrument, double-counted manuscripts, altered quotes and incomplete receipts.
Executed in cloud: **14/14 verifier checks and 8/8 tests pass**. These checks do
not certify historical truth or native behavior.

Only this new research directory changes relative to `dbd334d`. Canonical records,
prior source quotes, AI authoring, labels, slots, native data and holdings remain
unchanged. The observed remote Main is
`c8881a316448547b57436c8ca2e889a7af652ec4`; this older isolated research branch
does not replace Main or update its naming implementation. PR20's `484ee7e` head
and all decoder/provenance pins remain immutable. The independently Windows-closed
provenance successor `d73d8b4a8ce5e741b4c255928d4d27085bb6806f` is a separate
component, **not inherited by this branch**; its relay-attributed receipt is recorded
without claiming a cloud read. Integration and combined qualification belong to
the sole DLVA Development coordinator. Geography → locations → territorial
assignment remains the order. No unpublished campaign candidate is imported and
no dated treaty is an automatic counterfactual emergence or game-event gate.
