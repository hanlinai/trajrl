# Running an SN11 validator (v1)

In v1 the allocation is computed by a deterministic, published derivation and signed once per tempo. Your
validator reproduces it independently from the statement's own line items: it refuses anything it cannot
reproduce and submits what it can.

## Every tick (default 60 s)

1. `GET {TRAJRL_API}/api/subnet/v1/tempo/latest`. The response is capped at 4 MiB.
2. **Verify.**
   - Recompute `sha256(result_json)`. It must equal `digest`.
   - Verify the **raw** sr25519 signature over `trajrl-sn11:tempo:v1:{netuid}:{tempo}:{digest}` against `TRAJRL_MASTER_HOTKEY`.
   - The signer named in the payload is ignored.
3. **Refuse replays.** A tempo lower than the last one applied is never submitted.
4. **Re-derive** (rule `pool-v1`: the miners' emission split in proportion to verified unit-hours).
   `mechanism.derive(strip(result))` must reproduce the following exactly, using integer arithmetic:
   - the emission value
   - the pool price (`prices[].price_uusd` = value × 1000 // total muh)
   - the bonus
   - every hotkey's base, bonus, gross and alloc
   - every coldkey's net and closing balance
   - the recycle amount
   - the u16 vector
5. **Check the rails** (`spec/statement-v1.md`):

   | Rail | Check |
   |---|---|
   | Rule | `rule_version` is `pool-v1` (anything else is refused) |
   | Constitution | Rails equal your pinned rails |
   | Catalog only | Every paid spec is in the catalog and live |
   | Verified only | Only verified supply is paid |
   | No self-payment | Your `TRAJRL_TEAM_KEYS` are never paid |
   | Payout cap | Total payout respects the cap |
   | Ledger continuity | Each opening balance equals the previous tempo's closing balance (fetched and verified when not cached) |

6. **Decide:**
   1. A valid `allocation` (Eleven's, empty in v1) is submitted.
   2. Otherwise the valid baseline `weights` are submitted.
   3. Otherwise the last vector you landed is resubmitted.
   4. Otherwise 100% goes to the owner hotkey.
7. **Map hotkeys to uids on your own metagraph.** Weight held by hotkeys that are no longer registered moves to the owner uid, so the vector is never silently scaled up. The result is renormalised to exactly 65535.
8. **Submit.**
   - A new tempo is submitted at once. The same tempo is resubmitted every `TRAJRL_RESUBMIT_BLOCKS` (150) to stay inside `activity_cutoff`.
   - `ExtrinsicResponse.success` is read explicitly: bittensor 10.x responses are always truthy.
9. **Post a signed heartbeat** to `/api/subnet/v1/validator/heartbeat` every loop, signed with your own hotkey.
   - **What it carries:**
     - the release version (`TRAJRL_VALIDATOR_VERSION` when the image sets it, else the package's);
     - the tempo, digest and source;
     - the failures: rail failures, plus `set_weights:not-landed` when a submission did not land. A rate limit just after a restart is normal.
   - **A failing loop** still posts, with source `error` and `loop:<Exception>`.
   - **Where it shows:** the public roster `GET /api/subnet/v1/validators` lists every permitted validator as `reporting`, `stale` (more than 15 minutes old) or `silent`.

## Published hotkeys

SN11 production, since 2026-11-29 (https://provider.trajrl.com). Pin these from here, never from the provider API:

| | ss58 | |
|---|---|---|
| `TRAJRL_MASTER_HOTKEY` | `5F4xLB3qWEG93R2tvyjMBz968k7REBsE2qphnTnHfHSaH9F6` | signs every statement |
| `TRAJRL_OWNER_HOTKEY` | `5ECzcM7sixWNEeD6RbpeEHW1YcYMFejwHuvDBgQxVSjGyrMS` | the recycle target. It is the chain's `SubnetOwnerHotkey(11)`: check it there yourself |

`/api/subnet/v1/params` serves both too, for a cross-check only: a site that served another key would be refused by
the pin, which is the point of it.

**If the master key is rotated**, the new hotkey is published here first, then the site signs with it. Until a
validator pins the new value, its statements fail the signature check and the validator keeps its last vector
(or recycles 100% to the owner). If `SubnetOwnerHotkey(11)` changes on chain, the owner value here changes with it.

## Configuration

| Env | Default | |
|---|---|---|
| `TRAJRL_WALLET`, `TRAJRL_HOTKEY` | — | bittensor wallet names |
| `TRAJRL_MASTER_HOTKEY` | — | statement signer: pin the published value below |
| `TRAJRL_OWNER_HOTKEY` | — | recycle target: pin the published value below |
| `TRAJRL_API` | `https://provider.trajrl.com` | |
| `TRAJRL_NETUID` / `TRAJRL_NETWORK` | `11` / `finney` | |
| `TRAJRL_TEAM_KEYS` | empty | comma-separated hotkeys/coldkeys that must never be paid |
| `TRAJRL_PINNED_RAILS` | rails v2: `{"version": 2, "bonus_enabled": false, "bonus_budget_ppm": 100000, "bonus_cap_ppm": 200000}` | JSON to override, `off` to disable the constitution check |
| `TRAJRL_POLL_S` | 60 | |
| `TRAJRL_TICK_TIMEOUT_S` | 600 | One loop iteration longer than this exits the process (code 70) so the container restarts it; a chain call can hang with no timeout. `0` turns it off |
| `TRAJRL_RESUBMIT_BLOCKS` | 150 | must stay above `weights_rate_limit` |
| `TRAJRL_STATE_FILE`, `TRAJRL_HEARTBEAT_FILE` | `/var/lib/trajrl/…` | |
| `TRAJRL_DRY_RUN` | off | verify and log only |

## What the validator cannot check

The validator recomputes everything derivable from the statement. It cannot independently verify the following:

- **Service records** (which intervals were verified). They are platform-signed evidence, and their hashes are in the statement's `inputs_digest`.
- **Incidents.**
- **Market source values.**

Penalties and debt only ever reduce payouts. Continuity catches debt being dropped or forgiven between tempos.
