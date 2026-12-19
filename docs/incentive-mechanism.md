# TrajRL Incentive Mechanism

Date: 2026-12-17. Each rule is marked **Live** (deployed), **Decided** (approved, being built) or **Planned**.

Normative sources: the allocation statement is `spec/statement-v1.md`. The Live rule `pool-v1` is derived by
`trajrl_validator/mechanism.py` here and pinned by `spec/vectors`; from the switch tempo, the provider site computes
`pool-v3` and validators set its signed weights. Where this document and those differ, they win.

## In one paragraph

Self-improving AI is limited less by models than by the loop around them: a place to run untrusted agents, compute to
train and evaluate on, a judge the optimizer cannot reach, and a record anyone can check. SN11 is a Bittensor subnet
that supplies the compute for that loop: confidential CPU sandboxes today, whole GPU machines next. Miners list
machines for rent. The platform sets CPU prices and miners set GPU prices. Under the decided rule `pool-v3`, **a rented machine
earns 95% of its rent plus a share of a rented pool; an idle machine earns a small idle pay; the rest is
recycled.** Every tempo the provider site computes one allocation statement from verified records and signs it;
validators verify its signature and set its weights.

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
- **Idle:** you get **idle pay** at a fixed hourly rate per model: $0.005 per CPU unit-hour; for GPU, only 8-GPU
  machines of B300 ($6.40 per GPU-hour), B200 ($4.25) and H200 ($2.00), with no cap per model.
- Idle pay one pool does not use covers the other pool's shortfall; what neither uses is **recycled**.
- GPU machines **without TDX** are admitted. Users rent GPU machines and sandboxes **from a list at the miner's
  price**; there is no request bidding.
- Sign in to the provider site with **email** or with your **hotkey**. With email you need no hotkey of your own:
  your machines are on a **managed account** and earn the same. Either way, payouts come in alpha or USDT, your choice.
- If your hotkey is pushed out of the subnet, you keep earning rent and emission: the platform carries your share
  until you register again.
- The provider site computes and signs each tempo's weights; validators set them and no longer re-derive them.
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
| **GPU machine** (`gpu.<model>x<gpus>`) | One tenant rents the whole machine in a Cloud Hypervisor VM without TDX, with every GPU passed through via VFIO | Repeated hardware checks run by the platform (below) | **Decided**; checks **Planned** |
| **Sealed judge** | A TDX machine that runs hidden tests and returns a signed score | TDX attestation; seed committed before the run and revealed after | Prototype |

**Confidentiality depends on the machine, and users see which kind they rent:**

- **TDX host, GPU in CC mode** (Hopper, Blackwell with CC enabled): CPU, memory, disk, GPU memory and host–GPU traffic
  are protected. Shown as *fully confidential*.
- **TDX host, GPU without CC**: the host can observe GPU memory and PCIe traffic. Shown as *CPU confidential, GPU not*.
- **No TDX**: the miner controls the host and can see the workload. Shown as *not confidential*.

All three earn under the same rules and the same reference price per model and GPU count.

**GPU machines without TDX (Planned).** The platform verifies the hardware repeatedly, before every rental and
while the machine is listed. GPU UUIDs are unique across live machines; a machine whose GPUs, model or identity
change is verified again from scratch.

**GPU models (Decided).** Only the models Ornn prices can be listed: B300, B200, H200, H100 SXM, RTX PRO 6000 and
A100 SXM4. A machine may have any GPU count; only 8-GPU machines of three models get idle pay (section 3).

### The market

**Users rent from a list (Decided).** Each listed machine shows its class, model, GPU count, confidentiality, region
and the hourly price. A user picks one and the rental starts after a fresh verification. The platform offers CPU
sandboxes in fixed sizes (`tdx.sbx-1`, `-2`, `-4`) and charges **$0.01 per unit-hour** for all three (Live since 2026-12-16). GPU machines are rented whole at the miner's price per machine-hour.

**Price guards (Decided).** Prices are free, with two limits that keep listings honest:

- A GPU machine priced above **3× its reference price** earns no emission at all (it can still be rented).
- A GPU machine priced above **1.1× the market's 90th-percentile price** for its specification gets no idle pay.

**Rent (Decided).** The miner gets **95% of every rental payment**; the platform keeps 5%. Rent is paid daily for the
day two days earlier, in SN11 alpha to the miner's coldkey or in USDT, as the miner chooses (default alpha); USDT payouts
carry a conversion fee (5%), a $5 minimum and a daily cap of $60,000 per account.

**Sign-in and managed accounts (Decided).** A miner signs in to the provider site in one of two ways:

- **Hotkey:** the miner signs a login challenge with its registered hotkey. Its machines score under that hotkey and
  receive emission on chain; rent is paid to the coldkey as above.
- **Email:** no hotkey of its own is needed. The account is a **managed account**: its machines are served under a
  platform-held **managed hotkey**, whose emission is credited to each account at that tempo's alpha price, by the
  same rules as any hotkey, and paid out daily with the account's rent, in alpha to a coldkey the miner names or
  in USDT, as the miner chooses.

### Verify, hand over, keep checking

Nothing reaches a user until it passes its class's verification. The platform keeps probing it while it is in use. A
resource that fails verification earns nothing for that interval; one that fails while a user depends on it is
penalized (section 5). Each delivery carries its verification record, so the user can check the proof.

## 3. How emission is paid: rule `pool-v3`

Rule `pool-v1` (Live since 2026-11-30) splits all miner emission evenly per verified unit-hour. Rule `pool-v3`
(Decided) pays rent for rented time and a small idle pay for ready time, in two pools.

### Reference prices

Each specification has a **reference price** `ref` per hour, set by the operator and signed:

- **CPU:** $0.01 per unit-hour, the fixed platform price. A unit is the reference sandbox (1 vCPU, 2 GB);
  `tdx.sbx-2` counts 2, `tdx.sbx-4` counts 4.
- **GPU:** the number of GPUs × **Ornn's price** per GPU-hour, updated by hand once a month. Ornn's Compute Price
  Index (OCPI) is the volume-weighted mean of realized on-demand rental prices per GPU-hour (data.ornn.com; Source:
  Ornn Data LLC). On 2026-12-08 that was, per GPU: B300 $10.67, B200 $8.69, H200 $6.14, H100 $2.98, RTX PRO 6000
  $1.53, A100 $0.93. Ornn states in its methodology that its affiliates sell GPU compute. Validators do not fetch
  Ornn: the catalog change and each statement name the OCPI date the prices come from.

### The two pools

```text
value     = alpha_budget_rao × alpha_price_uusd / 1e9           the tempo's miner emission in micro-USD
cpu_value = value × 10%
gpu_value = value − cpu_value
```

Each pool is split the same way:

```text
rented_pool = pool_value × 7.5%
idle_budget = pool_value − rented_pool
```

### Rented pool

Only rented machines share it. A rented line's weight is its rented time × its reference price; the miner's own price does
not change its share. Each pool's rented pool is paid in full whenever anything in that pool is rented; with nothing
rented, it is recycled. Rented pools are not shared between CPU and GPU.

### Idle pay

An idle, verified, listable resource is paid a fixed **idle rate** for each idle hour. The operator sets the rate
per model and changes it by hand as demand moves:

| | Idle rate | Idle cap |
|---|---:|---:|
| CPU unit | $0.005 per unit-hour | 3,000 units (the capacity SN11 keeps ready) |
| B300, 8-GPU machine | $6.40 per GPU-hour | none |
| B200, 8-GPU machine | $4.25 per GPU-hour | none |
| H200, 8-GPU machine | $2.00 per GPU-hour | none |

- **GPU:** only **8-GPU machines of B300, B200 and H200** get idle pay, at the rates in the table
  and with no cap per model. Other models and GPU counts earn rent and the rented pool, but no idle pay.
- Idle CPU units above the cap share it: with 6,000 idle units, each is paid 3,000/6,000 of the rate. GPU idle pay
  has no cap per model; it is bounded only by the idle budgets below.
- A machine that fails a price guard, is paused for new rentals or is in maintenance gets no idle pay.

The two idle budgets cover each other before anything is recycled:

1. Each pool pays its idle claims from its own idle budget.
2. If one pool has budget left and the other is short, the leftover covers the shortfall.
3. If both are short, each pays its claims pro rata from its own budget (the 10% / 90% split is each class's floor).
4. What is left after both pools are paid in full is **recycled** to the owner hotkey.

Rent is paid from users' money, never from emission. A rented hour earns `0.95 × price + rented share` against an
idle hour's idle rate. The idle rates sit well below what the models rent for (B300: $6.40 against a reference
price of $10.67 per GPU-hour), so renting at a market price pays more; a CPU unit rented at the $0.01 platform price earns
$0.0095 against $0.005 idle.

### Worked example

Tempo 26813 (2026-12-09): about **$174 an hour** of miner emission, about 2,400 CPU units.

| | CPU pool (10%) | GPU pool (90%) |
|---|---:|---:|
| Pool value | $17.40/h | $156.60/h |
| Rented pool (7.5%) | $1.31/h | $11.75/h |
| Idle budget | $16.10/h | $144.86/h |

Suppose this hour: 100 CPU units are rented at $0.01 and 2,300 are idle; two B300x8 are rented at $60/h, one B300x8
is idle, one B200x8 is idle, and one H100x8 is idle.

| Line | Rent (95%) | Rented pool | Idle pay | Miner total |
|---|---:|---:|---:|---:|
| A rented CPU unit | $0.0095 | $1.31 / 100 = $0.0131 | — | $0.0226 |
| An idle CPU unit | — | — | $0.005 | $0.005 |
| Each rented B300x8, at $60/h | $57.00 | $11.75 / 2 = $5.87 | — | $62.87 |
| B300x8, idle | — | — | 8 × $6.40 = $51.20 | $51.20 |
| B200x8, idle | — | — | 8 × $4.25 = $34.00 | $34.00 |
| H100x8, idle | — | — | not an idle-pay model | $0 |

Rent comes from users and is not part of the emission.

## 4. The statement and validators

Every native tempo the provider site computes one **allocation statement** (`spec/statement-v1.md`) and signs it with
the master hotkey (Live). It holds the emission and alpha price, each hotkey's verified supply, idle and rented time,
penalties, carried balances, the price tables, the CPU cap, the resulting weights, and `inputs_digest`, the hash of the
frozen settlement inputs. Every statement is published.

**Under `pool-v3` (Decided) the computation is central.** Validators fetch the signed statement, check its
signature, netuid and tempo, reject one older than the last applied, and set its weights; they do not re-derive it.
If a statement is missing or fails these checks, the validator resubmits the last vector that landed on chain, or,
with none, gives all weight to the owner (recycle) hotkey. Weight held by hotkeys no longer registered on the
validator's metagraph moves to the managed hotkey, and the provider site credits it to those miners' accounts as
above.

**Under `pool-v1` (Live until the switch),** validators re-derive every number of the statement and check it against
pinned rails before submitting weights (`trajrl_validator/rails.py`, `docs/validator.md`).

## 5. Rules for miners

### Admission and units

- **CPU (Live).** A TDX machine is carved by the platform into its standard sizes after a preflight; every unit of a
  live specification is admitted. One host identity per live machine.
- **GPU.** A GPU machine is one unit of its specification, rented whole. Its GPU ids must be unique across live
  machines (Live). Machines without TDX and the checks they need are Decided / Planned (section 2).
- Units start on probation, which ends 7 days after admission if the unit had no attributable incident.
- **Agent updates (Live since 2026-12-17 16:48 UTC, no grace period).** A machine's time counts as verified only
  while both hold:
  1. its host agent updater asked the provider site for updates within the last 3 hours;
  2. the host agent version the platform reads from the machine is not below the provider site's published
     `min_agent_release`, in release order.

  Otherwise its intervals are `verified=false` (no emission) and the platform places no new sandbox on it; running
  sandboxes are not touched. The provider dashboard and the provider's public page give the reason and the command
  to run. `min_agent_release` is raised only to a release whose rollout has reached every machine, followed by at
  least 72 hours of grace.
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

Penalties offset contribution per coldkey (never rent), and any uncovered balance carries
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

A coldkey's net emission is allocated to its hotkeys in proportion to their gross. **A deregistered hotkey loses
nothing (Decided):** its machines stay listed, finish their rentals and keep earning rent and emission. While the
hotkey is not registered, its share is carried on the managed hotkey and credited to the miner's account at that
tempo's alpha price, then paid out daily in alpha to the miner's coldkey or in USDT, as the miner chooses. When the
same hotkey registers again, its share goes back on chain from the next statement. Machines are tied to hotkeys, never to UIDs. Weights are the exact shares floored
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

## 6. Eleven

**Eleven**, an agent, is SN11's steward under a constitution people wrote. Today it builds and reviews SN11's code and
mechanism and runs experiments in SN11's own sandboxes. It does not compute the emission: deterministic code on
the provider site does, and validators set the result.

| Eleven does | Eleven proposes, people decide | Only people |
|---|---|---|
| Review and test changes, report what users asked for that the catalog cannot supply | New classes and specifications, reference prices, idle rates and models, collateral amounts, penalty parameters, code changes | Hold keys, amend the constitution, deploy, pause Eleven |

**Planned.** Eleven may propose GPU reference prices and idle rates from market sources and SN11's own
rentals, once that has run in shadow mode. People hold every key, including the subnet owner key and the
managed hotkey. Every model call Eleven makes is recorded in a signed trace.

## 7. Confidential computing and trust boundaries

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

## 8. What the product shows

- **Users:** the list of machines with class, model, GPU count, confidentiality, region, price and verification
  record; their rentals and bills.
- **Providers:** per machine, its specification, admission status, verified idle and rented hours, rent, idle pay,
  rented-pool share, penalties and probation; per account, gross, deductions, carried balance and payouts.
- **Public:** every statement and its input digest, the catalog with reference prices, idle rates and the CPU cap, and the
  market's 90th-percentile prices.

## History

- **2026-11-09.** First design.
- **2026-11-30, `pool-v1`.** All miner emission split evenly per verified unit-hour.
- **2026-12-09, `pool-v2`.** GPU requests and bidding; superseded before deployment.
- **2026-12-17, `pool-v3`.** List market, 95% rent, rented pools and idle pay in a CPU and a GPU pool; GPU
  machines without TDX; managed accounts; validators set the weights the provider site computes and signs. The switch takes effect at a chain tempo boundary announced at least 7 days
  ahead.
