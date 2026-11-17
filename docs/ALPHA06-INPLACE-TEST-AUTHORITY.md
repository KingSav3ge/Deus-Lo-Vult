# Current test-update authority

Ian clarified on 17 November 2026 that integrated updates can be applied directly
to the existing installed local test version, avoiding extra mod copies and new
local checkouts. This supersedes only the earlier blanket requirement to keep
installed Alpha 0.5 mod bytes unchanged for future approved updates.

Integration provides one verified changed-file contract; the sole MSI operator
checks exact before pins and applies it to the existing test folder after normal
game exit. Do not interrupt the current game, touch its saves, delete its map
cache, rename the Steam folder, change the engine or guess a receiving path.
The old Systems protocol is retained as a dated v1 artifact; this current note
controls its installation-preservation wording. Other QA/protection obligations
and the same-build half-point cadence still apply. No update or launch is
authorized by this source-only review artifact itself.
