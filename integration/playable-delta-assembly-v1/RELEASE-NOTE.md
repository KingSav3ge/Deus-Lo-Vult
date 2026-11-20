# Seven-file playable delta · source review

The baseline is the isolated Alpha 1.0 snapshot with the Manuel I and
prebattle audio hotfixes. The source parent is
`37cd4f92b7f3e02a08df99e1912930461307528b`. This branch is prepared for
review ahead of the operator's same-build gameplay test.

- Add one starting infantry company to each of six existing garrisons.
  The standard Factions exporter reproduces the exact installed Manuel
  predecessor, and the Campaigns recipe adds the six companies to it.
- Remove two duplicate guild training triggers. Their retained companion
  triggers still award credit.
- Lower one Yonne HGT word from encoded code 5 to code 4. The isolated
  cold compile included the exact edited word. Visual terrain and region
  ownership are outside this change.
- Add four Byzantine selector textures. The separate isolated trial
  observed the normal and selected crest and restored the original blank
  slot with exact rollback.

Use the original FE48 ZIP and exact MSI names-check result listed in
[`ACCEPTANCE.json`](ACCEPTANCE.json). In the stopped isolated receiver,
keep caches and saves outside the snapshot and run `snapshot`, `stage`,
then `verify` using the commands in [the run sheet](README.md). The
names pool and prebattle audio stay in the baseline. For rollback, verify
the seven staged postimages, restore the three saved originals and remove
the four exact additions. Leave the shared installation untouched during
review.

Final promotion awaits the exact overlay's fresh campaign, save, end-turn
and reload test. Release numbering remains with the maintainer.
