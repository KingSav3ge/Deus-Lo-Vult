# Stuttgart terrain-height console capability

**HOLD_ACCESSOR_UNVERIFIED.** This source review found no documented public Lua terrain-height accessor for the pinned M2EX build. Native observation is `NOT_RUN`. The proposed status check makes zero terrain queries.

Alpha 1.8 base `9651c1003e9d68b7ddf24361561f745c9106657c`, tree `96d63cc5129ad796df9a1180714988b405de31a5`. The [runtime evidence contract](../../../integration/cycle7-height-runtime-evidence-v1/CONTRACT.json) identifies the intended M2EX `1.5.3.0` executable by SHA-256 `891b2436bd3b593c4f46fbb1eaa73b4f8d2130a198c550cb31172232dfc615c0`. No executable readback or runtime test was performed in this review.

## What the public contract establishes

`lua <line>` replies with the identity of the VM used. It runs in the active script VM when one is running and in a scratch VM otherwise. `script_status` reports running VMs, loaded content and registrations. The docs do not define whether that inventory includes all native Lua bindings or tie these commands to the pinned executable digest. [Pinned M2EX console documentation](https://github.com/Pannoniae/rex/blob/57c52539fe6e06a0347fd4daa40e1c0dfacef9f9/docs-site/src/content/docs/game-mechanics/console_commands.mdx#L852-L917)

The public terrain docs describe visual terrain configurations. The two reviewed public source trees, `57c52539fe6e06a0347fd4daa40e1c0dfacef9f9` and the previously cited `7cd24b52abc2c7df58f7e8b1453e7e7aaa930185`, supply no native registration or signature for the required height query. The FAQs describe EOP compatibility in general terms. Exact binding availability and semantics on the pinned build are unresolved. [Pinned terrain documentation](https://github.com/Pannoniae/rex/blob/57c52539fe6e06a0347fd4daa40e1c0dfacef9f9/docs-site/src/content/docs/modders/campaign_terrain.md) · [Pinned FAQ](https://github.com/Pannoniae/rex/blob/57c52539fe6e06a0347fd4daa40e1c0dfacef9f9/docs-site/src/content/docs/gettingstarted/FAQs.mdx#L96-L105) · [Earlier generated console reference](https://github.com/Pannoniae/rex/blob/7cd24b52abc2c7df58f7e8b1453e7e7aaa930185/scripting/m2docs/console_commands.txt)

## Status check for a separately authorized session

In an already running disposable campaign on the independently matched executable, record the executable identity and the exact console response to `script_status`. If the command is unavailable, record the refusal. If there is no active campaign Lua VM, record the context and stop. A scratch VM or an omitted registration leaves campaign accessor availability unresolved. Even a visible name requires a build-matched public read-only contract before invoking it. Keep the height gate held in all of these cases. The probe ends after status collection.

## Six source-pinned sites

These are bottom-origin source coordinates and center word offsets from the [corrected Stuttgart panel](../../../validation/alpha17-cycle8-stuttgart-panel-v2/PANEL.json). Native argument coordinates remain unresolved. The two calibration anchors are invariant across the three candidate estimators. The low anchor contains three distinct source words.

| Site | Logical tile (x, y) | HGT center node (u, v) | HGT byte offset |
| --- | --- | --- | ---: |
| `probe` | (2500, 1085) | (5001, 2171) | 59079896 |
| `flat_low` | (2494, 1090) | (4989, 2181) | 59351888 |
| `flat_high` | (2487, 1080) | (4975, 2161) | 58807752 |
| `held_low` | (2501, 1083) | (5003, 2167) | 58971088 |
| `held_high` | (2493, 1082) | (4987, 2165) | 58916616 |
| `adjacent_negative` | (2501, 1085) | (5003, 2171) | 59079904 |

A measurement payload requires the exact public name and signature, a documented presence check for the active campaign VM, read-only behavior, the coordinate domain and sampling position, and the meaning, units, numeric precision and quantization of the returned value. Capture must preserve the precision actually provided and record its representation and units per the runtime contract. The source HGT word encoding alone supplies none of those API details.

Once that contract is available, use one documented accessor and the same six labeled sites in each authorized `A1 / C / A2` phase. A missing binding stops sampling before the first query. The existing [receiver preflight](../../../integration/cycle8-height-receiver-preflight-v1/README.md) governs build and phase admission.
