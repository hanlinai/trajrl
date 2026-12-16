# TrajRL Incentive Mechanism

Date: 2026-12-17. Status: draft for team review. It replaces the 2026-12-09 version (`pool-v2`, never deployed);
what changed and why is in [History](#12-history). Each rule is marked **Live** (deployed), **Decided** (approved,
being built), **Planned** or **(proposal)**. Amounts in examples are illustrative unless stated as deployed.

Normative sources: the allocation statement and its derivation are `spec/statement-v1.md` and
`trajrl_validator/mechanism.py` here, bit-identical with `src/lib/mechanism/derive.ts` in trajrl-provider and pinned
by `spec/vectors`. Until a validator release implements `pool-v3`, the Live rule is `pool-v1`. Where this document
and those differ, they win.

## In one paragraph

Self-improving AI is limited less by models than by the loop around them: a place to run untrusted agents, compute to
train and evaluate on, a judge the optimizer cannot reach, and a record anyone can check. SN11 is a Bittensor subnet
that supplies the compute for that loop: confidential CPU sandboxes today, whole GPU machines next. Miners list
machines at their own price; users rent them from the list. Under the decided rule `pool-v3`, **a rented machine
earns 95% of its rent plus a share of a rented pool; an idle machine earns a small, capped idle pay; the rest is
recycled.** Every tempo the provider site computes one allocation statement from verified records and signs it;
every validator re-derives it exactly, checks it against published rails, and only then submits weights.

## For miners and validators

**Today (Live, `pool-v1`):**
- All miner emission goes to CPU sandbox units, split evenly per verified unit-hour.
- GPU machines can be taken over but earn nothing yet.
- Penalties for faults while a user depends on you; debt follows the coldkey. Collateral is 0.
- Validators re-derive every number of the signed statement before submitting weights.

**From a published switch tempo (Decided, `pool-v3`):**
- Miner emission is split into a **CPU pool (10%) and a GPU pool (90%)**.
- **Rented:** you get **95% of what the user pays**, in cash (SN11 alpha or USDT, daily), plus a share of your pool's
  **rented pool** (7.5% of the pool), paid as emission.
- **Idle:** you get **idle pay** of half the reference price per hour: $0.005 per CPU unit-hour; for GPU, only
  8-GPU B300, B200 and H200 machines, each model up to a cap. Above a cap, that tier is shared pro rata.
- Idle pay one pool does not use covers the other pool's shortfall; what neither uses is **recycled**.
- GPU machines **without TDX** are admitted. Users rent GPU machines and sandboxes **from a list at the miner's
  price**; there is no request bidding.
- You may list without a hotkey of your own: machines on a **managed account** earn the same and are paid in USDT.
- The switch is one cut at a tempo boundary, announced at least 7 days ahead. An idle CPU unit's income falls from
  about $0.072 to $0.005 an hour; a rented one earns rent and the rented pool on top.

## 1. Why: self-improving AI needs a loop it can trust

Here, recursive self-improvement means an agent uses the results of its work to improve the code, tools, models and
workflows it will use next. Every such system runs the same cycle:

```text
Execute a task → find a problem → propose a change
       ↑                                  ↓
Keep a verified improvement ← evaluate ← run an experiment
```

| Layer | What the cycle needs | SN11 | Status |
|---|---|---|---|
| **Run** | Isolated places to execute tasks and candidate changes, and the compute they need | Confidential sandboxes; whole GPU machines | Sandboxes live; GPU machines decided |
| **Judge** | Evaluation the agent cannot read or rewrite | Sealed judges whose hidden tests run where the optimizer cannot reach them | Prototype |
| **Prove** | Evidence that connects a claimed improvement to the versions, runs and results behind it | Signed records anyone can recompute | Statements live; the rest prototype |

Leave out Judge or Prove and the cycle optimizes the measurement instead of the goal. We learned this running SN11's
earlier seasons as a scored competition: an empty submission scored 13.5% of the maximum, the gap between the top
entries was smaller than the variation between validators, and near-copies appeared within hours. The hard part was
always faithful feedback, which is why SN11 now supplies infrastructure whose every claim can be checked.

A real loop needs a dozen sandboxes in parallel for repeated runs, and GPU machines to fine-tune, serve or evaluate a
model. Its demand comes in bursts and its mix changes between runs. Capacity has to exist before a burst arrives, so
ready machines earn a little; the money is in being rented, so a rented machine earns much more than an idle one.

## 2. What SN11 supplies

### The catalog

SN11 pays only for catalog classes and specifications, each with a written verification method.

| Class | What the user gets | How SN11 verifies it | Status |
|---|---|---|---|
| **Confidential sandbox** (`tdx.sbx-1`, `-2`, `-4`) | An isolated workspace in an Intel TDX VM: 1, 2 or 4 vCPU at 2 GB a vCPU, runtime image, filesystem, shell, optional agent | Fresh nonce-bound TDX quote, accepted firmware, pinned guest image, sandbox roster, liveness and isolation probes | **Live** |
| **Confidential GPU machine** (`tdx.gpu.<model>x<gpus>`) | A whole machine: all its GPUs passed through into one TDX VM, rented by one user | As the sandbox, plus NVIDIA attestation of each GPU in confidential-computing (CC) mode, or a GPU probe inside the attested VM for cards without CC | Takeover **Live** for CC GPUs, earning 0; earning **Decided** |
| **GPU machine** (`gpu.<model>x<gpus>`) | A whole machine without TDX, rented by one user in an isolated container | Repeated hardware checks run by the platform (below) | **Decided**; checks **Planned** |
| **Sealed judge** | A TDX machine that runs hidden tests and returns a signed score | TDX attestation; seed committed before the run and revealed after | Prototype |

**Confidentiality depends on the machine, and users see which kind they rent:**

- **TDX host, GPU in CC mode** (Hopper, Blackwell with CC enabled): CPU, memory, disk, GPU memory and host–GPU traffic
  are protected. Shown as *fully confidential*.
- **TDX host, GPU without CC**: the host can observe GPU memory and PCIe traffic. Shown as *CPU confidential, GPU not*.
- **No TDX**: the miner controls the host and can see the workload. Shown as *not confidential*.

All three earn under the same rules and the same reference price per model and GPU count.

**GPU checks without TDX (Planned).** Without an attested VM the miner controls the host, so the platform verifies
from outside, repeatedly, and does not trust anything the host reports once: each check collects the hardware facts
with a one-time obfuscated probe, runs a matrix-multiplication challenge whose result the miner cannot precompute,
compares throughput, compute capability and SM count with the model's expected values, and starts a real tenant
container on the machine. GPU UUIDs are unique across live machines, and a host whose identity drifts (new GPUs,
new model, different machine at the address) is verified again from scratch. The exact checks will change as cheats
appear; the list is published with each change.

**GPU models (Decided).** Only the models Ornn prices can be listed: B300, B200, H200, H100 SXM, RTX PRO 6000 and
A100 SXM4. A machine may have any GPU count; only 8-GPU machines of three models get idle pay (section 3).

### The market

**Users rent from a list (Decided).** Each listed machine shows its class, model, GPU count, confidentiality, region
and the miner's price per hour; a user picks one and the rental starts after a fresh verification. CPU sandboxes come
in the platform's sizes (`tdx.sbx-1`, `-2`, `-4`; Live), priced per unit-hour by the miner, at least **$0.01** per
unit-hour (Live since 2026-12-16). GPU machines are rented whole at the miner's price per machine-hour.

**Price guards (Decided).** Prices are free, with two limits that keep listings honest:

- A GPU machine priced above **3× its reference price** earns no emission at all (it can still be rented).
- A GPU machine priced above **1.1× the market's 90th-percentile price** for its specification gets no idle pay.

**Rent (Decided).** The miner gets **95% of every rental payment**; the platform keeps 5%. Rent is paid daily for the
day two days earlier (proposal), in SN11 alpha to the miner's coldkey by default, or in USDT on request; USDT payouts
carry a conversion fee (proposal: 5%), a $5 minimum and a daily cap per account (proposal: $60,000). Paying rent in
alpha means the platform buys alpha with users' dollars every day.

**Managed accounts (Decided).** A miner may list machines without registering a hotkey: its machines are served under
a platform-held **managed hotkey**. The managed hotkey's emission is credited to each account at that tempo's alpha
price, by the same rules as any hotkey, and paid in USDT with the account's rent. Miners with their own hotkey keep
receiving emission on chain, and may move to a managed account (proposal: one way).

### Verify, hand over, keep checking

Nothing reaches a user until it passes its class's verification. The platform keeps probing it while it is in use. A
resource that fails verification earns nothing for that interval; one that fails while a user depends on it is
penalized (section 6). Each delivery carries its verification record, so the user can check the proof.

## 3. How emission is paid: rule `pool-v3`

Rule `pool-v1` (Live since 2026-11-30) splits all miner emission evenly per verified unit-hour. Rule `pool-v3`
(Decided) pays rent for rented time and a small idle pay for ready time, in two pools.

### Reference prices

Each specification has a **reference price** `ref` per hour, set by the operator and signed:

- **CPU:** $0.01 per unit-hour, the platform's floor price. A unit is the reference sandbox (1 vCPU, 2 GB);
  `tdx.sbx-2` counts 2, `tdx.sbx-4` counts 4.
- **GPU:** the number of GPUs × **Ornn's price** per GPU-hour, updated by hand once a month. Ornn's Compute Price
  Index (OCPI) is the volume-weighted mean of realized on-demand rental prices per GPU-hour (data.ornn.com; Source:
  Ornn Data LLC). On 2026-12-08 that was, per GPU: B300 $10.67, B200 $8.69, H200 $6.14, H100 $2.98, RTX PRO 6000
  $1.53, A100 $0.93. Ornn states in its methodology that its affiliates sell GPU compute. Validators do not fetch
  Ornn: the catalog change and each statement name the OCPI date the prices come from.

### The two pools

```text
value     = alpha_budget_rao × alpha_price_uusd / 1e9           the tempo's miner emission in micro-USD
cpu_value = value × 10%                                          rail cpu_share_ppm = 100000
gpu_value = value − cpu_value
```

Each pool is split the same way:

```text
rented_pool = pool_value × 7.5%                                  rail rented_share_ppm = 75000
idle_budget = pool_value − rented_pool
```

### Rented pool

Only rented machines share it. A rented line's weight is its rented time × its reference price (proposal), so an
H100 hour and a B300 hour are comparable and a miner's own price does not change its share. Each pool's rented pool
is paid in full whenever anything in that pool is rented; with nothing rented, it is recycled. Rented pools are not
shared between CPU and GPU.

### Idle pay

An idle, verified, listable resource claims **k × ref** for each idle hour, with **k = 0.5** (rail `idle_k_ppm =
500000`):

- **CPU:** $0.005 per idle unit-hour, for up to **3,000 idle units** (the capacity SN11 keeps ready).
- **GPU:** only **8-GPU machines of B300, B200 and H200** get idle pay, up to a cap of idle GPUs per model
  (proposal: B300 16, B200 8, H200 8, that is two, one and one machines). Other models and GPU counts earn rent and
  the rented pool, but no idle pay.
- A tier above its cap is shared: with a cap of 8 GPUs and 24 idle GPUs, each is paid 8/24 of the rate.
- A machine that fails a price guard, is paused for new rentals or is in maintenance gets no idle pay.

The two idle budgets cover each other before anything is recycled:

1. Each pool pays its idle claims from its own idle budget.
2. If one pool has budget left and the other is short, the leftover covers the shortfall.
3. If both are short, each pays its claims pro rata from its own budget (the 10% / 90% split is each class's floor).
4. What is left after both pools are paid in full is **recycled** to the owner hotkey.

Rent is paid from users' money, never from emission. A rented hour earns `0.95 × price + rented share` against an
idle hour's `0.5 × ref`, so renting pays more whenever the price is above about half the reference price; the CPU
floor price equals its reference price.

**Properties.**
- **Ready capacity is paid a little, rented capacity a lot.** Idle pay at half the reference price keeps machines
  listed; rent at 95% of the miner's own price is where the income is.
- **The operator decides which idle GPUs are worth paying for.** Idle pay is limited to the models SN11 needs most,
  in amounts the emission can cover; everything else earns when users rent it.
- **Emission is not spread over whatever exists.** Idle pay is capped per unit and per tier; the rest is recycled.

### Worked example

Tempo 26813 (2026-12-09): about **$174 an hour** of miner emission, about 2,400 CPU units.

| | CPU pool (10%) | GPU pool (90%) |
|---|---:|---:|
| Pool value | $17.40/h | $156.60/h |
| Rented pool (7.5%) | $1.31/h | $11.75/h |
| Idle budget | $16.10/h | $144.86/h |

Suppose this hour: 100 CPU units are rented at $0.01 and 2,300 are idle; one B300x8 is rented at $60/h, one B300x8
is idle, three B200x8 are idle, and one H100x8 is idle.

| Line | Rent (95%) | Rented pool | Idle pay | Miner total |
|---|---:|---:|---:|---:|
| A rented CPU unit | $0.0095 | $1.31 / 100 = $0.0131 | — | $0.0226 |
| An idle CPU unit | — | — | $0.005 | $0.005 |
| B300x8, rented at $60/h | $57.00 | $11.75 (the only rented GPU) | — | $68.75 |
| B300x8, idle | — | — | 8 × $5.335 = $42.68 | $42.68 |
| Each idle B200x8 (24 idle GPUs, cap 8) | — | — | 8 × $4.345 × 8/24 = $11.59 | $11.59 |
| H100x8, idle | — | — | not an idle-pay model | $0 |

Idle claims: CPU $11.50 (within its $16.10), GPU $77.44 (within its $144.86); both pools are covered, and about
**$72/h is recycled**. Rent comes from users and is not part of the emission.

If the alpha price halved, the idle budgets would fall to $8.05 (CPU) and $72.43 (GPU). Both would then be short of
these claims, so each pool would pay pro rata: CPU at 70%, GPU at 94%. Had only one been short, the other's leftover
would have covered it first.

### Why each rule

| Rule | Why |
|---|---|
| Rent is 95% of the user's price | The miner's income should come from users; the platform's 5% covers payment handling. The same share as Lium. |
| A rented pool of 7.5% | A bonus for being rented, not a second source of income; small enough that rent stays the main reason to list. |
| Rented pool weighted by reference price | A miner cannot raise its share by raising its price. |
| Idle pay at half the reference price | Keeps capacity ready without paying more for idle than for rented hardware. |
| Idle caps per tier, and idle pay only for three GPU models | Emission can pay for a few idle GPU machines, so it goes to the ones SN11 needs; caps stop one model from absorbing it. |
| CPU 10% / GPU 90% | 10% covers idle pay for 3,000 CPU units at today's emission; GPU machines are what self-improvement loops lack. |
| Idle budgets cover each other | Less is recycled while one class is small; each class keeps its floor when both are full. |
| Price guards | A machine priced to never rent should not collect idle pay or emission. |
| Unused emission is recycled | Spreading emission over whatever exists pays more than the market value of the service. |
| Debts follow the coldkey | Reliability must be accountable; a new hotkey does not reset it. |
| Native tempo, recomputable statement | Anyone can recompute the result. |

## 4. How SN11's GPU mechanism compares

| | Lium (SN51) | Targon (SN4) | **SN11** |
|---|---|---|---|
| Idle GPU | Paid a USD rate per model, diluted by per-tier caps | Paid in full, per-model USD budget | **Half the reference price, three models, 8-GPU only, per-model caps** |
| Rented GPU | 95% of rent plus a 7.5% rented pool | Same as idle | **95% of rent plus a 7.5% rented pool, weighted by reference price** |
| How a user gets a GPU | Picks a listed machine | Through Targon's own products | **Picks a listed machine** |
| Isolation | Docker; TDX optional | TargonOS, TDX/SEV and GPU CC required | **TDX or not; shown to users** |
| CPU | None | None | **Confidential sandboxes, their own pool** |
| Weights | One validator; others copy | Validators forward evidence to a closed service | **Every validator re-derives a signed statement** |

Comparison as of 2026-12 source code and public documents.

## 5. The statement, the rails and validators

Every native tempo the provider site computes one **allocation statement** (`spec/statement-v1.md`) and signs it with
the master hotkey (Live). It holds the emission and alpha price, each hotkey's verified supply, penalties, carried
balances, the catalog prices, the rails, the resulting weights, and `inputs_digest`, the hash of the frozen
settlement inputs. Under `pool-v3` it also holds reference prices, each line's idle and rented time, and each tier's
idle count and cap. Validators verify the signature, strip every derived field, **re-derive it from the line items**,
and check the rails.

**Rails (Live, `pool-v1`):**

| Rail | Rule |
|---|---|
| Integrity | Signature, digest, netuid and tempo; every derived number equals the re-derivation; weights sum to 65535. |
| Rule | `rule_version` is one the validator implements (today `pool-v1`). |
| Monotone | The tempo is not older than the last one applied (anti-replay). |
| Constitution | The rails equal the validator's pinned rails (today v2: the inert bonus fields). |
| Catalog only | Supply counts only for live catalog specifications; no duplicate specifications. |
| Verified only | A hotkey with no verified supply receives nothing. |
| Payout cap | Each coldkey's allocation is at most its net; the total is at most the tempo's emission value. |
| No self-payment | Team keys receive nothing. |
| Recycle | The recycle hotkey is the pinned owner hotkey. |
| Continuity | Each coldkey's opening balance equals its previous closing balance; a carried balance cannot be dropped. |

**Added by `pool-v3` (Decided):** the pinned rails gain `cpu_share_ppm` (10%), `rented_share_ppm` (7.5%),
`idle_k_ppm` (0.5), the CPU idle cap, the GPU idle models and caps, and the price-guard multiples; a line's rented
time cannot exceed its verified time; the managed hotkey is pinned and exempt from *No self-payment*, and its
allocation equals the sum of the managed accounts' lines; validators accept both `pool-v1` and `pool-v3` until the
switch tempo.

If a statement fails any rail or is missing, the validator does not submit its weights: it resubmits the last vector
that landed on chain, or, with none, gives all weight to the owner (recycle) hotkey (`trajrl_validator/rails.py`,
`docs/validator.md`). The statement's `allocation` slot, reserved for an agent's allocation that must pass the same
rails, is empty. Weight held by hotkeys no longer registered on the validator's metagraph moves to the owner uid.

**What validators cannot check.** Service records (which intervals were verified, idle or rented), incidents,
rentals and the alpha price are platform-signed evidence. Only their digest is published in the statement; the
inputs themselves are not served today. Validators recompute everything derivable from the statement, not the truth
of its inputs.

## 6. Rules for miners

### Admission and units

- **CPU (Live).** A TDX machine is carved by the platform into its standard sizes after a preflight; every unit of a
  live specification is admitted. One host identity per live machine.
- **GPU.** A GPU machine is one unit of its specification, rented whole. Its GPU ids must be unique across live
  machines (Live). Machines without TDX and the checks they need are Decided / Planned (section 2).
- Units start on probation, which ends 7 days after admission if the unit had no attributable incident.
- Each resource has a persistent id and binding. Splitting a host must not increase contribution or create overlapping
  resources.

| State | Contribution and obligations |
|---|---|
| Requested or provisioning | Nothing until admission and verification pass. |
| Ready (idle) | Idle pay, if its class and tier get it. |
| Serving (rented) | Rent and its share of the rented pool. |
| Faulted | Nothing for unavailable intervals; confirmed user-impacting miner faults add penalties. |
| Suspended | No new assignments; existing service may continue. No idle pay. |
| Draining (approved exit) | Keeps its rent while it drains; no idle pay. |
| Retired | Nothing; withdrawal of any collateral is a separate status. |

### Penalties (Live for CPU; GPU Decided)

If you are responsible for an interruption while a user depends on your resource:

- you earn nothing for the interruption;
- a deduction applies: the unit's hourly value × the downtime × the multiplier, and it can exceed the tempo's gross;
- **hourly value:** the specification's reference price (for CPU, $0.01 × the unit's coefficient);
- the multiplier starts at 2× and doubles per attributable incident within 24 hours, up to 8×. Incidents of one
  machine whose spans overlap are one event; overlapping downtime on one resource is deducted once, at the highest
  multiplier. Disputed and non-attributable incidents are excluded.

Penalties offset contribution per coldkey (whether they also offset rent is open), and any uncovered balance carries
forward:

```text
net     = max(0, gross − current penalties − opening balance)
closing = max(0, opening balance + current penalties − gross)
```

All hotkeys under one coldkey share one account; a managed account is its own account. Adding hotkeys, removing
machines or going offline does not erase the balance; an official coldkey swap carries it over. Ownership is
resolved at service time, so a reused UID does not inherit another miner's debt. Deductions never debit collateral
principal directly.

**Fault evidence and corrections.** An incident starts at evidence-supported unavailability and ends at valid
restoration of the user's environment and data, or at the user's release. An empty replacement is not a restoration.
Platform-caused delays and shared provider or validator failures are not miner faults. Idle downtime stops idle pay
without a user incident. Each deduction is identified by incident, resource, coldkey and source tempo, persisted so
retries do not apply it twice; uncertain attribution stays disputed; late evidence belongs to its source tempo.
Finalized records are corrected by versioned adjustments, not by rewriting history. Re-admission after a fault needs
repair, verification and an observation period.

### Collateral (Live: 0)

**At launch the collateral per unit is 0.** Units activate once verified; penalties are carried as debt against the
coldkey's future contribution. When a non-zero amount is published (in advance, with time to lock it):

```text
required collateral = Σ admitted units × collateral per unit × coefficient
release             = min(max(0, L − F), k × E)
```

for locked alpha `L`, the miner-set floor `F`, the release ratio `k` read from the actual collateral entry, and
emission `E` that triggers release. Collateral is checked per hotkey; a sibling hotkey's funds do not count. Normal
operation requires `L ≥ R` and `F ≥ R` for the current requirement `R`, including approved exit obligations. The
owning coldkey signs collateral additions and floor reductions. If coverage falls short without an approved exit, new
assignments stop and affected contribution stops until it recovers; existing users are protected. Before accepting
funds, each entry's release ratio, locked amounts and a conservative exit runway are disclosed. Amounts for GPU
machines are open.

### Tempo

A tempo is the subnet's native accounting cycle (tempo + 1 = 361 blocks, about 72 minutes; Live). Service is recorded
in timestamped seconds, split at confirmed tempo boundaries; windows include their start and exclude the next
boundary. A unit admitted mid-tempo earns only its verified time. Contribution and penalties are finalized after the
tempo ends; weights are submitted after finalization and take effect with the chain's activation delay.

### Weights

A coldkey's net emission is allocated to its hotkeys in proportion to their gross, including unregistered hotkeys in
the denominator; their share stays unallocated and is recycled. A deregistered hotkey keeps its machines: they stay
listed, finish their rentals and keep earning rent, but earn no emission until the same hotkey registers again or the
miner moves to a managed account. Machines are tied to hotkeys, never to UIDs. Weights are the exact shares floored
to integers summing to 65535, the remainder distributed by largest fractional part, ties by UID. Zero emission sends
every weight to the recycle hotkey.

### Retiring machines

1. Request retirement. The platform stops assigning new users to the machine.
2. Finish existing service. Once cleared, shutting down incurs no penalty.
3. If collateral is locked, lower your floor with your coldkey; eligible collateral unlocks as emission arrives.

Shutdown clearance is not withdrawal: with no emission, unreleased collateral stays locked. Debt stays with the
coldkey.

### Records

The ledger keeps, per tempo and in order: rule and catalog versions; each resource's id, binding, state and verified
idle and rented intervals; rentals and their prices; collateral observations; incidents with responsibility,
multiplier and disputes; each coldkey's and managed account's opening balance, gross, deductions, net and closing
balance; rent payouts; the statement, its input digest, signature and submission. Intervals of one resource cannot
overlap; rented time cannot exceed verified time; a resource or GPU cannot be counted twice. Validators that disagree
on boundaries or the input digest stop and replay.

## 7. Eleven

**Eleven**, an agent, is SN11's steward under a constitution people wrote. Today it builds and reviews SN11's code and
mechanism and runs experiments in SN11's own sandboxes. It does not compute the emission: deterministic code does,
and every validator re-derives it.

| Eleven does | Eleven proposes, people decide | Only people |
|---|---|---|
| Review and test changes, report what users asked for that the catalog cannot supply | New classes and specifications, reference prices, idle caps and models, collateral amounts, penalty parameters, code changes | Hold keys, set the rails, amend the constitution, deploy, pause Eleven |

**Planned.** Eleven may set GPU reference prices and idle caps from market sources and SN11's own rentals, within
published rails, once that has run in shadow mode. People hold every key, including the subnet owner key and the
managed hotkey. Every model call Eleven makes is recorded in a signed trace.

## 8. Confidential computing and trust boundaries

Intel TDX protects a VM's memory and disk from its host. For a sandbox, verification checks a fresh nonce-bound TDX
quote, accepted firmware, the pinned guest image and the running roster; disk keys are released by the owner's own
tool only to accepted measurements. The measured guest has no operator login path.

Limits that users and miners should know:

- **A GPU machine without TDX is not confidential.** The miner controls the host and can see the workload. Users see
  which kind of machine they rent.
- **GPU without CC is not confidential.** On a TDX host, the host can still observe GPU memory and host–GPU traffic.
- **Confidentiality is not uptime.** A miner can stop the machine or cut its network; penalties, not TDX, address that.
- TDX depends on accepted firmware and does not cover every physical attack.
- Traffic relayed by the platform (dashboard, API) is visible to the platform; unrelayed VM memory and disk are not.
- Inference leaves the VM over TLS; model providers see prompts and responses.
- Agents can reach the internet; confidential computing does not stop an agent sending data out.
- The platform controls admission and some evidence collection. A platform signature says who issued a record, not
  that it is true; independent checks are needed for that.

## 9. Risks we are designing against

| Risk | Defence |
|---|---|
| Fake supply on a TDX host: a machine claims GPUs, a model or TDX it lacks | TDX attestation; the GPU probe runs inside the attested VM; NVIDIA attestation for CC cards; nothing earned without verification |
| Fake supply without TDX: a host lies about its GPUs | Repeated outside checks with one-time probes and compute challenges, a real tenant container, identity drift detection; idle pay only for three models and capped |
| The same GPU or machine registered twice | GPU ids and host identity unique across live machines; one machine scores under one hotkey |
| A miner lists at a price nobody pays, to collect idle pay or emission | No idle pay above 1.1× the market's 90th percentile; no emission above 3× the reference price |
| A miner raises its price to raise its emission | The rented pool is weighted by reference price, not the miner's price |
| Paying for idle or unwanted hardware | Idle pay at half the reference price, only for chosen tiers, capped; the rest recycled |
| A wrong reference price | Signed and published; caps bound overpayment; changes are reviewed |
| A miner drops a user mid-rental | Penalty at the reference price with escalating multiplier; debt follows the coldkey |
| A statement is wrong or forged | Signature pinned by validators; full re-derivation; rails; fallback |
| The managed hotkey misallocates what it receives | Its allocation must equal the sum of the managed accounts' lines in the statement; account balances and payouts are recorded |

## 10. What the product shows

- **Users:** the list of machines with class, model, GPU count, confidentiality, region, price and verification
  record; their rentals and bills.
- **Providers:** per machine, its specification, admission status, verified idle and rented hours, rent, idle pay,
  rented-pool share, penalties and probation; per account, gross, deductions, carried balance and payouts.
- **Public:** every statement and its input digest, the catalog with reference prices, idle caps and the market's
  90th-percentile prices, and the rails.

## 11. Launch gates and open parameters

Before `pool-v3` goes live:

1. **Hardware validation** of a non-CC GPU passed through into a TDX VM (trajrl-api #142), and of the checks for GPU
   machines without TDX.
2. **Contract changes:** records carry idle and rented time per resource and each rental's price; the takeover fact
   carries `cc`, TDX or not, and GPU UUIDs.
3. **The list market** for GPU machines, rent payouts (alpha and USDT), and managed accounts with their balances,
   built across the platform and the provider site.
4. **Validator release** implementing `pool-v3`, with vectors; deployed by the validators that follow SN11.
5. **Published:** reference prices (monthly from Ornn), idle caps, the switch tempo, and the CPU income change it
   brings. The switch takes effect at a chain tempo boundary, so no statement mixes the two rules; it is announced at
   least 7 days ahead.

Open: the GPU idle caps (proposal above), the rented pool's weighting (proposal above), the USDT conversion fee,
minimum and daily cap, whether penalties also offset rent, GPU collateral amounts, and the exact checks for machines without TDX.

## 12. History

- **2026-11-09.** The first design: Eleven priced each class every tempo within price bands; payout capped at the
  market value of verified supply; GPU machines by an order book; an occupancy bonus of up to 20%; every class
  confidential. Simulations then compared Eleven's decisions with deterministic policies on adversarial miners.
- **2026-11-30, `pool-v1`.** The owner judged market-anchored prices meaningless for a fixed emission and the burn too
  large: all miner emission split evenly per verified unit-hour; price bands, concentration cap, orders and the bonus
  removed; no admission budget.
- **Dropped from the document, not from code:** the pause of new assignments after a third incident in 24 hours
  exists in code but has no callers, so it is not enforced; it is no longer described. The 2026-11 exit-sizing
  calibration (based on the bonus and a 700-unit ceiling) is superseded.
- **2026-12-09, `pool-v2` (not deployed).** GPU machines rented only through prepaid requests and bidding, as their
  own 80% slice paid only for rented hours; the miner picked a 50–95% rent share and emission matched the platform's
  share twice. Superseded before deployment.
- **2026-12-14 to 12-16.** CPU sandboxes come only in the platform's sizes; miners cannot declare their own shapes.
  The CPU floor price became $0.01 per unit-hour (2026-12-16).
- **2026-12-17, `pool-v3`.** Modeled on Lium (SN51): users rent from a list at the miner's price; rent 95% to the
  miner, paid daily in alpha or USDT; a 7.5% rented pool and a capped idle pay at half the reference price, in a CPU
  pool (10%) and a GPU pool (90%) whose idle budgets cover each other; GPU machines without TDX admitted; managed
  accounts without a hotkey. Research behind it: Lium (SN51) and Targon (SN4) mechanisms, compared in section 4.
